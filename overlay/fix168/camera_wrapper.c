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

static int get_camera_info(int id, struct camera_info* info) {
    return load_vendor() ? -EINVAL : vendor->get_camera_info(id, info);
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
