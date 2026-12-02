# local (172): mm-qcamera-daemon crashed when an app switched camera modes (front photo ->
# front video -> back video -> back photo in Aperture): SIGSEGV in af_port_handle_set_parm_event
# (libmmcamera2_stats_modules) while the new stream started, reading an address that had
# belonged to a tuning library. Each mode loads its chromatix tuning libraries
# (libchromatix_<sensor>_<mode>.so) and unloads the previous ones, but autofocus keeps a
# pointer into the old library. All 63 chromatix libraries (3.3 MB, data only) become NEEDED by
# the daemon, so they stay loaded and old pointers stay valid. Same pattern as 167/170.
# Tested with a bind-mounted patched daemon: repeated photo/video and front/back switches in
# Aperture, then the whole ROM test app camera section, no daemon crash in that path.
import glob, os, subprocess, sys

TAG = "172"
PE = "prebuilts/extract-tools/linux-x86/bin/patchelf-0_18"
P = "vendor/motorola/athene/proprietary/vendor"
BIN = P + "/bin/mm-qcamera-daemon"

libs = sorted(os.path.basename(f) for f in glob.glob(P + "/lib/libchromatix_*.so"))
if not libs:
    print("!!! PATCH FAILED: (%s) no libchromatix_*.so in %s/lib" % (TAG, P))
    sys.exit(1)
have = set(subprocess.run([PE, "--print-needed", BIN], capture_output=True, text=True,
                          check=True).stdout.split())
add = [l for l in libs if l not in have]
for l in add:
    subprocess.run([PE, "--add-needed", l, BIN], check=True)
print("(%s): mm-qcamera-daemon NEEDED +%d chromatix libs (%d total)" % (TAG, len(add), len(libs)))
