# local (153): camera services stop crash looping.
#  1. Motorola camera provider (motcamera): its impl lib misses a symbol on A17
#     (V3_2 CameraDevice constructor), so the service exits every 5 s, and its rc has
#     "onrestart restart qcamerasvr / cameraserver": every exit SIGKILLed the camera daemon
#     mid sensor probe. On run 18 this stalled the GPU and froze SystemUI for seconds
#     (ANRs, 1-4 s frames). Do not install its init rc (the binary stays for later work).
#     Tested on the phone by moving the rc out of /vendor/etc/init: daemon PIDs stable, no ANR.
#     (Renaming it inside init/ is not enough: init parses every file in that directory.)
#  2. AOSP camera provider: camera.msm8952.so pulls /system/lib/motorola.hardware.camera.device@1.0.so,
#     which still lists libhwbinder.so (merged into libhidlbase since Android 10; it imports no
#     symbol libhidlbase does not export) and the 32-bit system variant of
#     android.hardware.camera.device@1.0, which was never installed:
#       dlopen failed: library "libhwbinder.so" not found: needed by
#       /system/lib/motorola.hardware.camera.device@1.0.so in namespace system
#     Drop the dead NEEDED entry and install the 32-bit system interface lib.
# Run from /src.
import os, subprocess

rc = ("    vendor/motorola/athene/proprietary/vendor/etc/init/"
      "motorola.hardware.camera.provider@2.4-service_delayed.rc:$(TARGET_COPY_OUT_VENDOR)/etc/init/"
      "motorola.hardware.camera.provider@2.4-service_delayed.rc \\\n")
p = "vendor/motorola/athene/athene-vendor.mk"
s = open(p).read()
if rc not in s:
    print("(153a): already")
else:
    open(p, "w").write(s.replace(rc, ""))
    print("(153a): ok")

PE = "prebuilts/extract-tools/linux-x86/bin/patchelf-0_18"
lib = "vendor/motorola/athene/proprietary/lib/motorola.hardware.camera.device@1.0.so"
needed = subprocess.run([PE, "--print-needed", lib], capture_output=True, text=True,
                        check=True).stdout.split()
if "libhwbinder.so" not in needed:
    print("(153b): already")
else:
    if not os.path.exists(lib + ".orig"):
        subprocess.run(["cp", "-p", lib, lib + ".orig"], check=True)
    subprocess.run([PE, "--remove-needed", "libhwbinder.so", lib], check=True)
    print("(153b): ok")

p = "device/motorola/athene/device.mk"
s = open(p).read()
if "local (153)" in s:
    print("(153c): already")
else:
    open(p, "w").write(s + "\n# local (153): 32-bit system camera.device@1.0 for /system/lib Motorola camera libs\n"
                       "PRODUCT_PACKAGES += android.hardware.camera.device@1.0:32\n")
    print("(153c): ok")
