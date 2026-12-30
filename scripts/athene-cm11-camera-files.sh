#!/bin/bash
# Take the camera files of the stock Android 8.1 (closed source) into a cm-11.0 tree.
# Usage: athene-cm11-camera-files.sh <cm-11.0 tree> <system image of the stock ROM, raw ext4>
# Needs debugfs 1.43 or newer. The list is in athene-cm11-camera-files.sha256.
set -euo pipefail
L=$(cd "$(dirname "$0")" && pwd)/athene-cm11-camera-files.sha256
I=$(realpath "${2:?system image}"); D=${1:?tree}/vendor/motorola/athene/camera
mkdir -p "$D"; cd "$D"
if ! sha256sum -c --status "$L" 2>/dev/null; then
  T=$(mktemp -d); trap 'rm -rf "$T"' EXIT
  mkdir -p "$T/vendor"
  debugfs -R "rdump /lib $T" "$I" 2>/dev/null; debugfs -R "rdump /vendor/lib $T/vendor" "$I" 2>/dev/null
  debugfs -R "rdump /etc/firmware $T" "$I" 2>/dev/null
  mkdir -p "$T/bin"
  debugfs -R "dump /bin/linker $T/bin/linker" "$I" 2>/dev/null
  debugfs -R "dump /vendor/bin/mm-qcamera-daemon $T/bin/mm-qcamera-daemon" "$I" 2>/dev/null
  while read -r _ f; do
    case $f in
      tree/system/*) s=${f#tree/system/};;
      *) s=$f;;
    esac
    mkdir -p "$(dirname "$f")"; cp "$T/$s" "$f"
  done < "$L"
fi
sha256sum -c --quiet "$L" && echo "camera files: ok"
