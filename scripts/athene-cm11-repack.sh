#!/bin/bash
# CM 11 for athene: put a new kernel and new rootdir files into boot.img without a full build.
# Run it in the build image: the old host tools are 32-bit.
# usage: athene-cm11-repack.sh <cm-11.0 tree> <zImage> <new boot.img>   (needs one finished build)
set -eo pipefail; T=$1; Z=$2; O=$3; D=$T/device/motorola/athene; P=$T/out/target/product/athene; B=$T/out/host/linux-x86/bin
cp $D/rootdir/* $P/root/
$B/mkbootfs $P/root | gzip -9n > $P/ramdisk-repack.img
cmd=$(sed -n 's/^BOARD_KERNEL_CMDLINE := //p' $D/BoardConfig.mk)
$B/mkbootimg --kernel $Z --ramdisk $P/ramdisk-repack.img --cmdline "$cmd" --base 0x80000000 --pagesize 2048 \
    --ramdisk_offset 0x01000000 --tags_offset 0x00000100 --dt $D/prebuilt/dt.img --output $O
rm $P/ramdisk-repack.img; ls -l $O
