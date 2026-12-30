/* Camera HAL for Android 4.4 on athene. It has no camera code of its own: it
 * passes every call to camera_server, which runs the HAL of the stock
 * Android 8.1 in a small tree of its own. See proto.h. */
#define LOG_TAG "camera_bridge"
#include <pthread.h>
#include <stdlib.h>
#include <cutils/log.h>
#include <cutils/native_handle.h>
#include <hardware/camera.h>
#include <media/hardware/MetadataBufferType.h>
#include <gralloc_priv.h>
#include "proto.h"

struct wbuf { buffer_handle_t *key; buffer_handle_t handle; int fd; };
struct mem { int id; camera_memory_t *m; struct mem *next; };

struct dev {
    camera_device_t base;
    int cmd, win, cb;
    volatile int closing;
    pthread_t win_thread, cb_thread;
    pthread_mutex_t cmd_lock, mem_lock;
    preview_stream_ops_t *window;
    struct wbuf buf[BRIDGE_BUFS];
    struct mem *mem;
    camera_memory_t *meta;          /* what the video encoder gets: struct video_meta per frame */
    native_handle_t *vh[BRIDGE_BUFS];
    int meta_id;                    /* the memory of these frames on the other side */
    camera_notify_callback notify;
    camera_data_callback data;
    camera_data_timestamp_callback video;
    camera_request_memory get_memory;
    void *user;
    struct msg cm, wm, bm;
};

/* A frame for the video encoder of Android 4.4, instead of the picture itself */
struct video_meta { int type; native_handle_t *handle; };

#define DEV(d) ((struct dev *)(d))

/* ---- calls to the camera ---- */
static int call_locked(struct dev *d, int op, const int *fds, int nfds)
{
    d->cm.op = op;
    if (msg_send(d->cmd, &d->cm, fds, nfds) || msg_recv(d->cmd, &d->cm, NULL)) {
        ALOGE("call %d failed: camera_server is gone", op);
        return -EPIPE;
    }
    return d->cm.a[0];
}

static int call(struct camera_device *cd, int op, int a, int b, int c)
{
    struct dev *d = DEV(cd);
    int r;
    pthread_mutex_lock(&d->cmd_lock);
    d->cm.a[0] = a; d->cm.a[1] = b; d->cm.a[2] = c; d->cm.len = 0;
    r = call_locked(d, op, NULL, 0);
    pthread_mutex_unlock(&d->cmd_lock);
    return r;
}

/* ---- preview window ---- */
static void forget_buffers(struct dev *d) { memset(d->buf, 0, sizeof(d->buf)); }

static int dequeue(struct dev *d, struct msg *m, int *fd)
{
    buffer_handle_t *b = NULL;
    int stride = 0, i, slot = -1, r = d->window->dequeue_buffer(d->window, &b, &stride);
    const struct private_handle_t *h;
    if (r || !b) return r ? r : -EINVAL;
    h = (const struct private_handle_t *)*b;
    for (i = 0; i < BRIDGE_BUFS; i++) {
        if (d->buf[i].key == b) { slot = i; break; }
        if (!d->buf[i].key && slot < 0) slot = i;
    }
    if (slot < 0) { d->window->cancel_buffer(d->window, b); return -ENOMEM; }
    if (d->buf[slot].key != b || d->buf[slot].handle != *b || d->buf[slot].fd != h->fd) {
        d->buf[slot].key = b;
        d->buf[slot].handle = *b;
        d->buf[slot].fd = h->fd;
        *fd = h->fd;
    }
    m->a[1] = slot; m->a[2] = stride; m->a[3] = h->flags; m->a[4] = h->size;
    m->a[5] = h->offset; m->a[6] = h->bufferType; m->a[7] = h->format;
    m->a[8] = h->width; m->a[9] = h->height;
    return 0;
}

static struct mem *mem_find(struct dev *d, int id)
{
    struct mem *m;
    pthread_mutex_lock(&d->mem_lock);
    for (m = d->mem; m && m->id != id; m = m->next);
    pthread_mutex_unlock(&d->mem_lock);
    return m;
}

static int mem_new(struct dev *d, int id, int fd, size_t size, unsigned int num)
{
    struct mem *m = calloc(1, sizeof(*m));
    if (!m || !d->get_memory || fd < 0) { free(m); return -ENOMEM; }
    m->m = d->get_memory(fd, size, num, d->user);
    if (!m->m || !m->m->data || m->m->data == (void *)-1) { ALOGE("no memory for %d x %u", (int)size, num); free(m); return -ENOMEM; }
    m->id = id;
    pthread_mutex_lock(&d->mem_lock);
    m->next = d->mem;
    d->mem = m;
    pthread_mutex_unlock(&d->mem_lock);
    return 0;
}

static int mem_free(struct dev *d, int id)
{
    struct mem **p, *m = NULL;
    pthread_mutex_lock(&d->mem_lock);
    for (p = &d->mem; *p; p = &(*p)->next) if ((*p)->id == id) { m = *p; *p = m->next; break; }
    pthread_mutex_unlock(&d->mem_lock);
    if (!m) return -ENOENT;
    m->m->release(m->m);
    free(m);
    return 0;
}

static void *win_loop(void *arg)
{
    struct dev *d = arg;
    struct msg *m = &d->wm;
    int fds[4];
    while (!msg_recv(d->win, m, fds)) {
        preview_stream_ops_t *w = d->window;
        int32_t *a = m->a;
        int r = -ENODEV, fd = -1, i;
        buffer_handle_t *b = NULL;
        m->len = 0;
        if (m->op == W_ENQUEUE || m->op == W_CANCEL || m->op == W_LOCK)
            b = a[1] >= 0 && a[1] < BRIDGE_BUFS ? d->buf[a[1]].key : NULL;
        if (m->op == W_MEM_NEW) r = mem_new(d, a[1], fds[0], a[2], a[3]);
        else if (m->op == W_MEM_FREE) r = mem_free(d, a[1]);
        else if (w) switch (m->op) {
        case W_DEQUEUE: r = dequeue(d, m, &fd); break;
        case W_ENQUEUE: r = b ? w->enqueue_buffer(w, b) : -EINVAL; break;
        case W_CANCEL: r = b ? w->cancel_buffer(w, b) : -EINVAL; break;
        case W_LOCK: r = b ? w->lock_buffer(w, b) : -EINVAL; break;
        case W_COUNT: forget_buffers(d); r = w->set_buffer_count(w, a[1]); break;
        case W_GEOMETRY: forget_buffers(d); r = w->set_buffers_geometry(w, a[1], a[2], a[3]); break;
        case W_CROP: r = w->set_crop(w, a[1], a[2], a[3], a[4]); break;
        case W_USAGE: r = w->set_usage(w, a[1]); break;
        case W_SWAP: r = w->set_swap_interval(w, a[1]); break;
        case W_MIN: r = w->get_min_undequeued_buffer_count(w, &i); a[1] = i; break;
        case W_TIMESTAMP: r = w->set_timestamp(w, m->t); break;
        }
        for (i = 0; i < 4; i++) if (fds[i] >= 0) close(fds[i]);
        a[0] = r;
        if (msg_send(d->win, m, &fd, r == 0 && fd >= 0)) break;
    }
    return NULL;
}

/* ---- video frames ---- */
static void forget_frames(struct dev *d)
{
    int i;
    for (i = 0; i < BRIDGE_BUFS; i++) if (d->vh[i]) {
        native_handle_close(d->vh[i]);
        native_handle_delete(d->vh[i]);
        d->vh[i] = NULL;
    }
}

static void video_frame(struct dev *d, struct msg *m, int fd)
{
    int i = m->a[2];
    struct video_meta *v;
    if (i < 0 || i >= BRIDGE_BUFS || !d->get_memory) { if (fd >= 0) close(fd); return; }
    if (!d->meta) d->meta = d->get_memory(-1, sizeof(*v), BRIDGE_BUFS, d->user);
    if (fd >= 0) {                  /* first time that this frame is seen */
        if (d->vh[i]) { native_handle_close(d->vh[i]); native_handle_delete(d->vh[i]); }
        d->vh[i] = native_handle_create(1, 2);
        if (!d->vh[i]) { close(fd); return; }
        d->vh[i]->data[0] = fd;
    }
    if (!d->meta || !d->vh[i]) return;
    d->vh[i]->data[1] = m->a[3];    /* offset */
    d->vh[i]->data[2] = m->a[4];    /* size */
    d->meta_id = m->a[1];
    v = (struct video_meta *)d->meta->data + i;
    v->type = kMetadataBufferTypeCameraSource;
    v->handle = d->vh[i];
    d->video(m->t, m->a[0], d->meta, i, d->user);
}

/* ---- notifications and pictures ---- */
static void *cb_loop(void *arg)
{
    struct dev *d = arg;
    struct msg *m = &d->bm;
    int fds[4];
    while (!msg_recv(d->cb, m, fds)) {
        int32_t *a = m->a;
        struct mem *x = m->op == N_NOTIFY ? NULL : mem_find(d, a[1]);
        if (m->op == N_NOTIFY && d->notify) {
            d->notify(a[0], a[1], a[2], d->user);
        } else if (m->op == N_DATA && d->data) {
            camera_frame_metadata_t meta = { a[4], (camera_face_t *)m->data };
            d->data(a[0], x ? x->m : NULL, a[2], a[3] ? &meta : NULL, d->user);
        } else if (m->op == N_META && d->video) {
            video_frame(d, m, fds[0]);
        } else if (m->op == N_VIDEO && d->video && x) {
            d->video(m->t, a[0], x->m, a[2], d->user);
        }
        m->len = 0;
        if (msg_send(d->cb, m, NULL, 0)) break;
    }
    if (!d->closing && d->notify) d->notify(CAMERA_MSG_ERROR, CAMERA_ERROR_SERVER_DIED, 0, d->user);
    return NULL;
}

/* ---- camera_device_ops ---- */
static int set_preview_window(struct camera_device *c, struct preview_stream_ops *w)
{
    int r;
    if (w) DEV(c)->window = w;
    r = call(c, C_WINDOW, w != NULL, 0, 0);
    if (!w) { DEV(c)->window = NULL; forget_buffers(DEV(c)); }
    return r;
}
static void set_callbacks(struct camera_device *c, camera_notify_callback n, camera_data_callback dc,
                          camera_data_timestamp_callback t, camera_request_memory g, void *user)
{
    struct dev *d = DEV(c);
    d->user = user; d->get_memory = g; d->notify = n; d->video = t; d->data = dc;
}
static void enable_msg_type(struct camera_device *c, int32_t t) { call(c, C_ENABLE_MSG, t, 0, 0); }
static void disable_msg_type(struct camera_device *c, int32_t t) { call(c, C_DISABLE_MSG, t, 0, 0); }
static int msg_type_enabled(struct camera_device *c, int32_t t) { return call(c, C_MSG_ENABLED, t, 0, 0); }
static int start_preview(struct camera_device *c) { return call(c, C_START_PREVIEW, 0, 0, 0); }
static void stop_preview(struct camera_device *c) { call(c, C_STOP_PREVIEW, 0, 0, 0); }
static int preview_enabled(struct camera_device *c) { return call(c, C_PREVIEW_ENABLED, 0, 0, 0); }
static int store_meta(struct camera_device *c, int on) { return call(c, C_STORE_META, on, 0, 0); }
static int start_recording(struct camera_device *c) { return call(c, C_START_REC, 0, 0, 0); }
static void stop_recording(struct camera_device *c) { call(c, C_STOP_REC, 0, 0, 0); }
static int recording_enabled(struct camera_device *c) { return call(c, C_REC_ENABLED, 0, 0, 0); }
static void release_recording_frame(struct camera_device *c, const void *p)
{
    struct dev *d = DEV(c);
    struct mem *m;
    int id = 0, off = 0;
    if (d->meta && (const char *)p >= (const char *)d->meta->data &&
        (const char *)p < (const char *)d->meta->data + sizeof(struct video_meta) * BRIDGE_BUFS) {
        call(c, C_RELEASE_FRAME, d->meta_id, -1,
             ((const char *)p - (const char *)d->meta->data) / sizeof(struct video_meta));
        return;
    }
    pthread_mutex_lock(&d->mem_lock);
    for (m = d->mem; m; m = m->next) {
        const char *s = m->m->data;
        if ((const char *)p >= s && (const char *)p < s + m->m->size) { id = m->id; off = (const char *)p - s; break; }
    }
    pthread_mutex_unlock(&d->mem_lock);
    if (id) call(c, C_RELEASE_FRAME, id, off, 0);
}
static int auto_focus(struct camera_device *c) { return call(c, C_AF, 0, 0, 0); }
static int cancel_auto_focus(struct camera_device *c) { return call(c, C_CANCEL_AF, 0, 0, 0); }
static int take_picture(struct camera_device *c) { return call(c, C_PICTURE, 0, 0, 0); }
static int cancel_picture(struct camera_device *c) { return call(c, C_CANCEL_PICTURE, 0, 0, 0); }
static int set_parameters(struct camera_device *c, const char *p)
{
    struct dev *d = DEV(c);
    size_t n = strlen(p) + 1;
    int r;
    if (n > BRIDGE_DATA) return -EINVAL;
    pthread_mutex_lock(&d->cmd_lock);
    memcpy(d->cm.data, p, n);
    d->cm.len = n;
    r = call_locked(d, C_SET_PARAMS, NULL, 0);
    pthread_mutex_unlock(&d->cmd_lock);
    return r;
}
static char *get_parameters(struct camera_device *c)
{
    struct dev *d = DEV(c);
    char *p;
    pthread_mutex_lock(&d->cmd_lock);
    d->cm.len = 0;
    p = strdup(call_locked(d, C_GET_PARAMS, NULL, 0) ? "" : d->cm.data);
    pthread_mutex_unlock(&d->cmd_lock);
    return p;
}
static void put_parameters(struct camera_device *c, char *p) { (void)c; free(p); }
static int send_command(struct camera_device *c, int32_t cmd, int32_t a, int32_t b) { return call(c, C_COMMAND, cmd, a, b); }
static void release(struct camera_device *c) { call(c, C_RELEASE, 0, 0, 0); }
static int dump(struct camera_device *c, int fd) { (void)c; (void)fd; return 0; }

static camera_device_ops_t g_ops = {
    .set_preview_window = set_preview_window, .set_callbacks = set_callbacks,
    .enable_msg_type = enable_msg_type, .disable_msg_type = disable_msg_type,
    .msg_type_enabled = msg_type_enabled, .start_preview = start_preview,
    .stop_preview = stop_preview, .preview_enabled = preview_enabled,
    .store_meta_data_in_buffers = store_meta, .start_recording = start_recording,
    .stop_recording = stop_recording, .recording_enabled = recording_enabled,
    .release_recording_frame = release_recording_frame, .auto_focus = auto_focus,
    .cancel_auto_focus = cancel_auto_focus, .take_picture = take_picture,
    .cancel_picture = cancel_picture, .set_parameters = set_parameters,
    .get_parameters = get_parameters, .put_parameters = put_parameters,
    .send_command = send_command, .release = release, .dump = dump,
};

/* ---- open and close ---- */
static int device_close(hw_device_t *h)
{
    struct dev *d = (struct dev *)h;
    d->closing = 1;
    call(&d->base, C_CLOSE, 0, 0, 0);
    shutdown(d->win, SHUT_RDWR);
    shutdown(d->cb, SHUT_RDWR);
    pthread_join(d->win_thread, NULL);
    pthread_join(d->cb_thread, NULL);
    close(d->win); close(d->cb); close(d->cmd);
    while (d->mem) mem_free(d, d->mem->id);
    forget_frames(d);
    if (d->meta) d->meta->release(d->meta);
    free(d);
    return 0;
}

static int server_connect(void)
{
    struct sockaddr_un a;
    int s = socket(AF_UNIX, SOCK_SEQPACKET, 0);
    if (s < 0) return -1;
    memset(&a, 0, sizeof(a));
    a.sun_family = AF_UNIX;
    strcpy(a.sun_path, BRIDGE_SOCKET);
    if (connect(s, (struct sockaddr *)&a, sizeof(a))) { ALOGE("camera_server: %s", strerror(errno)); close(s); return -1; }
    return s;
}

static int device_open(const hw_module_t *module, const char *name, hw_device_t **out)
{
    struct dev *d = calloc(1, sizeof(*d));
    int w[2] = { -1, -1 }, c[2] = { -1, -1 }, theirs[2], r = -ENODEV;
    if (!d) return -ENOMEM;
    d->cmd = server_connect();
    if (d->cmd < 0 || socketpair(AF_UNIX, SOCK_SEQPACKET, 0, w) || socketpair(AF_UNIX, SOCK_SEQPACKET, 0, c)) goto fail;
    pthread_mutex_init(&d->cmd_lock, NULL);
    pthread_mutex_init(&d->mem_lock, NULL);
    d->win = w[0]; d->cb = c[0];
    theirs[0] = w[1]; theirs[1] = c[1];
    d->base.common.tag = HARDWARE_DEVICE_TAG;
    d->base.common.version = CAMERA_DEVICE_API_VERSION_1_0;
    d->base.common.module = (hw_module_t *)module;
    d->base.common.close = device_close;
    d->base.ops = &g_ops;
    pthread_create(&d->win_thread, NULL, win_loop, d);
    pthread_create(&d->cb_thread, NULL, cb_loop, d);
    d->cm.a[0] = atoi(name);
    d->cm.len = 0;
    r = call_locked(d, C_OPEN, theirs, 2);
    close(w[1]); close(c[1]);
    if (r) { ALOGE("camera %s did not open: %d", name, r); device_close(&d->base.common); return r; }
    *out = &d->base.common;
    return 0;
fail:
    if (w[0] >= 0) { close(w[0]); close(w[1]); }
    if (d->cmd >= 0) close(d->cmd);
    free(d);
    return r;
}

/* Fixed answers: the media server asks at boot, before the camera is ready */
static int get_number_of_cameras(void) { return 2; }
static int get_camera_info(int id, struct camera_info *info)
{
    if (id < 0 || id > 1) return -EINVAL;
    info->facing = id ? CAMERA_FACING_FRONT : CAMERA_FACING_BACK;
    info->orientation = id ? 270 : 90;
    return 0;
}

static hw_module_methods_t g_methods = { .open = device_open };

camera_module_t HAL_MODULE_INFO_SYM = {
    .common = {
        .tag = HARDWARE_MODULE_TAG,
        .module_api_version = CAMERA_MODULE_API_VERSION_1_0,
        .hal_api_version = HARDWARE_HAL_API_VERSION,
        .id = CAMERA_HARDWARE_MODULE_ID,
        .name = "athene camera bridge",
        .author = "athene port",
        .methods = &g_methods,
    },
    .get_number_of_cameras = get_number_of_cameras,
    .get_camera_info = get_camera_info,
};
