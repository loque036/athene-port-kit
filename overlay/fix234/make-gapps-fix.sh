#!/bin/bash
# Builds athene-gapps-fix-<date>.zip (234) from a finished LineageOS 24 build tree.
# fsck.erofs is the recovery copy from the same build: it only needs libraries TWRP 14.1
# already has (libbase, libcutils, libext2_uuid, liblog, liblz4, libselinux).
# Usage: make-gapps-fix.sh <tree> <outdir>
set -euo pipefail
TREE=${1:?tree}
OUT=${2:?outdir}
HERE=$(cd "$(dirname "$0")" && pwd)
BIN="$TREE/out/target/product/athene/recovery/root/system/bin/fsck.erofs"
[ -x "$BIN" ] || { echo "no $BIN"; exit 1; }
W=$(mktemp -d)
trap 'rm -rf "$W"' EXIT
mkdir -p "$W/META-INF/com/google/android"
cp "$HERE/update-binary" "$W/META-INF/com/google/android/update-binary"
echo "# dummy: the work is done by update-binary" > "$W/META-INF/com/google/android/updater-script"
cp "$BIN" "$W/fsck.erofs"
Z="$OUT/athene-gapps-fix-$(date -u +%Y%m%d).zip"
rm -f "$Z"
(cd "$W" && zip -q -r -X "$Z" META-INF fsck.erofs)
sha256sum "$Z"
