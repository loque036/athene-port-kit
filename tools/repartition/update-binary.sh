#!/sbin/sh
# athene (Moto G4 / G4 Plus) system partition resize, run from recovery (TWRP with sgdisk).
#
#   resize : oem 656 MB + cache 256 MB + system 2560 MB  ->  oem 16 MB + cache 64 MB + system 3392 MB
#   restore: back to the stock layout
#
# Long sgdisk options only: the AOSP sgdisk in TWRP has no short ones.
# Only GPT entries 45 (oem), 46 (cache) and 47 (system) change. They are contiguous and sit just
# before userdata (48), which is NOT touched: no data wipe. Partition numbers, names, type GUIDs,
# unique GUIDs and attributes are kept, so /dev/block/by-name/* keeps working.
# After the change the contents of oem, cache and system are invalid: cache and system are
# formatted (or must be after a reboot to recovery), and a ROM built for the new size is flashed.
#
# MODE is filled in by pack.py. Test on an image: TEST=1 DISK=disk.img sh update-binary.sh 3 1 x.zip

MODE=@MODE@
OUTFD=$2
ZIP=$3
DISK=${DISK:-/dev/block/mmcblk0}

if [ "$TEST" = 1 ]; then
  ui() { echo "$*"; }
else
  ui() { echo "ui_print $*" > /proc/self/fd/$OUTFD; echo "ui_print" > /proc/self/fd/$OUTFD; }
fi
die() { ui "ERROR: $*"; ui "Nothing was changed."; exit 1; }

# layouts: "first last" sector (512 B) of 45 oem, 46 cache, 47 system
STOCK="655360 1998847 1998848 2523135 2523136 7766015"
BIG="655360 688127 688128 819199 819200 7766015"
NAMES="oem cache system"
DATA_FIRST=7766016   # userdata (48) first sector, same in both layouts

if [ "$MODE" = resize ]; then FROM=$STOCK; TO=$BIG; else FROM=$BIG; TO=$STOCK; fi

ui "athene system partition: $MODE"
ui "--------------------------------"

# ---- checks ---------------------------------------------------------------------------------
if [ "$TEST" != 1 ]; then
  dev=$(getprop ro.product.device); [ -z "$dev" ] && dev=$(getprop ro.build.product)
  case "$dev" in athene|athene_f) ;; *) die "this zip is for athene only (found '$dev')";; esac
fi
SGDISK=$(command -v sgdisk) || die "sgdisk not found in this recovery (use TWRP 14.1 for athene)"

info() { "$SGDISK" --info="$1" "$DISK" 2>/dev/null; }
field() { sed -n "s/^$1: *//p" | head -1; }
cur_layout() {
  for n in 45 46 47; do
    i=$(info $n)
    printf '%s %s ' "$(echo "$i" | field 'First sector' | cut -d' ' -f1)" \
                    "$(echo "$i" | field 'Last sector' | cut -d' ' -f1)"
  done
}
"$SGDISK" --print "$DISK" 2>/dev/null | grep -q 'Sector size (logical[^:]*): 512' || die "cannot read the GPT of $DISK (or sector size is not 512)"
"$SGDISK" --verify "$DISK" 2>&1 | grep -q 'No problems found' || die "GPT verification failed, not touching it"

k=1
for want in $NAMES; do
  n=$((44 + k))
  got=$(info $n | field 'Partition name' | tr -d "'")
  [ "$got" = "$want" ] || die "partition $n is '$got', expected '$want'"
  k=$((k + 1))
done
got=$(info 48 | field 'Partition name' | tr -d "'")
[ "$got" = userdata ] || die "partition 48 is '$got', expected 'userdata'"
[ "$(info 48 | field 'First sector' | cut -d' ' -f1)" = $DATA_FIRST ] || die "userdata does not start at sector $DATA_FIRST"

sig() { for n in 45 46 47 48; do info $n | grep -vE "^(First|Last) sector|^Partition size"; done; "$SGDISK" --print "$DISK" 2>/dev/null | grep "table holds"; }
now=$(cur_layout)
if [ "$now" = "$TO " ]; then [ "$MODE" = resize ] && ui "Already done: system is already 3392 MB." || ui "Already done: the layout is already stock."; exit 0; fi
[ "$now" = "$FROM " ] || die "unknown layout ($now), expected ($FROM)"

# ---- unmount --------------------------------------------------------------------------------
if [ "$TEST" != 1 ]; then
  case "$(readlink -f "$ZIP")" in /cache/*|/system*|/oem*) die "move the zip off /cache first (internal storage or SD card)";; esac
  for m in /cache /system_root /system /oem /mnt/system; do umount "$m" 2>/dev/null; done
  for n in 45 46 47; do
    grep -q "mmcblk0p$n " /proc/mounts && die "mmcblk0p$n is still mounted"
  done
fi

# ---- backup ---------------------------------------------------------------------------------
stamp=$(date +%Y%m%d-%H%M%S)
saved=""
for d in /tmp "$(dirname "$ZIP")" /sdcard /external_sd; do
  [ -d "$d" ] && [ -w "$d" ] || continue
  f="$d/athene-gpt-before-$MODE-$stamp.bin"
  "$SGDISK" --backup="$f" "$DISK" >/dev/null 2>&1 && saved="$saved $f"
done
[ -n "$saved" ] || die "could not save a GPT backup"
ui "GPT backup:"; for f in $saved; do ui "  $f"; done

before=$(sig)
# ---- rewrite 45..47 -------------------------------------------------------------------------
set -- $TO
args=""
k=1
for name in $NAMES; do
  n=$((44 + k))
  i=$(info $n)
  type=$(echo "$i" | field 'Partition GUID code' | cut -d' ' -f1)
  uuid=$(echo "$i" | field 'Partition unique GUID')
  attr=$(echo "$i" | field 'Attribute flags')
  first=$1; last=$2; shift 2
  args="$args --new=$n:$first:$last --typecode=$n:$type --partition-guid=$n:$uuid --change-name=$n:$name"
  [ "$attr" != 0000000000000000 ] && args="$args --attributes=$n:=:$attr"
  k=$((k + 1))
done
ui "Writing the new partition table..."
"$SGDISK" --set-alignment=1 --delete=45 --delete=46 --delete=47 $args "$DISK" >/tmp/athene-sgdisk.log 2>&1 \
  || { ui "sgdisk failed, see /tmp/athene-sgdisk.log"; ui "Restore: sgdisk --load-backup=<backup> $DISK"; exit 1; }

now=$(cur_layout)
if [ "$now" != "$TO " ] || [ "$(sig)" != "$before" ] || ! "$SGDISK" --verify "$DISK" 2>&1 | grep -q 'No problems found'; then
  ui "ERROR: the result does not look right ($now). Putting the backup back..."
  set -- $saved
  "$SGDISK" --load-backup="$1" "$DISK" >/dev/null 2>&1 && ui "Backup restored, layout unchanged." \
    || ui "Backup restore FAILED: sgdisk --load-backup=$1 $DISK"
  exit 1
fi

# wipe the old filesystem signatures at the start of the three partitions (1 MiB each)
set -- $TO
for n in 45 46 47; do
  dd if=/dev/zero of="$DISK" bs=512 seek=$1 count=2048 conv=notrunc 2>/dev/null
  shift 2
done
ui "Done: oem, cache and system moved."

# ---- let the kernel see it ------------------------------------------------------------------
if [ "$TEST" != 1 ] && blockdev --rereadpt "$DISK" 2>/dev/null; then
  sleep 2
  ui "Formatting cache and system..."
  mke2fs -F -t ext4 -b 4096 /dev/block/mmcblk0p46 >/dev/null 2>&1 || ui "  cache format failed: Wipe > Advanced > Cache"
  mke2fs -F -t ext4 -b 4096 /dev/block/mmcblk0p47 >/dev/null 2>&1 || ui "  system format failed: Wipe > Advanced > System"
  ui "Now flash a ROM built for this layout."
else
  ui "The partition table is in use, the kernel will see it after a reboot:"
  ui "  1. Reboot > Recovery"
  ui "  2. Wipe > Advanced > tick Cache and System > Swipe"
  ui "  3. Flash a ROM built for this layout."
fi
if [ "$MODE" = resize ]; then
  ui "System is now 3392 MB. Older ROMs (2560 MB system) still install."
else
  ui "Stock layout back. Flash a ROM for the 2560 MB system, or stock firmware."
fi
exit 0
