# local (192): modem never started (baseband empty, no GPS).
# The modem is booted when a client votes for it through Qualcomm's peripheral manager:
# pm-proxy votes at boot, rild (libril-qc-qmi-1) and GPS (liblbs_core) vote too. The stock
# client library (libperipheral_client) allocates android::Parcel objects on its stack at the
# 2016 size; Android 17's Parcel is larger, so the first call corrupts the stack and aborts
# ("stack corruption detected" in BpPeripheralManager::registar). Also, pm-proxy was only
# started by "on property:init.svc.per_mgr=running", but the service is vendor.per_mgr and
# init refuses that trigger in vendor files anyway, so pm-proxy never ran.
# Fix: an open-source libperipheral_client (same C API, no binder): a vote is an open fd on
# /dev/subsys_<peripheral>, which makes the kernel load the firmware and boot it. pm-service
# (the binder server, it links the stock library's C++ classes) is no longer installed;
# pm-proxy starts as a normal core service. GNSS domains may open the subsystem device.
# Run from /src, after fix184.py. Idempotent.
import os
import shutil

TAG = "192"
D = "device/motorola/athene/"
V = "vendor/motorola/athene/athene-vendor.mk"

def fail(msg):
    raise SystemExit("!!! PATCH FAILED: (%s) %s" % (TAG, msg))

# 1. library source
dst = D + "libperipheral_client"
if os.path.isdir(dst):
    shutil.rmtree(dst)
shutil.copytree("/jobs/overlay/fix192/libperipheral_client", dst)
p = D + "device.mk"
s = open(p).read()
if "PRODUCT_PACKAGES += libperipheral_client" not in s:
    open(p, "a").write("\n# local (192): open-source peripheral manager client (modem vote)\n"
                       "PRODUCT_PACKAGES += libperipheral_client\n")

# 2. stop copying the stock library and pm-service
s = open(V).read()
BS = chr(92)  # backslash (line continuation in the makefile)
old = ("    vendor/motorola/athene/proprietary/vendor/bin/pm-proxy:$(TARGET_COPY_OUT_VENDOR)/bin/pm-proxy " + BS + "\n"
       "    vendor/motorola/athene/proprietary/vendor/bin/pm-service:$(TARGET_COPY_OUT_VENDOR)/bin/pm-service " + BS + "\n"
       "    vendor/motorola/athene/proprietary/vendor/lib64/libperipheral_client.so:$(TARGET_COPY_OUT_VENDOR)/lib64/libperipheral_client.so\n")
new = "    vendor/motorola/athene/proprietary/vendor/bin/pm-proxy:$(TARGET_COPY_OUT_VENDOR)/bin/pm-proxy\n"
if old in s:
    open(V, "w").write(s.replace(old, new, 1))
elif "lib64/libperipheral_client.so" in s or "bin/pm-service" in s:
    fail("athene-vendor.mk pm lines changed")

# 3. init: no pm-service, pm-proxy as a normal core service
p = D + "rootdir/etc/init.qcom.rc"
s = open(p).read()
pairs = [
    ("service vendor.per_mgr /vendor/bin/pm-service\n    class core\n    user system\n"
     "    group system net_raw\n    writepid /dev/cpuset/system-background/tasks\n    ioprio rt 4\n\n", ""),
    ("service vendor.per_proxy /vendor/bin/pm-proxy\n    class core\n    user system\n    group system\n    disabled\n",
     "# local (192): votes for the modem at boot (libperipheral_client from fix 192, no pm-service)\n"
     "service vendor.per_proxy /vendor/bin/pm-proxy\n    class core\n    user system\n    group system\n"),
    ("on property:init.svc.per_mgr=running\n    start vendor.per_proxy\n\n", ""),
]
for old, new in pairs:
    if old in s:
        s = s.replace(old, new, 1)
    elif new and new in s:
        continue
    elif not new and old.split("\n")[0] not in s:
        continue
    else:
        fail("init.qcom.rc block changed: %r" % old[:50])
open(p, "w").write(s)

shutil.copy("/jobs/overlay/fix192/athene_modem.te", D + "sepolicy/athene-local4/athene_modem.te")
print("(%s): open libperipheral_client, pm-proxy started, pm-service dropped" % TAG)
