# local (170): the camera provider crashed after every photo once the camera closed (SIGSEGV in
# pthread_key_clean_all in thread cam_data_proc, at an address inside the unloaded
# /vendor/lib/libcrypto.so). The JPEG encoder (libqomx_jpegenc -> libmmqjpeg_codec) pulls in
# libcrypto, which registers a pthread key destructor; the encoder is unloaded when the photo
# session ends, and the exiting thread then called into unmapped code. Same pattern as 167
# (libadsprpc). libcrypto becomes NEEDED by the camera HAL, so it stays loaded.
# Found with the ROM test app (camera section hung, "system isn't responding") and reproduced
# in Aperture: one photo, close the app, crash. Run from /src after fix167.py.
import subprocess, sys

TAG = "170"
PE = "prebuilts/extract-tools/linux-x86/bin/patchelf-0_18"
LIB = "vendor/motorola/athene/proprietary/vendor/lib/hw/camera.msm8952.so"

have = subprocess.run([PE, "--print-needed", LIB], capture_output=True, text=True,
                      check=True).stdout.split()
if "libadsprpc.so" not in have:
    print("!!! PATCH FAILED: (%s) run fix167.py first" % TAG)
    sys.exit(1)
if "libcrypto.so" in have:
    print("(%s): camera.msm8952.so already" % TAG)
else:
    subprocess.run([PE, "--add-needed", "libcrypto.so", LIB], check=True)
    print("(%s): camera.msm8952.so NEEDED libcrypto.so" % TAG)
