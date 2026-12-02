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
#include <stdlib.h>
#include <string.h>
#include <unistd.h>

#include <hardware/camera_common.h>
#include <hardware/hardware.h>
#include <log/log.h>
#include <system/camera_metadata.h>

#undef LOG_TAG
#define LOG_TAG "CameraWrapper"

#define VENDOR_MODULE "camera.msm8952.so"
#define TORCH_PATH "/sys/class/leds/led:torch_0/brightness"
#define SWITCH_PATH "/sys/class/leds/led:switch/brightness"
#define TORCH_ON "100"
#define TORCH_CAMERA 0
#define MAX_OPEN 4

static camera_module_t* vendor;
static const camera_module_callbacks_t* callbacks;
static pthread_mutex_t lock = PTHREAD_MUTEX_INITIALIZER;
static int torch_on;
static int open_count;

static struct {
    hw_device_t* dev;
    int (*close)(hw_device_t*);
} opened[MAX_OPEN];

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

static int write_torch(int on) {
    if (on) {
        int err = write_node(TORCH_PATH, TORCH_ON);
        return err ? err : write_node(SWITCH_PATH, "1");
    }
    int err = write_node(SWITCH_PATH, "0");
    int err2 = write_node(TORCH_PATH, "0");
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
 */
#define NO_RAW_CAMERA 1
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

static int get_camera_info(int id, struct camera_info* info) {
    if (load_vendor()) return -EINVAL;
    int ret = vendor->get_camera_info(id, info);
    if (ret || id != NO_RAW_CAMERA || id >= MAX_CAMERAS || !info->static_camera_characteristics)
        return ret;
    pthread_mutex_lock(&lock);
    if (!fixed_info[id]) {
        fixed_info[id] = without_raw(info->static_camera_characteristics);
        ALOGI("camera %d: RAW %s", id, fixed_info[id] ? "removed" : "kept (clone failed)");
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

static int device_close(hw_device_t* dev) {
    int (*orig)(hw_device_t*) = NULL;
    pthread_mutex_lock(&lock);
    for (int i = 0; i < MAX_OPEN; i++) {
        if (opened[i].dev == dev) {
            orig = opened[i].close;
            opened[i].dev = NULL;
            break;
        }
    }
    pthread_mutex_unlock(&lock);
    int ret = orig ? orig(dev) : -EINVAL;
    pthread_mutex_lock(&lock);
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
        (*device)->close = device_close;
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
