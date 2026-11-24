#!/usr/bin/env python3
# local (111): Android 17 (LOS 24) removed HIDL android.hardware.light@2.0 -> device light service cannot build.
# Use LineageOS' generic AIDL sysfs HAL (handles lcd-backlight + charging LED, same nodes as the device HAL).
# Idempotent. Run from /src.
import os, re, sys
NL = chr(10); BS = chr(92)
H = "device/motorola/athene/hidl.mk"
s = open(H).read()
if "android.hardware.light-service.lineage" in s:
    print("fix111: hidl.mk already")
else:
    s2 = re.sub(r"(?m)^[ \t]*android\.hardware\.light@2\.0-impl[ \t]*" + re.escape(BS) + r"\n", "", s)
    s2 = re.sub(r"(?m)^([ \t]*)android\.hardware\.light@2\.0-service\.athene", r"\1android.hardware.light-service.lineage", s2)
    if "android.hardware.light@2.0" in s2 or "light-service.lineage" not in s2:
        sys.exit("fix111: hidl.mk edit failed")
    open(H, "w").write(s2); print("fix111: hidl.mk patched")
M = "device/motorola/athene/configs/hidl/manifest.xml"
m = open(M).read()
blk = re.search(r"\n[ \t]*<hal format=\"hidl\">\s*<name>android\.hardware\.light</name>.*?</hal>", m, re.S)
if blk:
    open(M, "w").write(m.replace(blk.group(0), "")); print("fix111: manifest light@2.0 removed")
else:
    print("fix111: manifest already")
B = "device/motorola/athene/light/Android.bp"
if os.path.exists(B):
    os.remove(B); print("fix111: removed device light/Android.bp (HIDL service, unbuildable on A17)")
