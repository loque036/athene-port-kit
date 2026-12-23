# local (213): Moto Camera (com.motorola.cameraone 6.2.21.3 from the stock Android 8.1 image) as a
# privileged system app.
# Input (not in this repo, proprietary): the stock MotCamera.apk with its classes.dex put back in
# (stock is odexed; the dex comes from MotCamera.vdex via vdexExtractor), at
#   /storage/athene/motcamera/MotCamera-deodexed.apk     (override: MOTCAMERA_APK=...)
# Changes made to the app:
#  - Storage.getExternalAltStorageDirectory() lists /storage to find an SD card; apps may not list
#    /storage any more (null), and the app crashed on start with a NullPointerException.
#    A null check now skips the SD card search (smali: if-eqz after File.listFiles()).
#  - lib/armeabi (ARMv5) is dropped, not needed. This does not avoid the notice "This app isn't
#    compatible with the latest version of Android": it comes once for every app with only 32-bit
#    libraries on a 64-bit phone. The armeabi-v7a libraries are kept and installed
#    next to the APK (lib/arm), the APK keeps them too.
#  - re-signed with the platform key by the build (LOCAL_CERTIFICATE := platform), as in stock.
# Needs: java (prebuilts/jdk), smali/baksmali (prebuilts/extract-tools/common/smali).
# Run from /src.
import hashlib, os, shutil, subprocess, sys, tempfile, zipfile

SRC_APK = os.environ.get("MOTCAMERA_APK", "/storage/athene/motcamera/MotCamera-deodexed.apk")
OUT_DIR = "vendor/motorola/athene/proprietary/priv-app/MotCamera"
JAVA = "prebuilts/jdk/jdk21/linux-x86/bin/java"
SMALI_DIR = "prebuilts/extract-tools/common/smali"
MK = "vendor/motorola/athene/Android.mk"
VENDOR_MK = "vendor/motorola/athene/athene-vendor.mk"
PERM_XML = "vendor/motorola/athene/proprietary/etc/permissions/privapp-permissions-motcamera.xml"
VERSION = "213-v1 229-v1"  # bump when the patch changes, forces a rebuild of the APK

def fail(msg):
    print("!!! PATCH FAILED: (213) " + msg)
    sys.exit(1)

if not os.path.exists(SRC_APK):
    fail("missing input %s" % SRC_APK)

h = hashlib.sha256(open(SRC_APK, "rb").read()).hexdigest()[:16] + " " + VERSION
stamp = os.path.join(OUT_DIR, ".stamp")
if os.path.exists(stamp) and open(stamp).read() == h and os.path.exists(os.path.join(OUT_DIR, "MotCamera.apk")):
    print("(213): MotCamera.apk already up to date")
else:
    work = tempfile.mkdtemp(prefix="mc213-")
    try:
        zin = zipfile.ZipFile(SRC_APK)
        open(os.path.join(work, "classes.dex"), "wb").write(zin.read("classes.dex"))
        sm = os.path.join(work, "smali")
        subprocess.check_call([JAVA, "-jar", SMALI_DIR + "/baksmali.jar", "d", "-o", sm,
                               os.path.join(work, "classes.dex")])
        p = os.path.join(sm, "com/motorola/camera/saving/Storage.smali")
        s = open(p).read()
        old = ("    invoke-virtual {v0}, Ljava/io/File;->listFiles()[Ljava/io/File;\n\n"
               "    move-result-object v0\n\n    array-length v1, v0\n")
        new = ("    invoke-virtual {v0}, Ljava/io/File;->listFiles()[Ljava/io/File;\n\n"
               "    move-result-object v0\n\n    if-eqz v0, :cond_122\n\n    array-length v1, v0\n")
        if s.count(old) != 1 or s.count(":cond_122\n") < 1:
            fail("Storage.smali does not match")
        open(p, "w").write(s.replace(old, new))
        # local (229): panorama frames. The app sizes them from a memory budget for its 100 stored
        # frames (width x height x 3 bytes): 15% of 2 GB for phones under 2 GB (athene reports
        # 1.89 GB), which allows only 640x480 (92 MB), so panoramas came out about 2150 px wide.
        # 19% allows 1280x960 (369 MB reserved, used only as frames are stored; 3 GB phones get
        # 1440x1080 with 17% of 3 GB). The camera has no 4:3 preview size in between.
        p = os.path.join(sm, "com/motorola/camera/fsm/actions/PanoramaActions$MemoryLimit.smali")
        s = open(p).read()
        old = "    const v5, 0x3e19999a    # 0.15f\n"
        if s.count(old) != 1:
            fail("(229) PanoramaActions$MemoryLimit.smali does not match")
        open(p, "w").write(s.replace(old, "    const v5, 0x3e428f5c    # 0.19f\n"))
        newdex = os.path.join(work, "classes-new.dex")
        subprocess.check_call([JAVA, "-jar", SMALI_DIR + "/smali.jar", "a", "--api", "28",
                               "-o", newdex, sm])
        if os.path.isdir(OUT_DIR):
            shutil.rmtree(OUT_DIR)
        os.makedirs(os.path.join(OUT_DIR, "lib/arm"))
        out = zipfile.ZipFile(os.path.join(OUT_DIR, "MotCamera.apk"), "w")
        for i in zin.infolist():
            n = i.filename
            if n.startswith("META-INF/") or n.startswith("lib/armeabi/") or n == "classes.dex":
                continue
            data = zin.read(n)
            out.writestr(i, data, compress_type=i.compress_type)
            if n.startswith("lib/armeabi-v7a/") and n.endswith(".so"):
                open(os.path.join(OUT_DIR, "lib/arm", os.path.basename(n)), "wb").write(data)
        out.write(newdex, "classes.dex", compress_type=zipfile.ZIP_DEFLATED)
        out.close()
        open(stamp, "w").write(h)
        print("(213): MotCamera.apk built (storage null check, no armeabi, 229 panorama 1280x960)")
    finally:
        shutil.rmtree(work, ignore_errors=True)

libs = sorted(f for f in os.listdir(os.path.join(OUT_DIR, "lib/arm")) if f.endswith(".so"))
if not libs:
    fail("no armeabi-v7a libraries")

s = open(MK).read()
if "local (213)" not in s:
    block = ("\n# local (213): Moto Camera (patched from stock, overlay/fix213.py)\n"
             "include $(CLEAR_VARS)\n"
             "LOCAL_MODULE := MotCamera\n"
             "LOCAL_MODULE_OWNER := motorola\n"
             "LOCAL_SRC_FILES := proprietary/priv-app/MotCamera/MotCamera.apk\n"
             "LOCAL_CERTIFICATE := platform\n"
             "LOCAL_MODULE_TAGS := optional\n"
             "LOCAL_MODULE_CLASS := APPS\n"
             "LOCAL_DEX_PREOPT := false\n"
             "LOCAL_MODULE_SUFFIX := .apk\n"
             "LOCAL_PRIVILEGED_MODULE := true\n"
             "LOCAL_MULTILIB := 32\n"
             "LOCAL_OPTIONAL_USES_LIBRARIES := com.motorola.camerabgproc com.motorola.frameworks.core.addon\n"
             "LOCAL_ENFORCE_USES_LIBRARIES := false\n"
             "LOCAL_PREBUILT_JNI_LIBS := " + " ".join("proprietary/priv-app/MotCamera/lib/arm/" + l for l in libs) + "\n"
             "include $(BUILD_PREBUILT)\n")
    open(MK, "a").write(block)
    print("(213): Android.mk: MotCamera module")
else:
    print("(213): already Android.mk")

os.makedirs(os.path.dirname(PERM_XML), exist_ok=True)
open(PERM_XML, "w").write("""<?xml version="1.0" encoding="utf-8"?>
<!-- local (213): privileged permissions of Moto Camera -->
<permissions>
    <privapp-permissions package="com.motorola.cameraone">
        <permission name="android.permission.STOP_APP_SWITCHES"/>
        <permission name="android.permission.WRITE_SECURE_SETTINGS"/>
        <permission name="android.permission.WRITE_MEDIA_STORAGE"/>
    </privapp-permissions>
</permissions>
""")

v = open(VENDOR_MK).read()
if "local (213)" not in v:
    v += ("\n# local (213): Moto Camera\n"
          "PRODUCT_PACKAGES += \\\n    MotCamera\n"
          "PRODUCT_COPY_FILES += \\\n"
          "    vendor/motorola/athene/proprietary/etc/permissions/privapp-permissions-motcamera.xml:"
          "$(TARGET_COPY_OUT_SYSTEM)/etc/permissions/privapp-permissions-motcamera.xml\n")
    open(VENDOR_MK, "w").write(v)
    print("(213): athene-vendor.mk: MotCamera + privapp permissions")
else:
    print("(213): already athene-vendor.mk")
