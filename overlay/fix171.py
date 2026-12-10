# local (171): torch strength slider in the quick settings flashlight tile.
# Android 17 SystemUI shows a strength slider for the flashlight (aconfig flag
# com.android.systemui.flashlight_strength, ENABLED in this release config) when the camera
# reports FLASH_INFO_STRENGTH_MAXIMUM_LEVEL > 1. athene's camera runs through the HIDL legacy
# camera provider, and the camera service refuses torch strength on HIDL:
#   HidlDeviceInfo3::turnOnTorchWithStrengthLevel: HIDL does not support turning on torch with
#   variable strength
# HIDL ICameraDevice has only setTorchMode(TorchMode), so the level travels in the TorchMode
# value (0x100 + level; HIDL passes enums as plain uint32_t):
#   1. frameworks/av: turnOnTorchWithStrengthLevel sends setTorchMode(0x100 + level) and keeps
#      the level; getTorchStrengthLevel returns it; plain torch on = the default level.
#   2. hardware/interfaces camera device 3.2 (the legacy provider, built from source): a mode
#      >= 0x100 calls camera_set_torch_strength(id, level) from the camera module's library.
#   3. camera.athene (fix 168 wrapper) exports camera_set_torch_strength, reports levels 1..10
#      (20..200 mA on led:torch_0, default 5 = the old 100 mA) and drives the LED.
# Run from /src. Idempotent.
TAG = "171"
fails = []

def patch(p, old, new, marker):
    s = open(p).read()
    if marker in s:
        return
    if s.count(old) != 1:
        fails.append(p)
        return
    open(p, "w").write(s.replace(old, new))

# 1. camera service, HIDL provider info
p = "frameworks/av/services/camera/libcameraservice/common/hidl/HidlProviderInfo.cpp"
patch(p, """    Status s = interface->setTorchMode(enabled ? TorchMode::ON : TorchMode::OFF);
    return mapToStatusT(s);
}

status_t HidlProviderInfo::HidlDeviceInfo3::turnOnTorchWithStrengthLevel(
        int32_t /*torchStrengthLevel*/) {
    ALOGE("%s HIDL does not support turning on torch with variable strength", __FUNCTION__);
    return INVALID_OPERATION;
}

status_t HidlProviderInfo::HidlDeviceInfo3::getTorchStrengthLevel(int32_t * /*torchStrength*/) {
    ALOGE("%s HIDL does not support variable torch strength level", __FUNCTION__);
    return INVALID_OPERATION;
}
""", """    Status s = interface->setTorchMode(enabled ? TorchMode::ON : TorchMode::OFF);
    status_t res = mapToStatusT(s);
    // local (171): a plain "on" uses the HAL's default strength level
    if (res == OK && enabled) mTorchStrengthLevel = mTorchDefaultStrengthLevel;
    return res;
}

// local (171): torch strength over HIDL. ICameraDevice@3.2 only has setTorchMode(TorchMode),
// so the level is sent as TorchMode(0x100 + level); the legacy provider passes it to the camera
// module's camera_set_torch_strength() (athene: camera.athene).
status_t HidlProviderInfo::HidlDeviceInfo3::turnOnTorchWithStrengthLevel(
        int32_t torchStrengthLevel) {
    using hardware::camera::common::V1_0::TorchMode;
    if (mTorchMaximumStrengthLevel <= 1 || torchStrengthLevel < 1 ||
            torchStrengthLevel > mTorchMaximumStrengthLevel) {
        return BAD_VALUE;
    }
    const sp<hardware::camera::device::V3_2::ICameraDevice> interface = startDeviceInterface();
    if (interface == nullptr) {
        return DEAD_OBJECT;
    }
    Status s = interface->setTorchMode(static_cast<TorchMode>(0x100 + torchStrengthLevel));
    status_t res = mapToStatusT(s);
    if (res != OK) {
        ALOGE("%s: torch strength %d failed: %d", __FUNCTION__, torchStrengthLevel, res);
        return res;
    }
    mTorchStrengthLevel = torchStrengthLevel;
    return OK;
}

status_t HidlProviderInfo::HidlDeviceInfo3::getTorchStrengthLevel(int32_t *torchStrength) {
    if (torchStrength == nullptr) {
        return BAD_VALUE;
    }
    if (mTorchMaximumStrengthLevel <= 1) {
        return INVALID_OPERATION;
    }
    *torchStrength = mTorchStrengthLevel > 0 ? mTorchStrengthLevel : mTorchDefaultStrengthLevel;
    return OK;
}
""", "local (171)")

# 2. legacy camera provider: device 3.2 setTorchMode
p = "hardware/interfaces/camera/device/3.2/default/CameraDevice.cpp"
patch(p, """#include <log/log.h>
""", """#include <log/log.h>
#include <dlfcn.h>
""", "#include <dlfcn.h>")
patch(p, """    Status status = initStatus();
    if (status == Status::OK) {
        bool enable = (mode == TorchMode::ON) ? true : false;
        status = getHidlStatus(mModule->setTorchMode(mCameraId.c_str(), enable));
    }
    return status;
}
""", """    Status status = initStatus();
    // local (171): TorchMode(0x100 + level) from the camera service = torch strength level;
    // the camera module may export camera_set_torch_strength(const char* id, int level).
    uint32_t raw = static_cast<uint32_t>(mode);
    if (status == Status::OK && raw >= 0x100) {
        typedef int (*set_strength_t)(const char*, int);
        void* dso = mModule->getDso();
        set_strength_t fn = dso ? reinterpret_cast<set_strength_t>(
                dlsym(dso, "camera_set_torch_strength")) : nullptr;
        if (fn == nullptr) {
            return Status::METHOD_NOT_SUPPORTED;
        }
        return getHidlStatus(fn(mCameraId.c_str(), static_cast<int>(raw - 0x100)));
    }
    if (status == Status::OK) {
        bool enable = (mode == TorchMode::ON) ? true : false;
        status = getHidlStatus(mModule->setTorchMode(mCameraId.c_str(), enable));
    }
    return status;
}
""", "local (171): TorchMode")

if fails:
    print("!!! PATCH FAILED: (%s) %s" % (TAG, " ".join(fails)))
else:
    print("(%s): torch strength over HIDL (camera service + legacy provider)" % TAG)
