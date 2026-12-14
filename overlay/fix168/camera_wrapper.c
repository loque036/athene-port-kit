/*
 * local (168): camera HAL wrapper that adds torch (flashlight) support.
 *
 * Motorola's camera.msm8952.so reports camera module API 2.3 and has no set_torch_mode, so
 * the camera provider says torch is not supported and the flashlight tile stays unavailable.
 * (Before Android 13, the camera service could fall back to opening the camera with
 * FLASH_MODE_TORCH; that fallback is gone.) This module (camera.athene, selected by
 * ro.hardware.camera=athene) loads the Motorola module, passes everything through, reports
 * API 2.4 and drives the flash LED through the qpnp flash LED driver in sysfs: the torch
 * current (led:torch_0) and the switch LED that fires it (led:switch). (The msm camera-flash
 * torch LED, torch-light0, only sets the torch current and leaves the switch off.)
 * While a camera is open the torch is off and reported as not available.
 */
#include <dlfcn.h>
#include <errno.h>
#include <fcntl.h>
#include <pthread.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>

#include <time.h>

#include <hardware/camera3.h>
#include <hardware/camera_common.h>
#include <hardware/hardware.h>
#include <log/log.h>
#include <system/camera_metadata.h>

#undef LOG_TAG
#define LOG_TAG "CameraWrapper"

#define VENDOR_MODULE "camera.msm8952.so"
#define TORCH_PATH "/sys/class/leds/led:torch_0/brightness"
#define SWITCH_PATH "/sys/class/leds/led:switch/brightness"
#define TORCH1_PATH "/sys/class/leds/led:torch_1/brightness"
/*
 * local (171): torch strength. The qpnp flash LED driver takes the torch current in mA
 * (led:torch_0, max 200). Level 1..10 = 20..200 mA; the default level 5 is the 100 mA the
 * plain torch always used. The camera service reaches camera_set_torch_strength() through
 * the camera provider (see fix171.py).
 */
#define TORCH_MAX_LEVEL 10
#define TORCH_DEFAULT_LEVEL 5
#define TORCH_MA_PER_LEVEL 20
#define TORCH_CAMERA 0
#define MAX_OPEN 4

static camera_module_t* vendor;
static const camera_module_callbacks_t* callbacks;
static pthread_mutex_t lock = PTHREAD_MUTEX_INITIALIZER;
static int torch_on;
static int open_count;

/*
 * local (175): when an app stops its repeating request and then reconfigures the session (a
 * new capture session, without abortCaptures), the camera service waits for every request
 * to finish. Motorola's HAL keeps the buffer of the last preview frame inside the ISP until
 * another request arrives, so that request never finishes; after 5 s the service fails with
 * "Error waiting to drain: Connection timed out" and the session switch fails (test app back
 * camera video and RAW). The wrapper tracks the outstanding buffers of each request. When
 * no new request came for 1 s, nothing completed for 1 s and no outstanding request has a
 * still capture (JPEG/RAW) or reprocess buffer, it calls the HAL's flush, which returns the
 * stuck buffers as errors.
 */
#define MAX_PENDING 64
/*
 * local (226): 400 ms instead of 1 s. Starting a recording is such a session switch, so every
 * Moto Camera recording waited the full timeout before it started. A working HAL completes a
 * frame at least every 111 ms (slowest preview: 9 fps), and still captures are excluded below,
 * so 400 ms without a new request and without progress still means stuck.
 */
#define STALL_MS 400

struct pending {
    uint32_t frame;
    int bufs;
    int still;
    int used;
};

struct cb_wrap {
    camera3_callback_ops_t ops; /* first: the HAL passes this pointer back */
    int slot;
};

static struct {
    hw_device_t* dev;
    int (*close)(hw_device_t*);
    int closing;
    int flushing;
    const camera3_device_ops_t* vops;
    camera3_device_ops_t ops;
    const camera3_callback_ops_t* fwk_cb;
    struct cb_wrap cb;
    struct pending pend[MAX_PENDING];
    int npend;
    int64_t last_req;
    int64_t last_progress;
    /* local (230): flash for camera2 apps, see tf_request() */
    int has_flash;
    camera_metadata_t* last_settings; /* last settings the framework sent (not ours) */
    int hal_has_ours;                 /* the HAL's current settings are a tf_request() copy */
    uint8_t last_ae_state;
    int tf_active;
    uint8_t tf_orig_ae;
    int64_t tf_start;
    int tf_still_set;
    uint32_t tf_still_frame;
    /* local (231): autofocus under the torch, see tf_request() */
    int tf_af;                /* 0 none, 1 app's AF trigger held back, 2 our AF scan sent */
    int tf_af_ready;          /* enough torch-lit frames seen to start the scan */
    uint8_t tf_orig_af;       /* the app's AF mode */
    uint32_t tf_first_frame;  /* first request sent with the torch */
    uint32_t tf_af_frame;     /* request carrying our AF trigger */
} opened[MAX_OPEN];

static pthread_cond_t flush_done = PTHREAD_COND_INITIALIZER;
static pthread_t watchdog;
static int watchdog_started;

static int load_vendor(void) {
    if (vendor) return 0;
    void* h = dlopen(VENDOR_MODULE, RTLD_NOW);
    if (!h) {
        ALOGE("dlopen %s: %s", VENDOR_MODULE, dlerror());
        return -EINVAL;
    }
    vendor = (camera_module_t*)dlsym(h, HAL_MODULE_INFO_SYM_AS_STR);
    if (!vendor) {
        ALOGE("no %s in %s", HAL_MODULE_INFO_SYM_AS_STR, VENDOR_MODULE);
        dlclose(h);
        return -EINVAL;
    }
    vendor->common.dso = h;
    ALOGI("loaded %s, module API %x", VENDOR_MODULE, vendor->common.module_api_version);
    return 0;
}

static int write_node(const char* path, const char* v) {
    int fd = open(path, O_WRONLY | O_CLOEXEC);
    if (fd < 0) {
        ALOGE("open %s: %s", path, strerror(errno));
        return -errno;
    }
    ssize_t n = write(fd, v, strlen(v));
    int err = n < 0 ? -errno : 0;
    close(fd);
    if (err) ALOGE("write %s: %s", path, strerror(-err));
    return err;
}

/* local (171): diagnostics: what the driver holds after a change (shell cannot read sysfs_leds) */
static void read_node(const char* path, char* buf, size_t len) {
    int fd = open(path, O_RDONLY | O_CLOEXEC);
    ssize_t n = fd < 0 ? -1 : read(fd, buf, len - 1);
    if (fd >= 0) close(fd);
    if (n < 0) {
        snprintf(buf, len, "err %d", errno);
        return;
    }
    while (n > 0 && (buf[n - 1] == '\n' || buf[n - 1] == ' ')) n--;
    buf[n] = 0;
}

static void log_torch_nodes(const char* when) {
    char t0[24], t1[24], sw[24];
    read_node(TORCH_PATH, t0, sizeof(t0));
    read_node(TORCH1_PATH, t1, sizeof(t1));
    read_node(SWITCH_PATH, sw, sizeof(sw));
    ALOGI("torch nodes %s: torch_0=%s torch_1=%s switch=%s", when, t0, t1, sw);
}

static void log_led_list(void) {
    static int done;
    if (done) return;
    done = 1;
    static const char* names[] = { "led:torch_0", "led:torch_1", "led:switch", "led:flash_0",
                                   "led:flash_1", "torch-light0", "torch-light1", "flashlight" };
    for (size_t i = 0; i < sizeof(names) / sizeof(names[0]); i++) {
        char p[96], mx[24], cur[24];
        snprintf(p, sizeof(p), "/sys/class/leds/%s/max_brightness", names[i]);
        read_node(p, mx, sizeof(mx));
        snprintf(p, sizeof(p), "/sys/class/leds/%s/brightness", names[i]);
        read_node(p, cur, sizeof(cur));
        ALOGI("led %s: max=%s now=%s", names[i], mx, cur);
    }
}

/*
 * local (171) v3: set both torch channels (the camera flash driver also drives torch_0 and
 * torch_1 together), then write the switch. A torch_N write only stores the current; the
 * switch write queues the driver work, which writes both current registers whether the torch
 * is already on or not, so a level change needs no off/on (v1/v2 switched off first: the light
 * blinked at every step). v2 found that "0" then "1" at once could leave the light off.
 */
static int write_torch_level(int level) {
    char v[16];
    log_led_list();
    snprintf(v, sizeof(v), "%d", level * TORCH_MA_PER_LEVEL);
    int err = write_node(TORCH_PATH, v);
    int err1 = write_node(TORCH1_PATH, v);
    if (err1) ALOGW("torch_1: %d", err1);
    err = err ? err : write_node(SWITCH_PATH, "1");
    log_torch_nodes("after level");
    return err;
}

static int write_torch(int on) {
    if (on) return write_torch_level(TORCH_DEFAULT_LEVEL);
    int err = write_node(SWITCH_PATH, "0");
    int err2 = write_node(TORCH_PATH, "0");
    write_node(TORCH1_PATH, "0");
    log_torch_nodes("after off");
    return err ? err : err2;
}

static void torch_status(int status) {
    if (callbacks && callbacks->torch_mode_status_change)
        callbacks->torch_mode_status_change(callbacks, "0", status);
}

static int get_number_of_cameras(void) {
    return load_vendor() ? 0 : vendor->get_number_of_cameras();
}

/*
 * local (173): the front sensor (ov5693) has no working RAW path. Motorola's HAL still lists
 * the RAW capability and RAW_SENSOR streams for it, and starting a RAW stream crashes
 * mm-qcamera-daemon (NULL read in mct_bus_handler_thread_run), which takes every open camera
 * down. Stock 8.1 (HAL1, LEGACY) never offered RAW. Report camera 1 without RAW so apps don't
 * ask for it.
 *
 * local (176): the back sensor fails the same way. With preview + RAW16 4160x3120 the RDI path
 * delivers two frames, the sensor stops sending start-of-frame, and after ~2.5 s the daemon
 * forces a tombstone in mct_bus_handler_thread_run (same NULL read). RAW is removed from every
 * camera.
 */
#define MAX_CAMERAS 4
static camera_metadata_t* fixed_info[MAX_CAMERAS];

static int is_raw_format(int64_t f) {
    /* HAL_PIXEL_FORMAT_RAW16, RAW_OPAQUE, RAW10, RAW12 */
    return f == 0x20 || f == 0x24 || f == 0x25 || f == 0x26;
}

/* entries are groups of 4 values, the first being the pixel format */
static void drop_raw_quads(camera_metadata_t* m, uint32_t tag) {
    camera_metadata_entry_t e;
    if (find_camera_metadata_entry(m, tag, &e) || e.count % 4) return;
    int is64 = e.type == TYPE_INT64;
    size_t sz = is64 ? sizeof(int64_t) : sizeof(int32_t);
    uint8_t* out = malloc(e.count * sz);
    if (!out) return;
    size_t n = 0;
    for (size_t i = 0; i < e.count; i += 4) {
        int64_t f = is64 ? e.data.i64[i] : e.data.i32[i];
        if (is_raw_format(f)) continue;
        memcpy(out + n * sz, is64 ? (const void*)&e.data.i64[i] : (const void*)&e.data.i32[i],
               4 * sz);
        n += 4;
    }
    if (n != e.count && update_camera_metadata_entry(m, e.index, out, n, NULL))
        ALOGE("tag %x: update failed", tag);
    free(out);
}

/* deprecated android.scaler.availableFormats: a plain list of formats */
static void drop_raw_formats(camera_metadata_t* m) {
    camera_metadata_entry_t e;
    if (find_camera_metadata_entry(m, ANDROID_SCALER_AVAILABLE_FORMATS, &e)) return;
    int32_t f[64];
    size_t n = 0;
    for (size_t i = 0; i < e.count && n < 64; i++)
        if (!is_raw_format(e.data.i32[i])) f[n++] = e.data.i32[i];
    if (n != e.count) update_camera_metadata_entry(m, e.index, f, n, NULL);
}

static camera_metadata_t* without_raw(const camera_metadata_t* src) {
    camera_metadata_t* m = clone_camera_metadata(src);
    if (!m) return NULL;
    camera_metadata_entry_t e;
    if (!find_camera_metadata_entry(m, ANDROID_REQUEST_AVAILABLE_CAPABILITIES, &e)) {
        uint8_t caps[64];
        size_t n = 0;
        for (size_t i = 0; i < e.count && n < sizeof(caps); i++)
            if (e.data.u8[i] != ANDROID_REQUEST_AVAILABLE_CAPABILITIES_RAW) caps[n++] = e.data.u8[i];
        if (n != e.count) update_camera_metadata_entry(m, e.index, caps, n, NULL);
    }
    drop_raw_quads(m, ANDROID_SCALER_AVAILABLE_STREAM_CONFIGURATIONS);
    drop_raw_quads(m, ANDROID_SCALER_AVAILABLE_MIN_FRAME_DURATIONS);
    drop_raw_quads(m, ANDROID_SCALER_AVAILABLE_STALL_DURATIONS);
    drop_raw_formats(m);
    /* deprecated RAW size lists */
    if (!find_camera_metadata_entry(m, ANDROID_SCALER_AVAILABLE_RAW_SIZES, &e))
        delete_camera_metadata_entry(m, e.index);
    if (!find_camera_metadata_entry(m, ANDROID_SCALER_AVAILABLE_RAW_MIN_DURATIONS, &e))
        delete_camera_metadata_entry(m, e.index);
    return m;
}

/* local (171): report the torch strength levels on the camera with the flash unit */
static camera_metadata_t* with_torch_levels(camera_metadata_t* m) {
    camera_metadata_entry_t e;
    if (find_camera_metadata_entry(m, ANDROID_FLASH_INFO_AVAILABLE, &e) || e.count != 1 ||
        e.data.u8[0] != ANDROID_FLASH_INFO_AVAILABLE_TRUE)
        return m;
    camera_metadata_t* n = allocate_camera_metadata(get_camera_metadata_entry_count(m) + 2,
                                                    get_camera_metadata_data_count(m) + 16);
    if (!n) return m;
    int32_t max = TORCH_MAX_LEVEL, def = TORCH_DEFAULT_LEVEL;
    if (append_camera_metadata(n, m) ||
        add_camera_metadata_entry(n, ANDROID_FLASH_INFO_STRENGTH_MAXIMUM_LEVEL, &max, 1) ||
        add_camera_metadata_entry(n, ANDROID_FLASH_INFO_STRENGTH_DEFAULT_LEVEL, &def, 1)) {
        ALOGE("torch strength levels: metadata update failed");
        free_camera_metadata(n);
        return m;
    }
    free_camera_metadata(m);
    return n;
}

static int get_camera_info(int id, struct camera_info* info) {
    if (load_vendor()) return -EINVAL;
    int ret = vendor->get_camera_info(id, info);
    if (ret || id >= MAX_CAMERAS || !info->static_camera_characteristics)
        return ret;
    pthread_mutex_lock(&lock);
    if (!fixed_info[id]) {
        fixed_info[id] = without_raw(info->static_camera_characteristics);
        ALOGI("camera %d: RAW %s", id, fixed_info[id] ? "removed" : "kept (clone failed)");
        if (fixed_info[id] && id == TORCH_CAMERA) fixed_info[id] = with_torch_levels(fixed_info[id]);
    }
    if (fixed_info[id]) info->static_camera_characteristics = fixed_info[id];
    pthread_mutex_unlock(&lock);
    return ret;
}

static int set_callbacks(const camera_module_callbacks_t* cb) {
    if (load_vendor()) return -EINVAL;
    callbacks = cb;
    return vendor->set_callbacks(cb);
}

static void get_vendor_tag_ops(vendor_tag_ops_t* ops) {
    if (!load_vendor() && vendor->get_vendor_tag_ops) vendor->get_vendor_tag_ops(ops);
}

static int set_torch_mode(const char* camera_id, bool enabled) {
    if (!camera_id || atoi(camera_id) != TORCH_CAMERA) return -ENOSYS;
    pthread_mutex_lock(&lock);
    int ret;
    if (open_count > 0) {
        ret = -EBUSY;
    } else {
        ret = write_torch(enabled);
        if (!ret) {
            torch_on = enabled;
            torch_status(enabled ? TORCH_MODE_STATUS_AVAILABLE_ON : TORCH_MODE_STATUS_AVAILABLE_OFF);
        }
    }
    pthread_mutex_unlock(&lock);
    return ret;
}

/*
 * local (171): turn the torch on at a strength level (1..TORCH_MAX_LEVEL), or change the level
 * while it is on. Not part of camera_module_t: the camera provider looks it up with dlsym on
 * this module's handle.
 */
__attribute__((visibility("default")))
int camera_set_torch_strength(const char* camera_id, int level) {
    if (!camera_id || atoi(camera_id) != TORCH_CAMERA) return -ENOSYS;
    if (level < 1 || level > TORCH_MAX_LEVEL) return -EINVAL;
    pthread_mutex_lock(&lock);
    int ret;
    if (open_count > 0) {
        ret = -EBUSY;
    } else {
        ret = write_torch_level(level);
        if (!ret) {
            if (!torch_on) torch_status(TORCH_MODE_STATUS_AVAILABLE_ON);
            torch_on = 1;
        }
    }
    pthread_mutex_unlock(&lock);
    ALOGI("torch strength %d (%d mA): %d", level, level * TORCH_MA_PER_LEVEL, ret);
    return ret;
}

static int64_t now_ms(void) {
    struct timespec ts;
    clock_gettime(CLOCK_MONOTONIC, &ts);
    return (int64_t)ts.tv_sec * 1000 + ts.tv_nsec / 1000000;
}

/* called with lock held */
static int slot_of(const camera3_device_t* dev) {
    for (int i = 0; i < MAX_OPEN; i++)
        if (opened[i].dev == (const hw_device_t*)dev) return i;
    return -1;
}

static int is_still_format(int f) {
    return f == HAL_PIXEL_FORMAT_BLOB || is_raw_format(f);
}

/*
 * local (230): flash photos in apps that use the camera2 API (LineageOS camera: flash on and
 * auto never fired). Motorola's HAL reports AE converged right after the precapture trigger,
 * before its own pre-flash, so the app takes the picture at once; the pre-flash then runs during
 * the still and the main flash misses the frame (JPEG "flash did not fire"). Even with proper
 * waiting the main flash misses the frame on this HAL (see fix 212, which lights Moto Camera's
 * flash photos with the torch for the same reason). The wrapper does the same for camera2: when
 * a request triggers AE precapture with AE mode ON_ALWAYS_FLASH, or ON_AUTO_FLASH while the HAL
 * reports FLASH_REQUIRED, it sends the HAL AE mode ON + flash mode TORCH from then on, reports
 * AE state PRECAPTURE for TF_SETTLE_MS so the app waits until AE has adapted to the torch light,
 * and goes back to the app's own settings when the still capture (BLOB buffer) is back, on a
 * precapture cancel, when the app leaves the flash AE modes, or after TF_TIMEOUT_MS. Results
 * keep reporting the app's AE mode. Camera1 apps (Camera2Client, 212) already switch to the
 * torch before a flash still, so they never start this.
 *
 * local (231): apps send the AF trigger in the same request as the precapture trigger, so the
 * HAL locked focus on the dark scene at once (AF locked in the first result) and every torch-lit
 * photo was out of focus. While the torch is on, the app's AF trigger is held back and results
 * report AF ACTIVE_SCAN; once TF_AF_FRAMES results have come back with the torch on, the wrapper
 * sends AF mode AUTO + AF trigger START itself (a full scan under the torch light) and passes the
 * HAL's AF state through from that request on. AF mode AUTO stays until the torch is off, so the
 * lens stays where it focused for the still; results keep reporting the app's AF mode.
 */
#define TF_SETTLE_MS 700
#define TF_TIMEOUT_MS 5000
#define TF_AF_FRAMES 2

static int md_u8(const camera_metadata_t* m, uint32_t tag, uint8_t* v) {
    camera_metadata_ro_entry_t e;
    if (!m || find_camera_metadata_ro_entry(m, tag, &e) || e.count < 1) return 0;
    *v = e.data.u8[0];
    return 1;
}

static int md_set_u8(camera_metadata_t* m, uint32_t tag, uint8_t v) {
    camera_metadata_entry_t e;
    if (!find_camera_metadata_entry(m, tag, &e))
        return update_camera_metadata_entry(m, e.index, &v, 1, NULL);
    return add_camera_metadata_entry(m, tag, &v, 1);
}

/* a copy of m with room for a few more entries */
static camera_metadata_t* md_copy(const camera_metadata_t* m) {
    camera_metadata_t* c = allocate_camera_metadata(get_camera_metadata_entry_count(m) + 4,
                                                    get_camera_metadata_data_count(m) + 32);
    if (c && append_camera_metadata(c, m)) {
        free_camera_metadata(c);
        c = NULL;
    }
    return c;
}

/* called with lock held; returns the settings to send (ours, or NULL for the request's own) */
static camera_metadata_t* tf_request(int s, const camera3_capture_request_t* r) {
    if (!opened[s].has_flash) return NULL;
    if (r->settings) {
        camera_metadata_t* c = clone_camera_metadata(r->settings);
        if (c) {
            if (opened[s].last_settings) free_camera_metadata(opened[s].last_settings);
            opened[s].last_settings = c;
        }
    }
    const camera_metadata_t* app = r->settings ? r->settings : opened[s].last_settings;
    uint8_t ae = 0, trig = ANDROID_CONTROL_AE_PRECAPTURE_TRIGGER_IDLE;
    int have_ae = md_u8(app, ANDROID_CONTROL_AE_MODE, &ae);
    md_u8(r->settings, ANDROID_CONTROL_AE_PRECAPTURE_TRIGGER, &trig);
    int flash_ae = have_ae && (ae == ANDROID_CONTROL_AE_MODE_ON_ALWAYS_FLASH ||
                               ae == ANDROID_CONTROL_AE_MODE_ON_AUTO_FLASH);
    int64_t t = now_ms();
    if (!opened[s].tf_active && trig == ANDROID_CONTROL_AE_PRECAPTURE_TRIGGER_START &&
        (ae == ANDROID_CONTROL_AE_MODE_ON_ALWAYS_FLASH ||
         (ae == ANDROID_CONTROL_AE_MODE_ON_AUTO_FLASH &&
          opened[s].last_ae_state == ANDROID_CONTROL_AE_STATE_FLASH_REQUIRED))) {
        opened[s].tf_active = 1;
        opened[s].tf_orig_ae = ae;
        opened[s].tf_start = t;
        opened[s].tf_still_set = 0;
        opened[s].tf_af = 0;
        opened[s].tf_af_ready = 0;
        opened[s].tf_first_frame = r->frame_number;
        ALOGI("flash: torch for the precapture of frame %u (AE mode %u)", r->frame_number, ae);
    } else if (opened[s].tf_active &&
               (trig == ANDROID_CONTROL_AE_PRECAPTURE_TRIGGER_CANCEL || !flash_ae ||
                t - opened[s].tf_start > TF_TIMEOUT_MS)) {
        opened[s].tf_active = 0;
        ALOGI("flash: torch off at frame %u (%s)", r->frame_number,
              trig == ANDROID_CONTROL_AE_PRECAPTURE_TRIGGER_CANCEL ? "cancel" :
              !flash_ae ? "AE mode changed" : "timeout");
    }
    if (opened[s].tf_active) {
        for (uint32_t i = 0; i < r->num_output_buffers; i++) {
            if (r->output_buffers[i].stream->format == HAL_PIXEL_FORMAT_BLOB) {
                opened[s].tf_still_set = 1;
                opened[s].tf_still_frame = r->frame_number;
            }
        }
        if (!app) return NULL;
        camera_metadata_t* c = md_copy(app);
        if (!c) return NULL;
        if (md_set_u8(c, ANDROID_CONTROL_AE_MODE, ANDROID_CONTROL_AE_MODE_ON) ||
            md_set_u8(c, ANDROID_FLASH_MODE, ANDROID_FLASH_MODE_TORCH)) {
            free_camera_metadata(c);
            return NULL;
        }
        /* local (231): focus under the torch light, not on the dark scene */
        uint8_t afm = 0, aft = ANDROID_CONTROL_AF_TRIGGER_IDLE;
        int have_afm = md_u8(app, ANDROID_CONTROL_AF_MODE, &afm);
        md_u8(r->settings, ANDROID_CONTROL_AF_TRIGGER, &aft);
        if (opened[s].tf_af == 0 && aft == ANDROID_CONTROL_AF_TRIGGER_START && have_afm &&
            (afm == ANDROID_CONTROL_AF_MODE_AUTO || afm == ANDROID_CONTROL_AF_MODE_MACRO ||
             afm == ANDROID_CONTROL_AF_MODE_CONTINUOUS_PICTURE ||
             afm == ANDROID_CONTROL_AF_MODE_CONTINUOUS_VIDEO)) {
            opened[s].tf_af = 1;
            opened[s].tf_orig_af = afm;
            ALOGI("flash: AF trigger of frame %u held until the torch lights the scene",
                  r->frame_number);
        }
        if (opened[s].tf_af == 1 && opened[s].tf_af_ready) {
            opened[s].tf_af = 2;
            opened[s].tf_af_frame = r->frame_number;
            if (md_set_u8(c, ANDROID_CONTROL_AF_MODE, ANDROID_CONTROL_AF_MODE_AUTO) ||
                md_set_u8(c, ANDROID_CONTROL_AF_TRIGGER, ANDROID_CONTROL_AF_TRIGGER_START)) {
                free_camera_metadata(c);
                return NULL;
            }
            ALOGI("flash: AF scan under the torch at frame %u", r->frame_number);
        } else if (opened[s].tf_af) {
            if ((opened[s].tf_af == 2 &&
                 md_set_u8(c, ANDROID_CONTROL_AF_MODE, ANDROID_CONTROL_AF_MODE_AUTO)) ||
                md_set_u8(c, ANDROID_CONTROL_AF_TRIGGER, ANDROID_CONTROL_AF_TRIGGER_IDLE)) {
                free_camera_metadata(c);
                return NULL;
            }
        }
        opened[s].hal_has_ours = 1;
        return c;
    }
    if (!r->settings && opened[s].hal_has_ours && opened[s].last_settings) {
        /* "same settings as before" would keep the torch: send the app's own once */
        camera_metadata_t* c = clone_camera_metadata(opened[s].last_settings);
        if (c) opened[s].hal_has_ours = 0;
        return c;
    }
    if (r->settings) opened[s].hal_has_ours = 0;
    return NULL;
}

/* called with lock held; returns a changed copy of the result metadata, or NULL */
static camera_metadata_t* tf_result(int s, const camera3_capture_result_t* r) {
    if (!opened[s].has_flash) return NULL;
    uint8_t st;
    int have_st = md_u8(r->result, ANDROID_CONTROL_AE_STATE, &st);
    if (have_st && !opened[s].tf_active) opened[s].last_ae_state = st;
    if (!opened[s].tf_active || !r->result) return NULL;
    int settle = have_st && now_ms() - opened[s].tf_start < TF_SETTLE_MS;
    uint8_t ae;
    int fix_ae = md_u8(r->result, ANDROID_CONTROL_AE_MODE, &ae) && ae != opened[s].tf_orig_ae;
    /* local (231) */
    uint8_t afs, afm;
    int have_afs = md_u8(r->result, ANDROID_CONTROL_AF_STATE, &afs);
    if (opened[s].tf_af == 1 && have_afs &&
        r->frame_number >= opened[s].tf_first_frame + TF_AF_FRAMES)
        opened[s].tf_af_ready = 1;
    int scan = have_afs && (opened[s].tf_af == 1 ||
               (opened[s].tf_af == 2 && r->frame_number < opened[s].tf_af_frame));
    int fix_af = opened[s].tf_af && md_u8(r->result, ANDROID_CONTROL_AF_MODE, &afm) &&
                 afm != opened[s].tf_orig_af;
    if (!settle && !fix_ae && !scan && !fix_af) return NULL;
    camera_metadata_t* c = md_copy(r->result);
    if (!c) return NULL;
    if (settle) md_set_u8(c, ANDROID_CONTROL_AE_STATE, ANDROID_CONTROL_AE_STATE_PRECAPTURE);
    if (fix_ae) md_set_u8(c, ANDROID_CONTROL_AE_MODE, opened[s].tf_orig_ae);
    if (scan) md_set_u8(c, ANDROID_CONTROL_AF_STATE, ANDROID_CONTROL_AF_STATE_ACTIVE_SCAN);
    if (fix_af) md_set_u8(c, ANDROID_CONTROL_AF_MODE, opened[s].tf_orig_af);
    return c;
}

static void pend_drop(int s, int idx) {
    opened[s].pend[idx] = opened[s].pend[--opened[s].npend];
}

static int pend_find(int s, uint32_t frame) {
    for (int i = 0; i < opened[s].npend; i++)
        if (opened[s].pend[i].frame == frame) return i;
    return -1;
}

static void cb_result(const camera3_callback_ops_t* ops, const camera3_capture_result_t* r) {
    const struct cb_wrap* w = (const struct cb_wrap*)ops;
    int s = w->slot;
    pthread_mutex_lock(&lock);
    const camera3_callback_ops_t* fwk = opened[s].fwk_cb;
    int n = (int)r->num_output_buffers + (r->input_buffer ? 1 : 0);
    if (n > 0) {
        opened[s].last_progress = now_ms();
        int i = pend_find(s, r->frame_number);
        if (i >= 0 && (opened[s].pend[i].bufs -= n) <= 0) pend_drop(s, i);
    }
    /* local (230) */
    camera_metadata_t* fixed = tf_result(s, r);
    if (opened[s].tf_active && opened[s].tf_still_set && r->frame_number == opened[s].tf_still_frame) {
        for (uint32_t i = 0; i < r->num_output_buffers; i++) {
            if (r->output_buffers[i].stream->format == HAL_PIXEL_FORMAT_BLOB) {
                opened[s].tf_active = 0;
                ALOGI("flash: still frame %u done, torch off", r->frame_number);
            }
        }
    }
    pthread_mutex_unlock(&lock);
    if (fixed) {
        camera3_capture_result_t rr = *r;
        rr.result = fixed;
        fwk->process_capture_result(fwk, &rr);
        free_camera_metadata(fixed);
    } else {
        fwk->process_capture_result(fwk, r);
    }
}

static void cb_notify(const camera3_callback_ops_t* ops, const camera3_notify_msg_t* m) {
    const struct cb_wrap* w = (const struct cb_wrap*)ops;
    int s = w->slot;
    pthread_mutex_lock(&lock);
    const camera3_callback_ops_t* fwk = opened[s].fwk_cb;
    if (m->type == CAMERA3_MSG_ERROR && m->message.error.error_code == CAMERA3_MSG_ERROR_DEVICE)
        opened[s].npend = 0;
    pthread_mutex_unlock(&lock);
    fwk->notify(fwk, m);
}

static int dev_initialize(const camera3_device_t* dev, const camera3_callback_ops_t* cb) {
    pthread_mutex_lock(&lock);
    int s = slot_of(dev);
    const camera3_device_ops_t* vops = s >= 0 ? opened[s].vops : NULL;
    if (s >= 0) {
        opened[s].fwk_cb = cb;
        opened[s].cb.ops = *cb;
        opened[s].cb.ops.process_capture_result = cb_result;
        opened[s].cb.ops.notify = cb_notify;
        opened[s].cb.slot = s;
    }
    pthread_mutex_unlock(&lock);
    if (!vops) return -ENODEV;
    return vops->initialize(dev, &opened[s].cb.ops);
}

static int dev_configure_streams(const camera3_device_t* dev, camera3_stream_configuration_t* c) {
    pthread_mutex_lock(&lock);
    int s = slot_of(dev);
    const camera3_device_ops_t* vops = s >= 0 ? opened[s].vops : NULL;
    if (s >= 0) opened[s].npend = 0;
    pthread_mutex_unlock(&lock);
    return vops ? vops->configure_streams(dev, c) : -ENODEV;
}

static int dev_process_capture_request(const camera3_device_t* dev, camera3_capture_request_t* r) {
    pthread_mutex_lock(&lock);
    int s = slot_of(dev);
    const camera3_device_ops_t* vops = s >= 0 ? opened[s].vops : NULL;
    int tracked = 0;
    camera_metadata_t* ours = s >= 0 ? tf_request(s, r) : NULL; /* local (230) */
    if (s >= 0) {
        int64_t t = now_ms();
        opened[s].last_req = t;
        opened[s].last_progress = t;
        if (opened[s].npend < MAX_PENDING) {
            struct pending* p = &opened[s].pend[opened[s].npend++];
            p->frame = r->frame_number;
            p->bufs = (int)r->num_output_buffers + (r->input_buffer ? 1 : 0);
            p->still = r->input_buffer != NULL;
            for (uint32_t i = 0; i < r->num_output_buffers; i++)
                if (is_still_format(r->output_buffers[i].stream->format)) p->still = 1;
            tracked = 1;
        }
    }
    pthread_mutex_unlock(&lock);
    if (!vops) {
        if (ours) free_camera_metadata(ours);
        return -ENODEV;
    }
    int ret;
    if (ours) {
        camera3_capture_request_t rr = *r;
        rr.settings = ours;
        ret = vops->process_capture_request(dev, &rr);
        free_camera_metadata(ours); /* the HAL copies the settings during the call */
    } else {
        ret = vops->process_capture_request(dev, r);
    }
    if (ret && tracked) {
        pthread_mutex_lock(&lock);
        int i = pend_find(s, r->frame_number);
        if (i >= 0) pend_drop(s, i);
        pthread_mutex_unlock(&lock);
    }
    return ret;
}

static void* watchdog_loop(void* arg) {
    (void)arg;
    for (;;) {
        usleep(50 * 1000); /* local (226): was 100 ms */
        pthread_mutex_lock(&lock);
        int64_t t = now_ms();
        for (int s = 0; s < MAX_OPEN; s++) {
            if (!opened[s].dev || opened[s].closing || opened[s].flushing || !opened[s].npend ||
                t - opened[s].last_req < STALL_MS || t - opened[s].last_progress < STALL_MS)
                continue;
            int still = 0;
            for (int i = 0; i < opened[s].npend; i++) still |= opened[s].pend[i].still;
            if (still) continue;
            int n = opened[s].npend;
            uint32_t first = opened[s].pend[0].frame;
            const camera3_device_t* dev = (const camera3_device_t*)opened[s].dev;
            const camera3_device_ops_t* vops = opened[s].vops;
            opened[s].flushing = 1;
            pthread_mutex_unlock(&lock);
            ALOGW("%d request(s) stuck (frame %u, no new request for %d ms): flushing", n, first,
                  (int)(t - opened[s].last_req));
            int ret = vops->flush(dev);
            pthread_mutex_lock(&lock);
            ALOGI("flush: %d, %d request(s) left", ret, opened[s].npend);
            opened[s].npend = 0;
            opened[s].flushing = 0;
            opened[s].last_progress = now_ms();
            pthread_cond_broadcast(&flush_done);
        }
        pthread_mutex_unlock(&lock);
    }
    return NULL;
}

static int device_close(hw_device_t* dev) {
    int (*orig)(hw_device_t*) = NULL;
    int slot = -1;
    pthread_mutex_lock(&lock);
    for (int i = 0; i < MAX_OPEN; i++) {
        if (opened[i].dev == dev) {
            orig = opened[i].close;
            opened[i].closing = 1;
            slot = i;
            break;
        }
    }
    while (slot >= 0 && opened[slot].flushing) pthread_cond_wait(&flush_done, &lock);
    pthread_mutex_unlock(&lock);
    int ret = orig ? orig(dev) : -EINVAL;
    pthread_mutex_lock(&lock);
    if (slot >= 0) {
        opened[slot].dev = NULL;
        opened[slot].closing = 0;
        opened[slot].npend = 0;
        opened[slot].fwk_cb = NULL;
        if (opened[slot].last_settings) free_camera_metadata(opened[slot].last_settings);
        opened[slot].last_settings = NULL; /* local (230) */
        opened[slot].tf_active = 0;
        opened[slot].tf_af = 0; /* local (231) */
    }
    if (orig && --open_count == 0) torch_status(TORCH_MODE_STATUS_AVAILABLE_OFF);
    pthread_mutex_unlock(&lock);
    return ret;
}

static int device_open(const hw_module_t* module, const char* name, hw_device_t** device) {
    (void)module;
    if (load_vendor()) return -EINVAL;
    pthread_mutex_lock(&lock);
    if (torch_on) {
        write_torch(0);
        torch_on = 0;
    }
    if (open_count++ == 0) torch_status(TORCH_MODE_STATUS_NOT_AVAILABLE);
    pthread_mutex_unlock(&lock);

    int ret = vendor->common.methods->open(&vendor->common, name, device);
    pthread_mutex_lock(&lock);
    int slot = -1;
    for (int i = 0; ret == 0 && i < MAX_OPEN; i++) {
        if (!opened[i].dev) {
            slot = i;
            break;
        }
    }
    if (ret == 0 && slot >= 0) {
        opened[slot].dev = *device;
        opened[slot].close = (*device)->close;
        opened[slot].closing = 0;
        opened[slot].flushing = 0;
        opened[slot].npend = 0;
        opened[slot].vops = NULL;
        opened[slot].has_flash = name && atoi(name) == TORCH_CAMERA; /* local (230) */
        opened[slot].last_settings = NULL;
        opened[slot].hal_has_ours = 0;
        opened[slot].last_ae_state = ANDROID_CONTROL_AE_STATE_INACTIVE;
        opened[slot].tf_active = 0;
        opened[slot].tf_af = 0; /* local (231) */
        (*device)->close = device_close;
        camera3_device_t* d3 = (camera3_device_t*)*device;
        if ((*device)->version >= CAMERA_DEVICE_API_VERSION_3_0 && d3->ops && d3->ops->flush) {
            opened[slot].vops = d3->ops;
            opened[slot].ops = *d3->ops;
            opened[slot].ops.initialize = dev_initialize;
            opened[slot].ops.configure_streams = dev_configure_streams;
            opened[slot].ops.process_capture_request = dev_process_capture_request;
            d3->ops = &opened[slot].ops;
            if (!watchdog_started && !pthread_create(&watchdog, NULL, watchdog_loop, NULL)) {
                pthread_detach(watchdog);
                watchdog_started = 1;
            }
        }
    } else {
        if (ret == 0) ALOGE("too many open cameras, torch state may be wrong");
        if (--open_count == 0) torch_status(TORCH_MODE_STATUS_AVAILABLE_OFF);
    }
    pthread_mutex_unlock(&lock);
    return ret;
}

static struct hw_module_methods_t methods = {
    .open = device_open,
};

__attribute__((visibility("default"))) camera_module_t HAL_MODULE_INFO_SYM = {
    .common =
        {
            .tag = HARDWARE_MODULE_TAG,
            .module_api_version = CAMERA_MODULE_API_VERSION_2_4,
            .hal_api_version = HARDWARE_HAL_API_VERSION,
            .id = CAMERA_HARDWARE_MODULE_ID,
            .name = "athene camera wrapper",
            .author = "athene port kit",
            .methods = &methods,
        },
    .get_number_of_cameras = get_number_of_cameras,
    .get_camera_info = get_camera_info,
    .set_callbacks = set_callbacks,
    .get_vendor_tag_ops = get_vendor_tag_ops,
    .open_legacy = NULL,
    .set_torch_mode = set_torch_mode,
    .init = NULL,
};
