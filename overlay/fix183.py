# local (183): SELinux step 3 (still permissive by default): rules and labels from the run 25
# denials, on top of 182. overlay/fix183/vendor/ becomes another BOARD_SEPOLICY_DIRS entry
# (device/motorola/athene/sepolicy/athene-local3), overlay/fix183/private/ a
# SYSTEM_EXT_PRIVATE_SEPOLICY_DIRS entry (sepolicy/athene-local-private) for system-side
# domains: perfservice (QTI perf blob in /system/bin, ran in init's domain), qtelephony,
# dataservice_app. Both copied fresh on every run.
# Also relabels /data/vendor/mediadrm on post-fs-data (files created under the old label).
# Run from /src.
import os
import shutil

TAG = "183"
D = "device/motorola/athene/"
for src, dst in (("vendor", "sepolicy/athene-local3"), ("private", "sepolicy/athene-local-private")):
    if os.path.isdir(D + dst):
        shutil.rmtree(D + dst)
    shutil.copytree("/jobs/overlay/fix183/" + src, D + dst)
print("(%s): policy copied" % TAG)

B = D + "BoardConfig.mk"
s = open(B).read()
add = ("# local (183)\n"
       "BOARD_SEPOLICY_DIRS += $(DEVICE_PATH)/sepolicy/athene-local3\n"
       "SYSTEM_EXT_PRIVATE_SEPOLICY_DIRS += $(DEVICE_PATH)/sepolicy/athene-local-private\n")
if "sepolicy/athene-local3" not in s:
    anchor = "BOARD_SEPOLICY_DIRS += $(DEVICE_PATH)/sepolicy/athene-local\n"
    if anchor not in s:
        raise SystemExit("!!! PATCH FAILED: (%s) no athene-local line (182) in BoardConfig.mk" % TAG)
    s = s.replace(anchor, anchor + add)
    open(B, "w").write(s)
    print("(%s): BoardConfig.mk ok" % TAG)

R = D + "rootdir/etc/init.qcom.rc"
s = open(R).read()
mark = "    # local (183): Widevine files predate their label\n"
if mark not in s:
    anchor = "on post-fs-data\n"
    if anchor not in s:
        raise SystemExit("!!! PATCH FAILED: (%s) no post-fs-data in init.qcom.rc" % TAG)
    s = s.replace(anchor, anchor + mark + "    restorecon_recursive /data/vendor/mediadrm\n", 1)
    open(R, "w").write(s)
    print("(%s): init.qcom.rc ok" % TAG)
