# local (140): camera HAL: drop a dead dependency that needs system-only JNI libs.
# After fix 139 the provider gets further and then fails:
#   Could not load /vendor/lib/hw/camera.msm8952.so from default namespace: dlopen failed:
#   library "libandroidfw.so" not found: needed by /system/vendor/lib/libcamerabgproc-jni.so
# The vendor copy of libcamerabgproc-jni.so is a JNI library (JNI_OnLoad,
# register_com_motorola_camerabgproc_CameraBgProc) linked against libandroidfw, libmedia,
# libandroid_runtime and libnativehelper, which the isolated vendor namespace cannot see.
# camera.msm8952.so lists it as NEEDED but imports none of its symbols (checked with llvm-nm on
# every blob that needs it: 0 symbols used), so removing the NEEDED entry is safe.
# Run from /src.
import os, subprocess

PE = "prebuilts/extract-tools/linux-x86/bin/patchelf-0_18"
lib = "vendor/motorola/athene/proprietary/vendor/lib/hw/camera.msm8952.so"
dead = "libcamerabgproc-jni.so"
needed = subprocess.run([PE, "--print-needed", lib], capture_output=True, text=True,
                        check=True).stdout.split()
if dead not in needed:
    print("(140): already")
else:
    if not os.path.exists(lib + ".orig"):
        subprocess.run(["cp", "-p", lib, lib + ".orig"], check=True)
    subprocess.run([PE, "--remove-needed", dead, lib], check=True)
    print("(140): ok")
