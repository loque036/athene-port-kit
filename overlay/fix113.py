#!/usr/bin/env python3
# local (113): LOS 24 builds kernels with clang only (GCC kernel path and aarch64 GCC prebuilts removed), but the
# 3.10 athene kernel is built with GCC 4.9. Use the tested 23.2 run-15 kernel + dt.img as prebuilts
# (/jobs/overlay/kernel-prebuilt; rebuild them with /build/kwork + GCC 4.9 when the kernel changes).
# Also kernel 3.10 ignores LLVM=1 -> host tools default to gcc (absent) -> headers_install failed silently ->
# every kernel header (msm_mdp.h, msm_kgsl.h, sound/*.h, stml0xx.h, rmnet_data.h) missing. Pass clang host tools.
# Idempotent. Run from /src.
import os, shutil
NL = chr(10)
D = "device/motorola/athene/prebuilt"
os.makedirs(D, exist_ok=True)
for f in ["Image.gz", "dt.img"]:
    shutil.copyfile("/jobs/overlay/kernel-prebuilt/" + f, D + "/" + f)
b = "device/motorola/athene/BoardConfig.mk"
s = open(b).read()
if "# local (113)" in s:
    print("fix113: already (prebuilts refreshed)")
else:
    s = s.rstrip(NL) + NL + NL + NL.join([
        "# local (113): GCC-built 3.10 kernel as prebuilt (LOS 24 kernel build is clang-only); clang host tools for headers",
        "TARGET_FORCE_PREBUILT_KERNEL := true",
        "TARGET_PREBUILT_KERNEL := device/motorola/athene/prebuilt/Image.gz",
        "BOARD_KERNEL_PREBUILT_DT := device/motorola/athene/prebuilt/dt.img",
        "TARGET_KERNEL_ADDITIONAL_FLAGS += HOSTCC=$(TARGET_KERNEL_CLANG_PATH)/bin/clang HOSTCXX=$(TARGET_KERNEL_CLANG_PATH)/bin/clang++ HOSTAR=$(TARGET_KERNEL_CLANG_PATH)/bin/llvm-ar HOSTLD=$(TARGET_KERNEL_CLANG_PATH)/bin/ld.lld",
        ""])
    open(b, "w").write(s); print("fix113: appended")
