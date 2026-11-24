#!/usr/bin/env python3
"""(71) A14 libhidlbase dropped android::hardware::details::gBnConstructorMap/gBsConstructorMap, which the
2016-2019 HIDL interface blobs reference -> "CANNOT LINK EXECUTABLE ... gBnConstructorMap" for GNSS, netmgrd,
cnd, IMS, power, panel, ... Build libathenehidlshim (system + vendor variants) defining the symbols and add it
as DT_NEEDED to every proprietary blob that references them. Idempotent; run from the source root."""
import os, subprocess, sys

D = "device/motorola/athene/shims/hidlbase"
P = "vendor/motorola/athene/proprietary"
PATCHELF = "prebuilts/extract-tools/linux-x86/bin/patchelf-0_17_2"
READELF = "prebuilts/clang/host/linux-x86/llvm-binutils-stable/llvm-readelf"
SHIM = "libathenehidlshim.so"
SYMS = ("_ZN7android8hardware7details17gBnConstructorMapE", "_ZN7android8hardware7details17gBsConstructorMapE")

os.makedirs(D, exist_ok=True)
open(f"{D}/gBnsConstructorMap.cpp", "w").write("""// local (71): ABI shim, copy of hardware/lineage/compat/libhidlbase/gBnsConstructorMap.cpp
#include <hidl/Static.h>
namespace android {
namespace hardware {
namespace details {
DoNotDestruct<BnConstructorMap> gBnConstructorMap{};
DoNotDestruct<BsConstructorMap> gBsConstructorMap{};
}  // namespace details
}  // namespace hardware
}  // namespace android
""")
open(f"{D}/Android.bp", "w").write("""// local (71)
cc_library_shared {
    name: "libathenehidlshim",
    srcs: ["gBnsConstructorMap.cpp"],
    shared_libs: ["libhidlbase"],
    vendor_available: true,
    compile_multilib: "both",
}
""")

dm = "device/motorola/athene/device.mk"
s = open(dm).read()
if "libathenehidlshim" not in s:
    open(dm, "w").write(s + "\n# local (71): HIDL ABI shim for old interface blobs\nPRODUCT_PACKAGES += libathenehidlshim libathenehidlshim.vendor\n")

def run(*a):
    return subprocess.run(a, capture_output=True, text=True)

patched = already = 0
for root, _, files in os.walk(P):
    for fn in files:
        f = os.path.join(root, fn)
        if os.path.islink(f) or not (fn.endswith(".so") or "/bin/" in f):
            continue
        r = run(READELF, "--dyn-syms", "-W", f)
        if r.returncode or not any((" UND " in l and any(x in l for x in SYMS)) for l in r.stdout.splitlines()):
            continue
        d = run(READELF, "-d", "-W", f).stdout
        if f"[{SHIM}]" in d:
            already += 1
            continue
        x = run(PATCHELF, "--add-needed", SHIM, f)
        if x.returncode:
            print("!!! PATCH FAILED: (71) patchelf", f, x.stderr.strip())
            continue
        patched += 1
print(f"hidlshim (71): patched {patched}, already {already}")
