# local (139): system variant of libhidltransport for Motorola camera blobs.
# libmot_sensorlistener.so and libcamerabgprocservice.so sit in /system/lib (fix 108) and are loaded
# in the system namespace, but only the vendor variant of libhidltransport was installed:
#   CANNOT LINK EXECUTABLE "/vendor/bin/mm-qcamera-daemon": library "libhidltransport.so" not found:
#   needed by /system/lib/libmot_sensorlistener.so in namespace system
# and camera.msm8952.so failed to dlopen for the same reason. libhidltransport is an empty
# compat lib (merged into libhidlbase in R), so installing the system variant is harmless.
# First step for the camera; the next blocker shows up only after this one.
# Run from /src.
p = "device/motorola/athene/device.mk"
s = open(p).read()
add = ("\n# local (139): system libhidltransport for /system/lib Motorola camera libs\n"
       "PRODUCT_PACKAGES += libhidltransport\n")
if "local (139)" in s:
    print("(139): already")
else:
    open(p, "w").write(s + add)
    print("(139): ok")
