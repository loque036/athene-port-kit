#!/bin/bash
# CM 11 for athene: boot.img + system.img. /src = cm-11.0 tree, /kout = kernel output, /ccache = ccache
# Runs in rom-build:athene-cm11 (Ubuntu 14.04, Java 7). /src must be on a plain disk (ext4): Java 7
# maps its jars into memory, which a mergerfs mount with cache.files=off refuses.
set -o pipefail; cd /src
Z=/kout/arch/arm/boot/zImage; P=device/motorola/athene/prebuilt
[ -s $Z ] || { echo "no kernel at $Z"; echo "EXIT=1"; exit 1; }
cp $Z $P/zImage && [ -s $P/dt.img ] || { echo "no $P/dt.img"; echo "EXIT=1"; exit 1; }
# the display HAL is built with the headers of our kernel
[ -d /kout/usr/include/linux ] || { echo "no kernel headers: run athene-cm11-kernel.sh"; echo "EXIT=1"; exit 1; }
H=out/target/product/athene/obj/KERNEL_OBJ/usr; mkdir -p $H && rsync -a --delete /kout/usr/include $H/ || { echo "EXIT=1"; exit 1; }
export USE_CCACHE=1 CCACHE_DIR=/ccache BUILD_USERNAME=builder BUILD_HOSTNAME=athene LC_ALL=C
prebuilts/misc/linux-x86/ccache/ccache -M 8G >/dev/null
. build/envsetup.sh >/dev/null 2>&1
# not in a pipe: lunch must set the product in this shell
lunch cm_athene-${VARIANT:-userdebug} >/tmp/lunch.txt 2>&1; tail -18 /tmp/lunch.txt
[ "$TARGET_PRODUCT" = cm_athene ] || { echo "lunch failed: $TARGET_PRODUCT"; echo "EXIT=1"; exit 1; }
# make does not notice changed properties: without this, build.prop and default.prop stay as they were
rm -f out/target/product/athene/system/build.prop out/target/product/athene/root/default.prop
echo "##### make $(date '+%F %T')"
make -k -j${JOBS:-3} ${TARGETS:-bootimage systemimage} 2>&1; rc=$?
ls -l out/target/product/athene/*.img; echo "EXIT=$rc $(date '+%F %T')"; exit $rc
