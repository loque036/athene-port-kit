# local (167): video recording. Two causes, both found by recording on the phone:
# 1. The camera provider crashed (SIGSEGV in pthread_key_clean_all) when a capture session
#    closed: libfastcvopt dlopens libfastcvadsp_stub, which loads libadsprpc; libadsprpc
#    registers a pthread key destructor and is unloaded again when the JPEG session ends, so
#    the exiting cam_data_proc thread called into unmapped code. libadsprpc becomes NEEDED by
#    the camera HAL, so it stays loaded.
# 2. Writing the video file to /sdcard failed with EFAULT ("Bad address"): the app writes
#    codec output straight from an ion mapping, which the kernel's FUSE direct I/O could not
#    pin. Kernel fix, local-patches/0013 (in the prebuilt kernel).
# Run from /src after fix166.py.
import os, subprocess, sys

TAG = "167"
PE = "prebuilts/extract-tools/linux-x86/bin/patchelf-0_18"
LIB = "vendor/motorola/athene/proprietary/vendor/lib/hw/camera.msm8952.so"

have = subprocess.run([PE, "--print-needed", LIB], capture_output=True, text=True,
                      check=True).stdout.split()
if "libshims_camera.so" not in have:
    print("!!! PATCH FAILED: (%s) run fix166.py first" % TAG)
    sys.exit(1)
if "libadsprpc.so" in have:
    print("(%s): camera.msm8952.so already" % TAG)
else:
    subprocess.run([PE, "--add-needed", "libadsprpc.so", LIB], check=True)
    print("(%s): camera.msm8952.so NEEDED libadsprpc.so" % TAG)
