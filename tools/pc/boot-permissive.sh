#!/bin/bash
# local (184): SELinux permissive fallback.
# usage: tools/pc/boot-permissive.sh boot.img [boot-permissive.img]
# Copies an athene boot.img (header v0) and appends androidboot.selinux=permissive to the kernel
# command line, which is a fixed 512-byte field at offset 64. Nothing else changes, and the
# bootloader does not check a hash over it. Then: fastboot flash boot boot-permissive.img
# (or fastboot boot boot-permissive.img for one boot).
set -euo pipefail
in=${1:?usage: $0 boot.img [out.img]}
out=${2:-${in%.img}-permissive.img}
[ "$(head -c 8 "$in")" = "ANDROID!" ] || { echo "not an Android boot image: $in" >&2; exit 1; }
cmd=$(dd if="$in" bs=1 skip=64 count=512 status=none | tr -d '\0')
case "$cmd" in *androidboot.selinux=*) echo "command line already sets a SELinux mode: $cmd" >&2; exit 1;; esac
new="$cmd androidboot.selinux=permissive"
[ ${#new} -lt 512 ] || { echo "command line too long" >&2; exit 1; }
cp "$in" "$out"
{ printf '%s' "$new"; head -c $((512 - ${#new})) /dev/zero; } | dd of="$out" bs=1 seek=64 conv=notrunc status=none
echo "$out: $new"
