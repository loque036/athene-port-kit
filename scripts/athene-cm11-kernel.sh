#!/bin/bash
# CM 11: 32-bit athene kernel. /k = source, /out = output, /tc = cm-11.0 prebuilts
set -o pipefail; cd /k
export ARCH=arm SUBARCH=arm CROSS_COMPILE=/tc/gcc/linux-x86/arm/arm-eabi-4.7/bin/arm-eabi- KBUILD_BUILD_USER=athene KBUILD_BUILD_HOST=athene
echo "##### kernel cm11 $(date '+%F %T')"
make O=/out athene_defconfig && make O=/out -j3 zImage dtbs 2>&1 && make O=/out INSTALL_HDR_PATH=/out/usr headers_install; rc=$?
echo "EXIT=$rc $(date '+%F %T')"; ls -l /out/arch/arm/boot/zImage; exit $rc
