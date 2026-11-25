#!/bin/sh
# Test update-binary.sh on a sparse copy of the athene GPT (entries 44..48 with the real
# sectors, read from the phone's /sys/block/mmcblk0/mmcblk0pN/{start,size}). Needs sgdisk.
set -e
here=$(cd "$(dirname "$0")" && pwd)
t=$(mktemp -d)
img=$t/disk.img
truncate -s $((30777344 * 512)) "$img"
sgdisk -o "$img" >/dev/null
sgdisk -a 1 -n 44:589824:655359 -c 44:customize \
            -n 45:655360:1998847 -c 45:oem -t 45:8300 \
            -n 46:1998848:2523135 -c 46:cache -t 46:8300 \
            -n 47:2523136:7766015 -c 47:system -t 47:8300 -A 47:set:60 \
            -n 48:7766016:30711551 -c 48:userdata -t 48:8300 "$img" >/dev/null
printf 'USERDATA' | dd of="$img" bs=512 seek=7766016 conv=notrunc 2>/dev/null
for p in 45 46 47 48; do sgdisk -i $p "$img" | grep -E 'unique|Attr' | tr '\n' ' '; echo; done > $t/before
for m in resize restore; do sed "s/@MODE@/$m/" "$here/update-binary.sh" > $t/$m.sh; done
run() { echo "== $1"; TEST=1 DISK=$img sh $t/$1.sh 3 1 $t/x.zip; echo "exit $?"; }
layout() { sgdisk -p "$img" | awk '$1>=44'; }
run resize;  layout
run resize   # again: already done
run restore; layout
run restore || true
for p in 45 46 47 48; do sgdisk -i $p "$img" | grep -E 'unique|Attr' | tr '\n' ' '; echo; done > $t/after
cmp $t/before $t/after && echo "GUIDs + attributes kept"
[ "$(dd if="$img" bs=512 skip=7766016 count=1 2>/dev/null | head -c 8)" = USERDATA ] && echo "userdata untouched"
sgdisk -a 1 -d 46 -n 46:2000000:2523135 -c 46:cache "$img" >/dev/null   # odd layout: must refuse
run resize || true
rm -rf "$t"
