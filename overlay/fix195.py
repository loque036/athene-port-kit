# local (195): mobile network: Android 17 refuses the radio HAL.
# rild is AOSP's open-source rild + libril, which implements only IRadio 1.1 on top of Qualcomm's
# legacy RIL (libril-qc-qmi-1, RIL C API). Android 17's telephony needs IRadio >= 1.4 (or AIDL):
# "IRadio <1.4 is no longer supported", "set mRadioProxy for slot1 as disabled", so no SIM, no
# baseband version, no IMEI. LineageOS ships a shim for this case:
# android.hardware.radio@1.4-service.legacy (hardware/lineage/interfaces/radio/1.4/legacy) gets
# IRadio/slotN from rild, wraps it and registers itself as IRadio 1.4 under the same names,
# converting the 1.0-1.2 responses and indications into the 1.4 ones.
# Install it, declare IRadio 1.4 in the device manifest (ISap stays 1.1), SELinux for the shim.
# Run from /src, after fix184.py. Idempotent.
import re
import shutil

TAG = "195"
D = "device/motorola/athene/"

def fail(msg):
    raise SystemExit("!!! PATCH FAILED: (%s) %s" % (TAG, msg))

# 1. package
p = D + "device.mk"
s = open(p).read()
if "android.hardware.radio@1.4-service.legacy" not in s:
    open(p, "a").write("\n# local (195): IRadio 1.4 shim over rild's IRadio 1.1 (Android 17 needs >= 1.4)\n"
                       "PRODUCT_PACKAGES += android.hardware.radio@1.4-service.legacy\n")

# 2. manifest
p = D + "configs/hidl/manifest.xml"
s = open(p).read()
old = ("        <name>android.hardware.radio</name>\n"
       "        <transport>hwbinder</transport>\n"
       "        <version>1.1</version>\n"
       "        <interface>\n"
       "            <name>IRadio</name>\n"
       "            <instance>slot1</instance>\n"
       "            <instance>slot2</instance>\n"
       "        </interface>\n"
       "        <interface>\n"
       "            <name>ISap</name>\n"
       "            <instance>slot1</instance>\n"
       "            <instance>slot2</instance>\n"
       "        </interface>\n"
       "    </hal>\n")
new = ("        <name>android.hardware.radio</name>\n"
       "        <transport>hwbinder</transport>\n"
       "        <version>1.4</version>\n"
       "        <interface>\n"
       "            <name>IRadio</name>\n"
       "            <instance>slot1</instance>\n"
       "            <instance>slot2</instance>\n"
       "        </interface>\n"
       "    </hal>\n"
       "    <!-- local (195): IRadio is 1.4 (shim over rild), ISap stays rild's 1.1 -->\n"
       "    <hal format=\"hidl\">\n"
       "        <name>android.hardware.radio</name>\n"
       "        <transport>hwbinder</transport>\n"
       "        <version>1.1</version>\n"
       "        <interface>\n"
       "            <name>ISap</name>\n"
       "            <instance>slot1</instance>\n"
       "            <instance>slot2</instance>\n"
       "        </interface>\n"
       "    </hal>\n")
if "local (195)" not in s:
    if old not in s:
        fail("manifest radio block changed")
    open(p, "w").write(s.replace(old, new, 1))

# 3. policy
shutil.copy("/jobs/overlay/fix195/athene_radio.te", D + "sepolicy/athene-local4/athene_radio.te")
print("(%s): IRadio 1.4 shim installed and declared" % TAG)
