# local (189): SELinux cleanup after the first enforcing builds (184-188).
#  - policy: overlay/fix189/athene_cleanup.te into the vendor policy dir from 184 (athene-local4);
#    qtelephony (system_ext domain) gets mlstrustedsubject in athene-local-private, like
#    poweroffalarm_app: both are uid-system Qualcomm apps that could not reach /data/user/0.
#  - ro.fs_mgr.f2fs_legacy (fix 64) moves from vendor to system properties: since enforcing,
#    init refuses it from /vendor/build.prop (vendor_init may not set default_prop), so fs_mgr
#    would format /data with f2fs features the 3.10 kernel cannot mount. System build.prop
#    properties are set by init itself.
#  - vendor_prop.mk: drop properties init refuses from vendor and that must not be set there:
#    the "Debug" block (ro.secure=0, ro.debuggable=1, ro.adb.secure=0, persist.sys.usb.config),
#    persist.sys.cnd.iwlan (persist.vendor.sys.cnd.iwlan is set and used) and the coresight
#    debug config. None of them took effect under enforcing; nothing changes on the phone.
#  - init.qcom.rc: drop "setprop (persist.)adb.nonblocking_ffs 0" (refused under enforcing;
#    USB/adb tested working without them since run 28).
# Run from /src, after fix184.py. Idempotent.
import os
import shutil

TAG = "189"
D = "device/motorola/athene/"
V4 = D + "sepolicy/athene-local4"
PRIV = D + "sepolicy/athene-local-private/athene_private.te"
if not os.path.isdir(V4) or not os.path.isfile(PRIV):
    raise SystemExit("!!! PATCH FAILED: (%s) policy dirs missing (184/183 not applied?)" % TAG)
shutil.copy("/jobs/overlay/fix189/athene_cleanup.te", V4 + "/athene_cleanup.te")

def edit(path, pairs):
    s = open(path).read()
    for old, new in pairs:
        if new and new in s and old not in s:
            continue
        if old not in s:
            if not new:
                continue  # already removed
            raise SystemExit("!!! PATCH FAILED: (%s) not found in %s: %r" % (TAG, path, old[:60]))
        s = s.replace(old, new, 1)
    open(path, "w").write(s)

line = "\n# local (189): uid-system Qualcomm telephony app reaches /data/user/0 (per-user categories)\ntypeattribute qtelephony mlstrustedsubject;\n"
s = open(PRIV).read()
if "typeattribute qtelephony mlstrustedsubject" not in s:
    open(PRIV, "a").write(line)

edit(D + "device.mk", [(
    "PRODUCT_VENDOR_PROPERTIES += ro.fs_mgr.f2fs_legacy=true",
    "# local (189): system property, init refuses it from vendor under enforcing\n"
    "PRODUCT_SYSTEM_PROPERTIES += ro.fs_mgr.f2fs_legacy=true")])

# vendor_prop.mk, line by line (exact stripped lines; each block checked before removal)
p = D + "vendor_prop.mk"
L = open(p).read().split("\n")
BS = chr(92)  # backslash
def find_block(lines, block):
    for i in range(len(lines) - len(block) + 1):
        if [x.strip() for x in lines[i:i + len(block)]] == block:
            return i
    return -1
for block in (
        ["# Debug", "PRODUCT_PROPERTY_OVERRIDES += " + BS, "persist.sys.usb.config=mtp,adb " + BS,
         "ro.adb.secure=0 " + BS, "ro.secure=0 " + BS, "ro.debuggable=1"],
        ["persist.sys.cnd.iwlan=1 " + BS],
        ["# Coresight", "PRODUCT_PROPERTY_OVERRIDES += " + BS, "persist.debug.coresight.config=stm-events"]):
    i = find_block(L, block)
    if i >= 0:
        del L[i:i + len(block)]
    elif block[-1].rstrip(BS).strip() in "\n".join(L):
        raise SystemExit("!!! PATCH FAILED: (%s) vendor_prop.mk block changed: %s" % (TAG, block[0]))
open(p, "w").write("\n".join(L))

p = D + "rootdir/etc/init.qcom.rc"
L = open(p).read().split("\n")
i = find_block(L, ["# Avoid USB crash", "setprop persist.adb.nonblocking_ffs 0", "setprop ro.adb.nonblocking_ffs 0"])
if i >= 0:
    del L[i:i + 3]
elif "nonblocking_ffs" in "\n".join(L):
    raise SystemExit("!!! PATCH FAILED: (%s) init.qcom.rc nonblocking_ffs block changed" % TAG)
open(p, "w").write("\n".join(L))

print("(%s): policy copied, properties cleaned" % TAG)
