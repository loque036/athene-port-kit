# local (200): with 196-199 rild loads the Qualcomm RIL and the IRadio 1.4 shim (195) registers
# 1.4 slot1/slot2 ("Radio HAL service ready"), but ~1 s later each rild forks a child (qcril) that
# registers IRadio 1.1 slotN again. hwservicemanager then drops the shim's 1.4 instance ("registering
# over instance of ... with base of android.hardware.radio@1.0::IRadio (pid: <shim>)"), so
# com.android.phone waits for radio@1.4::IRadio/slot1 forever and is killed as an ANR every ~10 s.
# The shim only reacts to rild dying (linkToDeath), not to it registering again.
# Fix: once the shim is registered it listens for IRadio registrations; when a remote (rild)
# instance registers a slot again it exits, init restarts it, and the new shim wraps the current
# rild instance and registers 1.4 over it. Telephony sees the shim die and reconnects.
# Patches hardware/lineage/interfaces/radio/1.4/legacy/service.cpp. Run from /src. Idempotent.

TAG = "200"
p = "hardware/lineage/interfaces/radio/1.4/legacy/service.cpp"
MARK = "local (200)"

def fail(msg):
    raise SystemExit("!!! PATCH FAILED: (%s) %s" % (TAG, msg))

s = open(p).read()
if MARK in s:
    print("(%s): already" % TAG)
    raise SystemExit(0)

inc_old = '#include <hidl/HidlTransportSupport.h>\n'
inc_new = (inc_old +
           '#include <android/hidl/manager/1.0/IServiceManager.h>\n'
           '#include <android/hidl/manager/1.0/IServiceNotification.h>\n'
           '#include <cstdlib>\n')

cls_old = '#define MAX_SLOT_ID 4\n'
cls_new = cls_old + '''
// local (200): rild's qcril child registers IRadio slotN again after the shim has registered, and
// hwservicemanager then drops the shim's 1.4 instance. Exit when that happens; init restarts the
// shim, which then wraps the current rild instance.
struct RildReregistration : public android::hidl::manager::V1_0::IServiceNotification {
    android::hardware::Return<void> onRegistration(const android::hardware::hidl_string& /* fqName */,
                                                   const android::hardware::hidl_string& name,
                                                   bool preexisting) override {
        if (preexisting) return android::hardware::Void();
        sp<V1_0::IRadio> radio = V1_0::IRadio::getService(name);
        if (radio != nullptr && radio->isRemote()) {
            LOG(WARNING) << "rild registered IRadio/" << std::string(name)
                         << " again over this shim, restarting to wrap it";
            std::exit(1);
        }
        return android::hardware::Void();
    }
};
'''

rdy_old = '    LOG(INFO) << "Radio HAL service ready.";\n'
rdy_new = rdy_old + '''
    // local (200): restart when rild registers a slot again (see RildReregistration)
    sp<RildReregistration> rereg = new RildReregistration();
    auto manager = android::hidl::manager::V1_0::IServiceManager::getService();
    if (manager == nullptr ||
        !manager->registerForNotifications(V1_0::IRadio::descriptor, "", rereg).withDefault(false)) {
        LOG(ERROR) << "Cannot watch IRadio registrations";
    }
'''

for old, new in ((inc_old, inc_new), (cls_old, cls_new), (rdy_old, rdy_new)):
    if s.count(old) != 1:
        fail("service.cpp changed: %r" % old[:40])
    s = s.replace(old, new, 1)
open(p, "w").write(s)
print("(%s): IRadio 1.4 shim restarts when rild registers again" % TAG)
