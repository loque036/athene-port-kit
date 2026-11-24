#!/bin/bash
# usage: watchboot.sh <logdir> <seconds>. Read-only: watches USB and saves logs.
export MSYS_NO_PATHCONV=1
S=<serial>; A="adb -s $S"; L=$1; max=${2:-420}
mkdir -p "$L"; t0=$(date +%s); last=; lc=; up=
while :; do
  el=$(( $(date +%s)-t0 )); [ $el -ge $max ] && { echo "WATCH_END ${el}s state=${last:-none}"; break; }
  if timeout 5 fastboot devices 2>/dev/null | grep -q $S; then st=fastboot
  else st=$(timeout 5 adb devices | tr -d '\r' | awk -v s=$S '$1==s{print $2}'); fi
  if [ "$st" = device ]; then
    [ -n "$up" ] || { up=$el; echo "${el}s: ADB UP"; timeout 10 $A shell dmesg > "$L/dmesg.txt"; }
    if [ -z "$lc" ] || ! kill -0 $lc 2>/dev/null; then timeout 900 $A logcat -b all -v threadtime >> "$L/logcat.txt" 2>/dev/null & lc=$!; fi
    st="device $(timeout 8 $A shell 'echo "boot=$(getprop sys.boot_completed) anim=$(getprop init.svc.bootanim) ss=$(pidof system_server) zyg=$(getprop init.svc.zygote) netd=$(getprop init.svc.netd)"' | tr -d '\r')"
  fi
  [ "$st" != "$last" ] && { echo "${el}s: ${st:-none}"; last=$st; }
  case "$st" in
    fastboot) [ $el -gt 15 ] && { echo FELL_TO_FASTBOOT; break; };;
    *boot=1*) echo BOOT_COMPLETED; sleep 25; break;;
  esac
  # once adb has been up 150 s without completing, the log is enough to diagnose
  [ -n "$up" ] && [ $((el-up)) -gt 150 ] && { echo "ADB_UP_NO_BOOT ${el}s"; break; }
  sleep 4
done
[ -n "$lc" ] && kill $lc 2>/dev/null
wc -c "$L"/* 2>/dev/null
