# local (197): with fix 196 rild loads libril-qc-qmi-1, but the dlopen fails:
# "library libprotobuf-cpp-full.so not found: needed by /vendor/lib64/libsettings.so".
# libsettings (Qualcomm settings daemon library, linked by qcril) was built against protobuf 3.0
# (Android 8/9). The vendor protobuf we ship (3.9.1, libprotobuf-cpp-full-v29, fix 76) lacks 17 of
# the 60 protobuf symbols libsettings imports (GoogleOnceInitImpl, InitEmptyString,
# NewGeneratedMessageReflection, ...), so renaming it would only move the failure.
# Fix: ship AOSP's Android 9 VNDK protobuf (prebuilts/vndk/v28, has all 60 symbols) on vendor as
# libprotobuf-cpp-full-v28.so (SONAME renamed so it cannot clash with the v29 lib) and point
# libsettings at it with patchelf. Also lets vendor_init set vendor.rild.libpath from
# /vendor/build.prop (run 37 logged a denial for it).
# The v28 lib comes from a prebuilts/vndk/v28 checkout (LineageOS 18.1 tree has one): set VNDK28
# to its path if it is not at the default below.
# Run from /src. Idempotent.
import os
import shutil
import subprocess

TAG = "197"
PE = "prebuilts/extract-tools/linux-x86/bin/patchelf-0_18"
V28 = os.environ.get("VNDK28", "/hdd/athene/lineage-18.1/prebuilts/vndk/v28")
SRC = V28 + "/arm64/arch-arm64-armv8-a/shared/vndk-core/libprotobuf-cpp-full.so"
DST = "device/motorola/athene/prebuilt/vendor/lib64/libprotobuf-cpp-full-v28.so"
LIB = "vendor/motorola/athene/proprietary/vendor/lib64/libsettings.so"
NEW = "libprotobuf-cpp-full-v28.so"

def fail(msg):
    raise SystemExit("!!! PATCH FAILED: (%s) %s" % (TAG, msg))

def pe(*args):
    return subprocess.run([PE] + list(args), capture_output=True, text=True, check=True).stdout

# 1. the protobuf 3.0 lib, renamed
if not os.path.exists(DST):
    if not os.path.exists(SRC):
        fail("no VNDK v28 protobuf at %s (set VNDK28)" % SRC)
    os.makedirs(os.path.dirname(DST), exist_ok=True)
    shutil.copy(SRC, DST)
if pe("--print-soname", DST).strip() != NEW:
    pe("--set-soname", NEW, DST)

p = "device/motorola/athene/device.mk"
s = open(p).read()
if NEW not in s:
    open(p, "a").write(
        "\n# local (197): protobuf 3.0 (AOSP VNDK v28) for Qualcomm's libsettings (qcril)\n"
        "PRODUCT_COPY_FILES += device/motorola/athene/prebuilt/vendor/lib64/" + NEW +
        ":$(TARGET_COPY_OUT_VENDOR)/lib64/" + NEW + "\n")

# 2. libsettings -> the renamed lib
needed = pe("--print-needed", LIB).split()
if NEW in needed:
    pass
elif "libprotobuf-cpp-full.so" in needed:
    if not os.path.exists(LIB + ".orig"):
        subprocess.run(["cp", "-p", LIB, LIB + ".orig"], check=True)
    pe("--replace-needed", "libprotobuf-cpp-full.so", NEW, LIB)
else:
    fail("libsettings needed list unexpected: %s" % needed)

# 3. sepolicy
shutil.copy("/jobs/overlay/fix197/athene_ril.te", "device/motorola/athene/sepolicy/athene-local4/athene_ril.te")
print("(%s): protobuf 3.0 (v28) installed, libsettings relinked" % TAG)
