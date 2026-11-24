#!/usr/bin/env python3
# (39) Android 14 removed BOARD_BUILD_SYSTEM_ROOT_IMAGE: athene must boot through a first-stage
# ramdisk (2SI): boot.img ramdisk /init = init_first_stage, reads /fstab.qcom, mounts /system
# (first_stage_mount) and switch_roots into it. Idempotent; run from the source root.
import re, sys

D = "device/motorola/athene"

def rw(path, fn):
    s = open(path).read()
    n = fn(s)
    if n != s:
        open(path, "w").write(n)
        print("no-sar: edited", path)

def board(s):
    s = re.sub(r"^BOARD_BUILD_SYSTEM_ROOT_IMAGE := true\n", "", s, flags=re.M)
    s = re.sub(r"^BOARD_KERNEL_CMDLINE \+= skip_initramfs rootwait ro init=/init root=/dev/dm-0 dm=.*\n",
               "# local (39): first-stage ramdisk instead of system-as-root\n"
               "BOARD_KERNEL_CMDLINE += androidboot.boot_devices=soc.0/7824900.sdhci\n", s, flags=re.M)
    return s

SYS = ("/dev/block/by-name/system                    /system              ext4    ro,barrier=1"
       "                                                       wait,first_stage_mount\n")

def fstab(s):
    if "first_stage_mount" in s:
        return s
    lines = s.splitlines(True)
    # insert before the first non-comment line
    for i, l in enumerate(lines):
        if l.strip() and not l.lstrip().startswith("#"):
            lines.insert(i, SYS)
            break
    return "".join(lines)

DEV_ADD = ("\n# local (39): first-stage ramdisk\n"
           "PRODUCT_PACKAGES += init_first_stage\n"
           "PRODUCT_COPY_FILES += device/motorola/athene/rootdir/etc/fstab.qcom:$(TARGET_COPY_OUT_RAMDISK)/fstab.qcom\n")

def devmk(s):
    return s if "local (39)" in s else s + DEV_ADD

rw(f"{D}/BoardConfig.mk", board)
rw(f"{D}/rootdir/etc/fstab.qcom", fstab)
rw(f"{D}/device.mk", devmk)

b = open(f"{D}/BoardConfig.mk").read()
ok = ("BOARD_BUILD_SYSTEM_ROOT_IMAGE" not in b and "skip_initramfs" not in b
      and "first_stage_mount" in open(f"{D}/rootdir/etc/fstab.qcom").read())
if not ok:
    print("!!! PATCH FAILED: no-sar (39)")
