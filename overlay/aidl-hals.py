#!/usr/bin/env python3
# (42) Android 14 removed several HIDL default HALs -> AIDL replacements. Idempotent; run from source root.
import re, subprocess

D = "device/motorola/athene"
subprocess.run(["python3", "/jobs/overlay/drop-packages.py", "/jobs/overlay/missing-21.txt",
                f"{D}/device.mk", f"{D}/hidl.mk"], check=True)

ADD = ("\n# local (42): A14 AIDL HALs replacing removed HIDL defaults\n"
       "PRODUCT_PACKAGES += \\\n"
       "    android.hardware.health-service.example \\\n"
       "    android.hardware.usb-service.example \\\n"
       "    android.hardware.wifi-service \\\n"
       "    android.hardware.drm-service.clearkey\n")
s = open(f"{D}/device.mk").read()
if "local (42)" not in s:
    open(f"{D}/device.mk", "w").write(s + ADD)
    print("aidl-hals: device.mk")

M = f"{D}/configs/hidl/manifest.xml"
s = open(M).read()
n = re.sub(r"[ \t]*<hal format=\"hidl\">\s*<name>android\.hardware\.health</name>.*?</hal>\n", "", s, flags=re.S)
if n != s:
    open(M, "w").write(n)
    print("aidl-hals: removed HIDL health from manifest")
if "android.hardware.health</name>" in open(M).read():
    print("!!! PATCH FAILED: aidl-hals manifest")
