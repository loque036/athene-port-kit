# local (182): SELinux step 2 (still permissive): labels and rules from the run 23/24 denials
# (audit kernel, 181). Policy files live in overlay/fix182/ and are installed as their own
# BOARD_SEPOLICY_DIRS entry, device/motorola/athene/sepolicy/athene-local (copied fresh on every
# run, so edits to the overlay always reach the tree):
#   file_contexts      /dev/ion, sensor hub nodes, gralloc0 libs as same_process_hal_file,
#                      /system/vendor/odm config files, domains for motosh, the panel HAL and
#                      the two vendor init scripts (qti_init_shell)
#   genfs_contexts     3.10 sysfs paths (/devices/soc.0/...) for leds, power_supply, devfreq,
#                      sensor and home button controls
#   property_contexts  vendor configuration properties that were default_prop -> vendor_athene_prop
#   hwservice_contexts IDisplayPanel, IPowerExt, INxpEse, data IFactory
#   athene_local.te    types, the two new domains, and the allow rules
# Also mounts the modem partition with context=firmware_file: its ext4 xattrs are stock labels
# this policy does not know, so ueventd and tee saw "unlabeled" firmware.
# Run from /src.
import os
import shutil

TAG = "182"
SRC = "/jobs/overlay/fix182"
DST = "device/motorola/athene/sepolicy/athene-local"
if os.path.isdir(DST):
    shutil.rmtree(DST)
shutil.copytree(SRC, DST)
print("(%s): policy copied to %s" % (TAG, DST))

B = "device/motorola/athene/BoardConfig.mk"
s = open(B).read()
line = "BOARD_SEPOLICY_DIRS += $(DEVICE_PATH)/sepolicy/athene-local"
if line not in s:
    anchor = "BOARD_SEPOLICY_DIRS += $(DEVICE_PATH)/sepolicy/legacy\n"
    if anchor not in s:
        raise SystemExit("!!! PATCH FAILED: (%s) no sepolicy anchor in BoardConfig.mk" % TAG)
    s = s.replace(anchor, anchor + "# local (182)\n" + line + "\n")
    open(B, "w").write(s)
    print("(%s): BoardConfig.mk ok" % TAG)

F = "device/motorola/athene/rootdir/etc/fstab.qcom"
s = open(F).read()
old = "/vendor/firmware_mnt ext4    ro,nosuid,nodev,barrier=0 "
new = "/vendor/firmware_mnt ext4    ro,nosuid,nodev,barrier=0,context=u:object_r:firmware_file:s0 "
if new not in s:
    if old not in s:
        raise SystemExit("!!! PATCH FAILED: (%s) modem line not found in fstab.qcom" % TAG)
    s = s.replace(old, new)
    open(F, "w").write(s)
    print("(%s): fstab ok" % TAG)
