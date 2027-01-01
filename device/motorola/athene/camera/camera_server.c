/* Runs the camera HAL of the stock Android 8.1 for the camera HAL of Android 4.4.
 *
 * This program lives in the small Android 8.1 tree and uses its linker and
 * libraries. The parent only starts workers. A worker loads the HAL, waits for
 * one camera to be opened, serves it and exits, so nothing can pile up. */
#include <dlfcn.h>
#include <fcntl.h>
#include <pthread.h>
#include <signal.h>
#include <stdbool.h>
#include <stddef.h>
#include <stdio.h>
#include <stdlib.h>
#include <sys/ioctl.h>
#include <sys/mman.h>
#include <sys/stat.h>
#include <sys/wait.h>
#include <hardware/camera.h>
#include <android/log.h>
#include "proto.h"

#define LOG(...) __android_log_print(ANDROID_LOG_INFO, "camera_server", __VA_ARGS__)
#define ERR(...) __android_log_print(ANDROID_LOG_ERROR, "camera_server", __VA_ARGS__)
#define HAL_PATH "/vendor/lib/hw/camera.msm8952.so"

/* camera_device_ops with the five entries that Motorola added */
struct moto_ops {
    int (*set_preview_window)(struct camera_device *, struct preview_stream_ops *);
    void (*set_callbacks)(struct camera_device *, camera_notify_callback, camera_data_callback,
                          camera_data_timestamp_callback, camera_request_memory, void *);
    void *moto[5];
    void (*enable_msg_type)(struct camera_device *, int32_t);
    void (*disable_msg_type)(struct camera_device *, int32_t);
    int (*msg_type_enabled)(struct camera_device *, int32_t);
    int (*start_preview)(struct camera_device *);
    void (*stop_preview)(struct camera_device *);
    int (*preview_enabled)(struct camera_device *);
    int (*store_meta_data_in_buffers)(struct camera_device *, int);
    int (*start_recording)(struct camera_device *);
    void (*stop_recording)(struct camera_device *);
    int (*recording_enabled)(struct camera_device *);
    void (*release_recording_frame)(struct camera_device *, const void *);
    int (*auto_focus)(struct camera_device *);
    int (*cancel_auto_focus)(struct camera_device *);
    int (*take_picture)(struct camera_device *);
    int (*cancel_picture)(struct camera_device *);
    int (*set_parameters)(struct camera_device *, const char *);
    char *(*get_parameters)(struct camera_device *);
    void (*put_parameters)(struct camera_device *, char *);
    int (*send_command)(struct camera_device *, int32_t, int32_t, int32_t);
    void (*release)(struct camera_device *);
    int (*dump)(struct camera_device *, int);
};

/* private_handle_t of the display HAL of Android 8.1 (msm8952) */
struct handle81 {
    native_handle_t h;
    int fd, fd_metadata;
    int magic, flags;
    unsigned int size, offset;
    int buffer_type;
    uint64_t base __attribute__((aligned(8)));
    unsigned int offset_metadata;
    uint64_t gpuaddr __attribute__((aligned(8)));
    int format, width, height;
    uint64_t base_metadata __attribute__((aligned(8)));
    int unaligned_width, unaligned_height;
};

struct wbuf { buffer_handle_t handle; struct handle81 h; int used; };
struct mem { camera_memory_t m; int id; int fd; struct mem *next; };

static int g_cmd = -1, g_win = -1, g_cb = -1;
static pthread_mutex_t g_win_lock = PTHREAD_MUTEX_INITIALIZER;
static pthread_mutex_t g_cb_lock = PTHREAD_MUTEX_INITIALIZER;
static pthread_mutex_t g_mem_lock = PTHREAD_MUTEX_INITIALIZER;
static struct msg g_wm, g_cm, g_bm;
static struct wbuf g_buf[BRIDGE_BUFS];
static struct mem *g_mem;
static int g_meta;                  /* video frames are handles, not pictures */
static int g_meta_fd[BRIDGE_BUFS];  /* frames that the other side knows */
static int64_t g_flash_set;         /* when the flash was last switched on */
static char g_flash[16] = "off";
static int g_mem_id;
static hw_module_t *g_mod;
static struct camera_device *g_dev;
static struct moto_ops *g_ops;

static int ashmem(size_t size)
{
    int fd = open("/dev/ashmem", O_RDWR);
    if (fd >= 0 && ioctl(fd, _IOW(0x77, 3, size_t), size) < 0) { close(fd); fd = -1; }
    return fd;
}

/* call with g_win_lock held; the reply is in g_wm */
static int win_call(int op, const int *fds, int nfds, int *rfds)
{
    g_wm.op = op;
    if (msg_send(g_win, &g_wm, fds, nfds) || msg_recv(g_win, &g_wm, rfds)) {
        ERR("window call %d failed", op);
        return -EPIPE;
    }
    return g_wm.a[0];
}

static int win_simple(int op, int a, int b, int c, int d, int64_t t)
{
    int r;
    pthread_mutex_lock(&g_win_lock);
    g_wm.a[1] = a; g_wm.a[2] = b; g_wm.a[3] = c; g_wm.a[4] = d;
    g_wm.t = t; g_wm.len = 0;
    r = win_call(op, NULL, 0, NULL);
    pthread_mutex_unlock(&g_win_lock);
    return r;
}

static void drop_buffers(void)
{
    int i;
    for (i = 0; i < BRIDGE_BUFS; i++) if (g_buf[i].used) {
        close(g_buf[i].h.fd);
        close(g_buf[i].h.fd_metadata);
        g_buf[i].used = 0;
    }
}

/* NV21 as the video chip wants it: width in steps of 128, height in steps of 32. The driver asks
 * for it when preview and video have the same size, with both rounded up already. Android 4.4 does
 * not know the name, but then its plain NV21 is the same; gralloc leaves the room at the end */
#define NV21_VENUS 0x114
#define NV21 0x11
static int g_venus;

static int w_dequeue(struct preview_stream_ops *w, buffer_handle_t **buffer, int *stride)
{
    int r, fds[4], i;
    (void)w;
    pthread_mutex_lock(&g_win_lock);
    g_wm.len = 0;
    r = win_call(W_DEQUEUE, NULL, 0, fds);
    if (!r) {
        i = g_wm.a[1];
        if (i < 0 || i >= BRIDGE_BUFS || (fds[0] < 0 && !g_buf[i].used)) {
            r = -EINVAL;
        } else {
            struct wbuf *b = &g_buf[i];
            if (fds[0] >= 0) {              /* first time that this buffer is seen */
                struct handle81 *h = &b->h;
                if (b->used) { close(h->fd); close(h->fd_metadata); }
                memset(b, 0, sizeof(*b));
                h->h.version = sizeof(native_handle_t);
                h->h.numFds = 2;
                h->h.numInts = (sizeof(*h) - sizeof(h->h)) / sizeof(int) - 2;
                h->fd = fds[0];
                /* The metadata of 4.4 has another layout: give the HAL its own */
                h->fd_metadata = ashmem(4096);
                h->magic = 'gmsm';
                h->flags = g_wm.a[3];
                h->size = g_wm.a[4];
                h->offset = g_wm.a[5];
                h->buffer_type = g_wm.a[6];
                h->format = g_venus && g_wm.a[7] == NV21 ? NV21_VENUS : g_wm.a[7];
                h->width = h->unaligned_width = g_wm.a[8];
                h->height = h->unaligned_height = g_wm.a[9];
                b->handle = &h->h;
                b->used = 1;
                LOG("buffer %d: %dx%d format %x size %d flags %x", i, h->width, h->height,
                    h->format, h->size, h->flags);
            }
            *buffer = &b->handle;
            *stride = g_wm.a[2];
        }
    }
    pthread_mutex_unlock(&g_win_lock);
    return r;
}

static int buf_index(buffer_handle_t *b) { return (struct wbuf *)b - g_buf; }
static int w_enqueue(struct preview_stream_ops *w, buffer_handle_t *b) { (void)w; return win_simple(W_ENQUEUE, buf_index(b), 0, 0, 0, 0); }
static int w_cancel(struct preview_stream_ops *w, buffer_handle_t *b) { (void)w; return win_simple(W_CANCEL, buf_index(b), 0, 0, 0, 0); }
static int w_lock(struct preview_stream_ops *w, buffer_handle_t *b) { (void)w; return win_simple(W_LOCK, buf_index(b), 0, 0, 0, 0); }
static int w_count(struct preview_stream_ops *w, int n) { (void)w; return win_simple(W_COUNT, n, 0, 0, 0, 0); }
static int w_geometry(struct preview_stream_ops *w, int a, int b, int f)
{
    (void)w;
    LOG("geometry %dx%d %x", a, b, f);
    g_venus = f == NV21_VENUS;
    if (g_venus) {
        if (a % 128 || b % 32) { ERR("%dx%d is not rounded up for the video chip", a, b); return -EINVAL; }
        f = NV21;
    }
    return win_simple(W_GEOMETRY, a, b, f, 0, 0);
}
static int w_crop(struct preview_stream_ops *w, int l, int t, int r, int b) { (void)w; return win_simple(W_CROP, l, t, r, b, 0); }
static int w_usage(struct preview_stream_ops *w, int u) { (void)w; return win_simple(W_USAGE, u, 0, 0, 0, 0); }
static int w_swap(struct preview_stream_ops *w, int i) { (void)w; return win_simple(W_SWAP, i, 0, 0, 0, 0); }
static int w_timestamp(struct preview_stream_ops *w, int64_t t) { (void)w; return win_simple(W_TIMESTAMP, 0, 0, 0, 0, t); }
static int w_min(const struct preview_stream_ops *w, int *count)
{
    int r;
    (void)w;
    pthread_mutex_lock(&g_win_lock);
    g_wm.len = 0;
    r = win_call(W_MIN, NULL, 0, NULL);
    *count = g_wm.a[1];
    pthread_mutex_unlock(&g_win_lock);
    return r;
}

static struct { struct preview_stream_ops w; void *spare[16]; } g_window = { .w = {
    .dequeue_buffer = w_dequeue, .enqueue_buffer = w_enqueue, .cancel_buffer = w_cancel,
    .set_buffer_count = w_count, .set_buffers_geometry = w_geometry, .set_crop = w_crop,
    .set_usage = w_usage, .set_swap_interval = w_swap,
    .get_min_undequeued_buffer_count = w_min, .lock_buffer = w_lock, .set_timestamp = w_timestamp } };

/* ---- memory ---- */
static void mem_release(struct camera_memory *cm)
{
    struct mem *m = (struct mem *)cm, **p;
    if (!m) return;
    pthread_mutex_lock(&g_mem_lock);
    for (p = &g_mem; *p; p = &(*p)->next) if (*p == m) { *p = m->next; break; }
    pthread_mutex_unlock(&g_mem_lock);
    win_simple(W_MEM_FREE, m->id, 0, 0, 0, 0);
    munmap(m->m.data, m->m.size);
    close(m->fd);
    free(m);
}

static camera_memory_t *mem_get(int fd, size_t size, unsigned int num, void *user)
{
    struct mem *m = calloc(1, sizeof(*m));
    size_t total = (size * num + 4095) & ~4095;
    int r;
    (void)user;
    if (!m) return NULL;
    m->fd = fd < 0 ? ashmem(total) : dup(fd);
    m->m.size = total;
    m->m.data = mmap(NULL, total, PROT_READ | PROT_WRITE, MAP_SHARED, m->fd, 0);
    if (m->m.data == MAP_FAILED) {
        ERR("memory: fd %d size %zu x %u: %s", fd, size, num, strerror(errno));
        close(m->fd);
        free(m);
        return NULL;
    }
    m->m.handle = m;
    m->m.release = mem_release;
    pthread_mutex_lock(&g_mem_lock);
    m->id = ++g_mem_id;
    m->next = g_mem;
    g_mem = m;
    pthread_mutex_unlock(&g_mem_lock);
    pthread_mutex_lock(&g_win_lock);
    g_wm.a[1] = m->id; g_wm.a[2] = size; g_wm.a[3] = num; g_wm.len = 0;
    r = win_call(W_MEM_NEW, &m->fd, 1, NULL);
    pthread_mutex_unlock(&g_win_lock);
    if (r) { ERR("memory: other side refused"); mem_release(&m->m); return NULL; }
    return &m->m;
}

/* ---- callbacks ---- */
static void cb_call(void)
{
    if (msg_send(g_cb, &g_bm, NULL, 0) || msg_recv(g_cb, &g_bm, NULL)) ERR("callback failed");
}

static void on_notify(int32_t type, int32_t a, int32_t b, void *user)
{
    (void)user;
    pthread_mutex_lock(&g_cb_lock);
    g_bm.op = N_NOTIFY; g_bm.a[0] = type; g_bm.a[1] = a; g_bm.a[2] = b; g_bm.len = 0;
    cb_call();
    pthread_mutex_unlock(&g_cb_lock);
}

static void on_data(int32_t type, const camera_memory_t *cm, unsigned int index,
                    camera_frame_metadata_t *meta, void *user)
{
    (void)user;
    pthread_mutex_lock(&g_cb_lock);
    g_bm.op = N_DATA; g_bm.a[0] = type; g_bm.a[1] = cm ? ((struct mem *)cm)->id : 0;
    g_bm.a[2] = index; g_bm.a[3] = meta != NULL; g_bm.a[4] = 0; g_bm.len = 0;
    /* The size of a face differs between the two sides: pass only the first one */
    if (meta && meta->number_of_faces > 0 && meta->faces) {
        g_bm.a[4] = 1;
        g_bm.len = 96;
        memcpy(g_bm.data, meta->faces, sizeof(camera_face_t));
    }
    cb_call();
    pthread_mutex_unlock(&g_cb_lock);
}

/* A frame of Android 8.1 for the encoder: a type and a handle with fd, offset, size, ... */
struct video_meta { uint32_t type; native_handle_t *handle; };

static void on_video_meta(int64_t t, int32_t type, const camera_memory_t *cm, unsigned int index)
{
    const struct video_meta *v = (const struct video_meta *)cm->data + index;
    const native_handle_t *h = v->handle;
    int fd;
    static int told;
    if (index >= BRIDGE_BUFS || !h || h->numFds < 1 || h->numInts < 2) { ERR("unknown video frame"); return; }
    if (!told++) LOG("video frames: type %u, %d+%d, offset %d size %d, %x %x %x", v->type, h->numFds, h->numInts,
                     h->data[h->numFds], h->data[h->numFds + 1], h->numInts > 2 ? h->data[h->numFds + 2] : 0,
                     h->numInts > 3 ? h->data[h->numFds + 3] : 0, h->numInts > 4 ? h->data[h->numFds + 4] : 0);
    fd = h->data[0];
    pthread_mutex_lock(&g_cb_lock);
    g_bm.op = N_META; g_bm.a[0] = type; g_bm.a[1] = ((struct mem *)cm)->id; g_bm.a[2] = index;
    g_bm.a[3] = h->data[h->numFds]; g_bm.a[4] = h->data[h->numFds + 1]; g_bm.t = t; g_bm.len = 0;
    if (msg_send(g_cb, &g_bm, &fd, g_meta_fd[index] != fd + 1) || msg_recv(g_cb, &g_bm, NULL)) ERR("callback failed");
    g_meta_fd[index] = fd + 1;
    pthread_mutex_unlock(&g_cb_lock);
}

static void on_video(int64_t t, int32_t type, const camera_memory_t *cm, unsigned int index, void *user)
{
    (void)user;
    if (g_meta && cm) { on_video_meta(t, type, cm, index); return; }
    pthread_mutex_lock(&g_cb_lock);
    g_bm.op = N_VIDEO; g_bm.a[0] = type; g_bm.a[1] = cm ? ((struct mem *)cm)->id : 0;
    g_bm.a[2] = index; g_bm.t = t; g_bm.len = 0;
    cb_call();
    pthread_mutex_unlock(&g_cb_lock);
}

/* ---- calls ---- */
static int64_t now_ms(void)
{
    struct timespec t;
    clock_gettime(CLOCK_MONOTONIC, &t);
    return t.tv_sec * 1000LL + t.tv_nsec / 1000000;
}

/* The camera decides from the frames after a change whether the flash is needed.
 * An app that takes the picture right after switching the flash on would get a dark one. */
#define FLASH_WAIT 700
static void flash_watch(const char *p)
{
    const char *f = strstr(p, ";flash-mode=");
    size_t n;
    if (f) f += 12;
    else if (!strncmp(p, "flash-mode=", 11)) f = p + 11;
    else return;
    n = strcspn(f, ";");
    if (n >= sizeof(g_flash) || (strlen(g_flash) == n && !strncmp(g_flash, f, n))) return;
    memcpy(g_flash, f, n);
    g_flash[n] = 0;
    g_flash_set = strcmp(g_flash, "off") ? now_ms() : 0;
}

static void flash_wait(void)
{
    int64_t left = g_flash_set ? g_flash_set + FLASH_WAIT - now_ms() : 0;
    if (left > 0 && left <= FLASH_WAIT) usleep(left * 1000);
}

static void release_frame(int id, int offset, int index)
{
    struct mem *m;
    const void *p = NULL;
    pthread_mutex_lock(&g_mem_lock);
    if (offset < 0) offset = index * sizeof(struct video_meta);
    for (m = g_mem; m; m = m->next) if (m->id == id && offset < (int)m->m.size) p = (char *)m->m.data + offset;
    pthread_mutex_unlock(&g_mem_lock);
    if (p) g_ops->release_recording_frame(g_dev, p);
}

/* Android 4.4 has another name for the frames of the video chip and stops at the new ones.
 * They are NV21, Cr first (the driver labels them 7fa30c00); "yuv420sp" would mean Cb first */
static void old_video_format(char *p)
{
    static const char key[] = "video-frame-format=", old[] = "yvu420sp";
    char *v = strstr(p, key);
    size_t n;
    if (!v) return;
    v += sizeof(key) - 1;
    n = strcspn(v, ";");
    if (n < sizeof(old) - 1) return;
    memcpy(v, old, sizeof(old) - 1);
    memmove(v + sizeof(old) - 1, v + n, strlen(v + n) + 1);
}

static int open_camera(int id)
{
    hw_device_t *d = NULL;
    char name[12];
    int r, i;
    snprintf(name, sizeof(name), "%d", id);
    /* The camera that was used last may need a few seconds to close */
    for (i = 0; i < 60; i++) {
        r = g_mod->methods->open(g_mod, name, &d);
        if (r != -EUSERS && r != -EBUSY) break;
        usleep(100000);
    }
    LOG("open camera %d: %d, %d ms", id, r, i * 100);
    if (r || !d) return r ? r : -ENODEV;
    g_dev = (struct camera_device *)d;
    g_ops = (struct moto_ops *)g_dev->ops;
    g_ops->set_callbacks(g_dev, on_notify, on_data, on_video, mem_get, NULL);
    return 0;
}

static int command(struct msg *m)
{
    int r = 0;
    int32_t *a = m->a;
    if (!g_dev && m->op != C_OPEN && m->op != C_CLOSE) return -ENODEV;
    switch (m->op) {
    case C_OPEN: return open_camera(a[0]);
    case C_WINDOW:
        r = g_ops->set_preview_window(g_dev, a[0] ? &g_window.w : NULL);
        if (!a[0]) { pthread_mutex_lock(&g_win_lock); drop_buffers(); pthread_mutex_unlock(&g_win_lock); }
        return r;
    case C_ENABLE_MSG: g_ops->enable_msg_type(g_dev, a[0]); break;
    case C_DISABLE_MSG: g_ops->disable_msg_type(g_dev, a[0]); break;
    case C_MSG_ENABLED: return g_ops->msg_type_enabled(g_dev, a[0]);
    case C_START_PREVIEW:
        r = g_ops->start_preview(g_dev);
        if (strcmp(g_flash, "off")) g_flash_set = now_ms();
        return r;
    case C_STOP_PREVIEW: g_ops->stop_preview(g_dev); break;
    case C_PREVIEW_ENABLED: return g_ops->preview_enabled(g_dev);
    case C_STORE_META:
        r = g_ops->store_meta_data_in_buffers(g_dev, a[0]);
        g_meta = !r && a[0];
        return r;
    case C_START_REC: memset(g_meta_fd, 0, sizeof(g_meta_fd)); return g_ops->start_recording(g_dev);
    case C_STOP_REC: g_ops->stop_recording(g_dev); break;
    case C_REC_ENABLED: return g_ops->recording_enabled(g_dev);
    case C_RELEASE_FRAME: release_frame(a[0], a[1], a[2]); break;
    case C_AF: return g_ops->auto_focus(g_dev);
    case C_CANCEL_AF: return g_ops->cancel_auto_focus(g_dev);
    case C_PICTURE: flash_wait(); return g_ops->take_picture(g_dev);
    case C_CANCEL_PICTURE: return g_ops->cancel_picture(g_dev);
    case C_SET_PARAMS:
        m->data[BRIDGE_DATA - 1] = 0;
        r = g_ops->set_parameters(g_dev, m->data);
        flash_watch(m->data);       /* after the call: it restarts the preview */
        return r;
    case C_GET_PARAMS: {
        char *p = g_ops->get_parameters(g_dev);
        size_t n = p ? strlen(p) + 1 : 0;
        if (!n || n > BRIDGE_DATA) r = -EINVAL;
        else {
            memcpy(m->data, p, n);
            m->data[n - 1] = 0;
            old_video_format(m->data);
            m->len = strlen(m->data) + 1;
        }
        if (p) g_ops->put_parameters(g_dev, p);
        return r;
    }
    case C_COMMAND: return g_ops->send_command(g_dev, a[0], a[1], a[2]);
    case C_RELEASE: g_ops->release(g_dev); break;
    case C_CLOSE: if (g_dev) r = g_dev->common.close(&g_dev->common); g_dev = NULL; return r;
    default: return -EINVAL;
    }
    return 0;
}

static void worker(int listener, int busy)
{
    int fds[4], (*count)(void), n, tries = 0;
    void *h = dlopen(HAL_PATH, RTLD_NOW);
    if (!h || !(g_mod = dlsym(h, "HMI"))) { ERR("cannot load the HAL: %s", dlerror()); sleep(5); _exit(1); }
    count = ((camera_module_t *)g_mod)->get_number_of_cameras;
    /* The camera service may still be starting */
    while ((n = count()) < 1 && ++tries < 10) sleep(1);
    LOG("ready, %d cameras", n);
    if (n < 1) { sleep(5); _exit(1); }
    do g_cmd = accept(listener, NULL, NULL); while (g_cmd < 0 && errno == EINTR);
    write(busy, "b", 1);            /* the parent starts the next worker */
    close(busy);
    close(listener);
    if (g_cmd < 0) _exit(1);
    while (!msg_recv(g_cmd, &g_cm, fds)) {
        int op = g_cm.op;
        int64_t t;
        if (op == C_OPEN) { g_win = fds[0]; g_cb = fds[1]; }
        g_cm.len = op == C_SET_PARAMS ? g_cm.len : 0;
        t = now_ms();
        g_cm.a[0] = command(&g_cm);
        if (now_ms() - t > 1000) LOG("call %d took %d ms", op, (int)(now_ms() - t));
        if (op != C_GET_PARAMS) g_cm.len = 0;
        if (msg_send(g_cmd, &g_cm, NULL, 0) || op == C_CLOSE) break;
    }
    if (g_dev) {                    /* the other side died */
        LOG("connection lost, closing the camera");
        alarm(10);
        shutdown(g_win, SHUT_RDWR);
        shutdown(g_cb, SHUT_RDWR);
        g_ops->release(g_dev);
        g_dev->common.close(&g_dev->common);
    }
    LOG("done");
    _exit(0);
}

int main(void)
{
    const char *e = getenv("ANDROID_SOCKET_camera_bridge");  /* made by init */
    int s = e ? atoi(e) : -1;
    signal(SIGCHLD, SIG_IGN);
    signal(SIGPIPE, SIG_IGN);
    if (s < 0 || listen(s, 4)) { ERR("socket: %s", strerror(errno)); return 1; }
    for (;;) {
        int p[2];
        char c;
        pid_t pid;
        if (pipe(p)) return 1;
        pid = fork();
        if (!pid) { close(p[0]); signal(SIGCHLD, SIG_DFL); worker(s, p[1]); }
        close(p[1]);
        if (pid < 0) sleep(1);
        /* returns when the worker is taken, or when it died */
        while (read(p[0], &c, 1) < 0 && errno == EINTR);
        close(p[0]);
    }
}
