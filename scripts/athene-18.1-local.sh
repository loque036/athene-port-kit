#!/bin/bash
# Local fixes on top of Moto-G4-Plus-CAF lineage-18.1 (idempotent). Run from /src.
set -e
# recovery.img was 17410048 > 17408000: 18.1 ignores LZMA_RAMDISK_TARGETS, ramdisk was gzip.
# -> XZ-compress ramdisks, and enable XZ initramfs support in the kernel.
B=device/motorola/athene/BoardConfig.mk
grep -q "^# local: xz ramdisk" $B || cat >> $B <<'M'

# local: xz ramdisk (recovery.img size limit), see /build/jobs/athene-18.1-local.sh
BOARD_RAMDISK_USE_XZ := true
TARGET_KERNEL_ADDITIONAL_CONFIG := athene_local.config
M
printf 'CONFIG_RD_XZ=y\nCONFIG_XZ_DEC=y\n' > kernel/motorola/athene/arch/arm64/configs/athene_local.config
echo "local patches applied"
