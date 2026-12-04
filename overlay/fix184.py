# local (184): SELinux enforcing by default. Removes androidboot.selinux=permissive from the
# kernel command line (in place since 17.1) and adds the last rules from a runtime enforcing
# test of run 26 (overlay/fix184/, BOARD_SEPOLICY_DIRS entry sepolicy/athene-local4).
# Fallback: tools/pc/boot-permissive.sh writes a copy of boot.img with the permissive flag back in
# the command line, to fastboot flash (or fastboot boot) if a build does not boot enforcing.
# On a running userdebug build `adb shell setenforce 0` switches to permissive until reboot.
# Run from /src.
import os
import shutil

TAG = "184"
D = "device/motorola/athene/"
if os.path.isdir(D + "sepolicy/athene-local4"):
    shutil.rmtree(D + "sepolicy/athene-local4")
shutil.copytree("/jobs/overlay/fix184", D + "sepolicy/athene-local4")
print("(%s): policy copied" % TAG)

B = D + "BoardConfig.mk"
s = open(B).read()
changed = False
if "sepolicy/athene-local4" not in s:
    anchor = "BOARD_SEPOLICY_DIRS += $(DEVICE_PATH)/sepolicy/athene-local3\n"
    if anchor not in s:
        raise SystemExit("!!! PATCH FAILED: (%s) no athene-local3 line (183) in BoardConfig.mk" % TAG)
    s = s.replace(anchor, anchor + "# local (184)\nBOARD_SEPOLICY_DIRS += $(DEVICE_PATH)/sepolicy/athene-local4\n")
    changed = True
if " androidboot.selinux=permissive" in s:
    s = s.replace(" androidboot.selinux=permissive", "")
    changed = True
if "androidboot.selinux=" in s:
    raise SystemExit("!!! PATCH FAILED: (%s) selinux mode still set in BoardConfig.mk" % TAG)
if changed:
    open(B, "w").write(s)
    print("(%s): BoardConfig.mk ok (enforcing)" % TAG)
