# Fixes (CyanogenMod)

Every change to the CyanogenMod trees for athene, numbered in the order it was found. Numbers on
this branch start at 1 and are separate from the LineageOS branch.

| # | Problem | Fix | Files |
|---|---|---|---|
| 1 | The 3.10 kernel has no `/dev/log` and `/dev/alarm`. Android 4.4 has no logd: without the log driver nothing is logged, and the alarm manager and `SystemClock` open `/dev/alarm` | `logger.c` and `alarm-dev.c` from Linux 3.10 put back, switched on in the 32-bit `athene_defconfig`. Binder needs nothing: a 32-bit kernel uses the Android 4.4 protocol by default. Not booted yet | kernel/patches/0001-log-and-alarm-drivers.patch, scripts/athene-cm11-kernel.sh |
| 2 | CM 11 does not know the G4 | Minimal device tree for the first boot: Motorola's 32-bit boot image layout, `/data` on f2fs, adb over FunctionFS, the screen drawn by the CPU (framebuffer gralloc and software GLES 1), no vendor blobs, SELinux permissive. `prebuilt/zImage` comes from the kernel script and `prebuilt/dt.img` is the one of the LineageOS 24 build; neither is in this repository. Accepted by `lunch cm_athene-userdebug`, not booted yet | device/motorola/athene/, scripts/athene-cm11-build.sh |
| 3 | The 32-bit kernel did not link: ``undefined reference to `__aeabi_uldivmod` `` in the exFAT/FAT driver (sdfat), which divides a 64-bit number directly | `div_u64()` in `amap_create()` | kernel/patches/0002-sdfat-div_u64.patch |
| 4 | The 32-bit `athene_defconfig` leaves out VFP and NEON, so programs built for `armv7-a-neon` (all of CM 11) could not run. Found before the first boot by comparing the settings with the ones inside Motorola's Android 6 and 8.1 kernels | `CONFIG_VFP`, `CONFIG_NEON` and `CONFIG_KERNEL_MODE_NEON` on; this also brings back the NEON versions of AES and SHA | kernel/patches/0003-enable-vfp-and-neon.patch |
| 5 | The build stops at `vendor/cm/bootanimation/Android.mk`: CM 11 draws its boot animation with ImageMagick, which the build image did not have | `imagemagick` in the build image | tools/server/Dockerfile.athene-cm11 |
| 6 | The build ran for the product `generic` instead of the G4 and failed in BusyBox (`arm-linux-androideabi-gcc: not found`): the build script ran `lunch` in a pipe, so its settings were lost | `lunch` outside the pipe, and the script stops if the product is not `cm_athene` | scripts/athene-cm11-build.sh |
| 7 | Java 7 cannot open any jar ("mmap failed for CEN and END part of zip file") when the tree is on a mergerfs mount with `cache.files=off`: that mount refuses shared memory mapping | Build from the plain ext4 disk under it | scripts/athene-cm11-build.sh |
