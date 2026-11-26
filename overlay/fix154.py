# local (154): the XT1622 has no magnetometer, but AOSP's handheld_core_hardware.xml declares
# android.hardware.sensor.compass, so apps (maps, compass apps) think there is one
# (device test: "compass: declared=true present=false"). Mark it unavailable in a separate
# vendor permissions file instead of forking the AOSP file. SystemConfig applies
# <unavailable-feature> after all files are read, whatever the file order.
# Run from /src.
import os

d = "device/motorola/athene/configs/permissions"
x = d + "/athene_unavailable_features.xml"
os.makedirs(d, exist_ok=True)
body = ('<?xml version="1.0" encoding="utf-8"?>\n'
        '<!-- local (154): Moto G4 (XT1622) has no magnetometer -->\n'
        '<permissions>\n'
        '    <unavailable-feature name="android.hardware.sensor.compass" />\n'
        '</permissions>\n')
if not os.path.exists(x) or open(x).read() != body:
    open(x, "w").write(body)

p = "device/motorola/athene/device.mk"
s = open(p).read()
if "local (154)" in s:
    print("(154): already")
else:
    open(p, "w").write(s + "\n# local (154): no compass on athene\n"
                       "PRODUCT_COPY_FILES += \\\n"
                       "    device/motorola/athene/configs/permissions/athene_unavailable_features.xml:"
                       "$(TARGET_COPY_OUT_VENDOR)/etc/permissions/athene_unavailable_features.xml\n")
    print("(154): ok")
