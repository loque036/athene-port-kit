# local (149): camera: make libfastcvopt and libmmcamera_imglib visible to the system camera libs.
# After 140 the camera HAL (vendor/lib/hw/camera.msm8952.so) stops at:
#   dlopen failed: library "libfastcvopt.so" not found: needed by /system/lib/libjustshoot.so
#   in namespace system
# The Motorola "JustShoot" engine (libjustshoot, libjscore, libadvalgcore, libmot-qc-fd-offline;
# 37 JsEngine/JsUtils symbols used by the HAL) lives in /system/lib because it needs system libs
# (libstagefright, libui, libgui). The A17 linker loads it in the system namespace, which cannot
# see /vendor/lib, and two of its dependencies are vendor blobs: libfastcvopt (Qualcomm FastCV,
# needs only liblog/libc++/libc/libm/libdl) and libmmcamera_imglib (needs libfastcvopt and system
# libs). Every other library in the chain is already in /system/lib (checked on the phone).
# Install a second copy of both in /system/lib (5.8 MB; /system had 13 MB free on run 17). The
# vendor copies stay for the vendor camera daemon.
# Run from /src.
import sys

p = "device/motorola/athene/device.mk"
s = open(p).read()
block = """
# local (149): JustShoot camera libs in /system/lib need these two vendor blobs in the system
# namespace too
PRODUCT_COPY_FILES += \\
    vendor/motorola/athene/proprietary/vendor/lib/libfastcvopt.so:$(TARGET_COPY_OUT_SYSTEM)/lib/libfastcvopt.so \\
    vendor/motorola/athene/proprietary/vendor/lib/libmmcamera_imglib.so:$(TARGET_COPY_OUT_SYSTEM)/lib/libmmcamera_imglib.so
"""
if "local (149)" in s:
    print("(149): already")
elif not s.endswith("\n"):
    print("!!! PATCH FAILED: (149) %s does not end with a newline" % p)
    sys.exit(1)
else:
    open(p, "w").write(s + block)
    print("(149): ok")
