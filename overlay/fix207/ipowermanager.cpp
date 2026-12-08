// local (207): libmm-qdcm-diag.so (Qualcomm display calibration, loaded by mm-pp-daemon) links
// against android::IPowerManager::asInterface from the Android 8 libpowermanager. That class is
// gone (now AIDL android::os::IPowerManager) and libpowermanager is not available to vendor code.
// The library only uses it to hold a wake lock during a QDCM calibration session over diag (a
// factory PC tool), so "no power manager" is a safe answer.
#include <utils/RefBase.h>
#include <utils/StrongPointer.h>

namespace android {

class IBinder;

class IPowerManager : public virtual RefBase {
  public:
    static sp<IPowerManager> asInterface(const sp<IBinder>& binder);
};

sp<IPowerManager> IPowerManager::asInterface(const sp<IBinder>& /* binder */) {
    return nullptr;
}

}  // namespace android
