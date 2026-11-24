# local (138): Widevine DRM HAL.
# 1) /vendor/bin/hw/android.hardware.drm@1.2-service.widevine did not link: libwvhidl.so needs
#    libprotobuf-cpp-lite.so (the Android 10 name). We ship that protobuf (3.9.1) as the VNDK
#    compat lib libprotobuf-cpp-lite-v29.so (fix 108). Point libwvhidl at it with patchelf.
#    Tested on device 2026-11-24: with the v29 lib under the old name the service links and starts.
# 2) The service then aborts in registerAsService("widevine"): the device manifest declared
#    drm @1.0 (default + widevine) and @1.2 clearkey, but the blob is a @1.2 service and clearkey is
#    an AIDL service on A17 (nothing provides HIDL clearkey/default -> hwservicemanager tried to
#    lazy-start them every second). Declare exactly what exists: @1.2 widevine.
# Run from /src.
import os, subprocess

PE = "prebuilts/extract-tools/linux-x86/bin/patchelf-0_18"
lib = "vendor/motorola/athene/proprietary/vendor/lib64/libwvhidl.so"
needed = subprocess.run([PE, "--print-needed", lib], capture_output=True, text=True,
                        check=True).stdout.split()
if "libprotobuf-cpp-lite-v29.so" in needed:
    print("(138): already libwvhidl")
elif "libprotobuf-cpp-lite.so" in needed:
    if not os.path.exists(lib + ".orig"):
        subprocess.run(["cp", "-p", lib, lib + ".orig"], check=True)
    subprocess.run([PE, "--replace-needed", "libprotobuf-cpp-lite.so",
                    "libprotobuf-cpp-lite-v29.so", lib], check=True)
    print("(138): ok libwvhidl")
else:
    print("!!! PATCH FAILED: (138) libwvhidl needed list unexpected: %s" % needed)

m = "device/motorola/athene/configs/hidl/manifest.xml"
s = open(m).read()
old = """        <name>android.hardware.drm</name>
        <transport>hwbinder</transport>
        <version>1.0</version>
        <interface>
            <name>ICryptoFactory</name>
            <instance>default</instance>
            <instance>widevine</instance>
        </interface>
        <interface>
            <name>IDrmFactory</name>
            <instance>default</instance>
            <instance>widevine</instance>
        </interface>
        <fqname>@1.2::ICryptoFactory/clearkey</fqname>
        <fqname>@1.2::IDrmFactory/clearkey</fqname>
"""
new = """        <name>android.hardware.drm</name>
        <transport>hwbinder</transport>
        <!-- local (138): the widevine blob is a @1.2 service; clearkey is AIDL on A17 -->
        <fqname>@1.2::ICryptoFactory/widevine</fqname>
        <fqname>@1.2::IDrmFactory/widevine</fqname>
"""
if "local (138)" in s:
    print("(138): already manifest")
elif s.count(old) != 1:
    print("!!! PATCH FAILED: (138) %s" % m)
else:
    open(m, "w").write(s.replace(old, new))
    print("(138): ok manifest")
