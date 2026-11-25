#!/bin/sh
# Test update-binary.sh on a sparse copy of the athene GPT: entries 44..48 with the real sectors,
# type GUIDs and Motorola attribute flags, and the phone's 48-entry table (read with
# sgdisk --info / --print in TWRP on 2026-11-25). Only long sgdisk options in update-binary.sh,
# like the AOSP sgdisk in TWRP. Needs sgdisk.
set -e
here=$(cd "$(dirname "$0")" && pwd)
t=$(mktemp -d)
img=$t/disk.img
truncate -s $((30777344 * 512)) "$img"
sgdisk -o "$img" >/dev/null
sgdisk --resize-table=48 "$img" >/dev/null
sgdisk -a 1 -n 44:589824:655359 -c 44:customize -t 44:F27DF0F0-47DD-11E1-B86C-0800200C9A66 \
            -n 45:655360:1998847 -c 45:oem -t 45:97D7B011-54DA-4835-B3C4-917AD6E73D74 -A 45:=:100000000000C648 \
            -n 46:1998848:2523135 -c 46:cache -t 46:5594C694-C871-4B5F-90B1-690A6F68E0F7 -A 46:=:0000000000000058 \
            -n 47:2523136:7766015 -c 47:system -t 47:97D7B011-54DA-4835-B3C4-917AD6E73D74 -A 47:=:100000000000C6C8 \
            -n 48:7766016:30711551 -c 48:userdata -t 48:1B81E7E6-F50D-419B-A739-2AEEF8DA3335 -A 48:=:0000000000000018 \
            "$img" >/dev/null
printf 'USERDATA' | dd of="$img" bs=512 seek=7766016 conv=notrunc 2>/dev/null
sig() { for p in 44 45 46 47 48; do sgdisk --info=$p "$img" | grep -E 'GUID code|unique|Attr|name' | tr '\n' ' '; echo; done
        sgdisk --print "$img" | grep 'table holds'; }
sig > $t/before
cat $t/before
for m in resize restore; do sed "s/@MODE@/$m/" "$here/update-binary.sh" > $t/$m.sh; done
run() { echo "== $1"; TEST=1 DISK=$img sh $t/$1.sh 3 1 $t/x.zip; echo "exit $?"; }
layout() { sgdisk --print "$img" | awk '/table holds/ || $1>=44'; }
run resize;  layout
run resize   # again: already done
run restore; layout
run restore
sig > $t/after
cmp $t/before $t/after && echo "OK: types, GUIDs, attributes, names and table size kept"
[ "$(dd if="$img" bs=512 skip=7766016 count=1 2>/dev/null | head -c 8)" = USERDATA ] && echo "OK: userdata untouched"
sgdisk -a 1 -d 46 -n 46:2000000:2523135 -c 46:cache "$img" >/dev/null   # odd layout: must refuse
run resize || true
rm -rf "$t"
