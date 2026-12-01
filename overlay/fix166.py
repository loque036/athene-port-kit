# local (166): the cameras work. After 153 the camera provider still restarted every 5 s:
#   dlopen failed: cannot locate symbol "_ZN7android5FenceD1Ev" referenced by camera.msm8952.so
# Five things, all found by testing on the phone with bind mounts:
# 1. libshims_camera was built but never loaded: TARGET_LD_SHIM_LIBS needs a bionic linker
#    feature that is gone, and the library went to /system/lib, which the vendor camera HAL
#    cannot see. Its ~Fence stub was empty, and the blob's Fence code uses the Android 7 layout
#    (no vtable), so Android 17's Fence(int)/wait() would not work either. New vendor
#    libshims_camera (overlay/fix166/camera_vendor.c) with the old layout; the blob's three Fence
#    imports are renamed in place (same length) to its functions and it becomes NEEDED.
#    patchelf --rename-dynamic-symbols cannot be used: it reorders .dynsym and these blobs use
#    Android packed relocations (SHT_ANDROID_REL), which patchelf does not update; the HAL then
#    called the wrong function from its module struct (SIGBUS in CameraModule::init).
# 2. libjustshoot.so (/system/lib, fix 149) needs sensorservice V1_0 toString(Result), gone from
#    Android 17: new system libshims_justshoot, NEEDED by libjustshoot. A separate name, because
#    the linker matches loaded libraries by soname across the linked namespaces.
# 3. The camera daemon aborted when a session stopped: libmmcamera2_isp_modules destroys a mutex
#    twice. Its pthread_mutex_destroy import is renamed to athene_mutex_destroy_ (libshims_camera).
# 4. VINTF declared android.hardware.camera.provider@2.4 as passthrough; the service registers
#    over hwbinder and was refused ("must be in VINTF manifest").
# 5. The old libshims/camera (Android.mk, camera.cpp) is replaced by overlay/fix166.
# Run from /src.
import os, shutil, subprocess, sys
sys.path.insert(0, "/jobs/overlay")
from fixlib24 import edit

TAG = "166"
PE = "prebuilts/extract-tools/linux-x86/bin/patchelf-0_18"
PROP = "vendor/motorola/athene/proprietary/"

# 5. shim sources
dst = "device/motorola/athene/libshims/camera"
for old in ("Android.mk", "camera.cpp"):
    p = os.path.join(dst, old)
    if os.path.exists(p):
        os.remove(p)
        print("(%s): removed %s" % (TAG, p))
src = "/jobs/overlay/fix166"
for f in sorted(os.listdir(src)):
    a, b = os.path.join(src, f), os.path.join(dst, f)
    if not os.path.exists(b) or open(a, "rb").read() != open(b, "rb").read():
        shutil.copyfile(a, b)
        print("(%s): copied %s" % (TAG, f))

edit(TAG, "device/motorola/athene/device.mk",
     "PRODUCT_PACKAGES += \\\n    libshims_camera\n",
     "PRODUCT_PACKAGES += \\\n    libshims_camera \\\n    libshims_justshoot\n")


def rename_in_place(lib, pairs):
    """Rename imported dynamic symbols without touching .dynsym order or relocations."""
    d = bytearray(open(lib, "rb").read())
    changed = False
    for old, new in pairs:
        assert len(old) == len(new), (old, new)
        if d.find(new) >= 0 and d.find(b"\0" + old + b"\0") < 0:
            continue  # already renamed
        hits = []
        i = d.find(old)
        while i >= 0:
            hits.append(i)
            i = d.find(old, i + 1)
        if not hits:
            print("!!! PATCH FAILED: (%s) %s has no %s" % (TAG, lib, old.decode()))
            sys.exit(1)
        for h in hits:
            if d[h - 1] != 0 or d[h + len(old)] != 0:
                print("!!! PATCH FAILED: (%s) %s: %s is part of a longer string"
                      % (TAG, lib, old.decode()))
                sys.exit(1)
            d[h:h + len(old)] = new
        changed = True
    if changed:
        open(lib, "wb").write(d)
    return changed


def add_needed(lib, needed):
    have = subprocess.run([PE, "--print-needed", lib], capture_output=True, text=True,
                          check=True).stdout.split()
    if needed in have:
        return False
    subprocess.run([PE, "--add-needed", needed, lib], check=True)
    return True


def patch(lib, pairs, needed):
    if not os.path.exists(lib + ".orig"):
        subprocess.run(["cp", "-p", lib, lib + ".orig"], check=True)
    a = rename_in_place(lib, pairs)
    b = add_needed(lib, needed)
    print("(%s): %s %s" % (TAG, os.path.basename(lib), "ok" if (a or b) else "already"))


# 1. camera HAL: old-ABI Fence
patch(PROP + "vendor/lib/hw/camera.msm8952.so", [
    (b"_ZN7android5FenceC1Ei", b"athene_OldFence_ctor_"),
    (b"_ZN7android5FenceD1Ev", b"athene_OldFence_dtor_"),
    (b"_ZN7android5Fence4waitEi", b"athene_OldFence_wait____"),
], "libshims_camera.so")
# 3. ISP modules: tolerant mutex destroy
patch(PROP + "vendor/lib/libmmcamera2_isp_modules.so", [
    (b"pthread_mutex_destroy", b"athene_mutex_destroy_"),
], "libshims_camera.so")
# 2. JustShoot: sensorservice toString
patch(PROP + "lib/libjustshoot.so", [], "libshims_justshoot.so")

# 4. VINTF transport
edit(TAG, "device/motorola/athene/configs/hidl/manifest.xml",
     "<name>android.hardware.camera.provider</name>\n"
     "        <transport arch=\"32+64\">passthrough</transport>",
     "<name>android.hardware.camera.provider</name>\n"
     "        <transport>hwbinder</transport>")
