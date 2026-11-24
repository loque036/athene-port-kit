#!/bin/bash
# Waits for fastboot, RAM-boots LOS 21 recovery, saves pstore. Writes nothing to the phone's flash.
export MSYS_NO_PATHCONV=1
S=<serial>
L=$HOME/athene24/run8/firstboot
while true; do
  if timeout 5 fastboot devices 2>/dev/null | grep -q $S; then break; fi
  if timeout 5 adb devices | tr -d '\r' | grep -qE "^$S[[:space:]]+device$"; then echo "ANDROID ADB UP"; exit 0; fi
  sleep 3
done
echo "fastboot seen; reason: $(timeout 10 fastboot -s $S getvar reason 2>&1 | head -1)"
timeout 90 fastboot -s $S boot C:/Users/<you>/athene21/recovery.img >/dev/null 2>&1 || { echo "RECOVERY BOOT FAILED"; exit 1; }
ok=
for i in $(seq 1 60); do adb devices | grep -qE "$S.*recovery" && { ok=1; break; }; sleep 2; done
[ -n "$ok" ] || { echo "RECOVERY ADB NOT UP"; exit 1; }
d=$L/pstore-$(date +%H%M%S); mkdir -p "$d"
for f in $(adb -s $S shell 'ls /sys/fs/pstore' | tr -d '\r'); do
  adb -s $S shell "cat /sys/fs/pstore/$f" > "$d/$f"
done
adb -s $S shell 'dd if=/dev/block/by-name/misc bs=2048 count=1 2>/dev/null | od -A d -c' > "$d/misc.txt"
echo "CAPTURED $d: $(cd "$d" && wc -c * | tr '\n' ' ')"
