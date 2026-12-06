# local (193): modem crash loop after boot, and GPS without its main config.
# 1. With fix 192 the modem boots, then crashes ~200 ms later ("fs_device_efs_rmts.c: Invalid
#    shared ram address from Apps") and restarts forever: rmt_storage could not read the carrier
#    EFS images on /vendor/fsg (ext4 without SELinux labels -> "unlabeled", denied). Mount fsg with
#    context=u:object_r:fsg_file:s0 (like the modem partition, firmware_file) and let rmt_storage
#    read it. In permissive mode the modem came up once and stayed up.
# 2. GPS: libgps.utils reads /vendor/etc/gps.conf, flp.conf and sap.conf; the device tree has them
#    in gps/etc but device.mk only installed izat.conf, lowi.conf and xtwifi.conf.
# Run from /src, after fix184.py. Idempotent.
import shutil

TAG = "193"
D = "device/motorola/athene/"

def fail(msg):
    raise SystemExit("!!! PATCH FAILED: (%s) %s" % (TAG, msg))

# 1a. fstab
p = D + "rootdir/etc/fstab.qcom"
lines = open(p).read().split("\n")
hit = False
for i, l in enumerate(lines):
    if "by-name/fsg" in l and "/vendor/fsg" in l:
        hit = True
        if "context=" not in l:
            if "barrier=0" not in l:
                fail("fsg line changed: %r" % l)
            lines[i] = l.replace("barrier=0", "barrier=0,context=u:object_r:fsg_file:s0", 1)
if not hit:
    fail("no fsg line in fstab.qcom")
open(p, "w").write("\n".join(lines))

# 1b. policy
shutil.copy("/jobs/overlay/fix193/athene_rmt.te", D + "sepolicy/athene-local4/athene_rmt.te")

# 2. GPS configs
BS = chr(92)
p = D + "device.mk"
s = open(p).read()
old = "    $(LOCAL_PATH)/gps/etc/xtwifi.conf:$(TARGET_COPY_OUT_VENDOR)/etc/xtwifi.conf\n"
if "gps/etc/gps.conf" not in s:
    if old not in s:
        fail("device.mk GPS copy block changed")
    new = ("    $(LOCAL_PATH)/gps/etc/xtwifi.conf:$(TARGET_COPY_OUT_VENDOR)/etc/xtwifi.conf " + BS + "\n"
           "    $(LOCAL_PATH)/gps/etc/gps.conf:$(TARGET_COPY_OUT_VENDOR)/etc/gps.conf " + BS + "\n"
           "    $(LOCAL_PATH)/gps/etc/flp.conf:$(TARGET_COPY_OUT_VENDOR)/etc/flp.conf " + BS + "\n"
           "    $(LOCAL_PATH)/gps/etc/sap.conf:$(TARGET_COPY_OUT_VENDOR)/etc/sap.conf\n")
    s = s.replace(old, new, 1)
    open(p, "w").write(s)

print("(%s): fsg labeled for rmt_storage, gps/flp/sap.conf installed" % TAG)
