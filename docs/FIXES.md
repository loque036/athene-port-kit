# Fixes (CyanogenMod)

Every change to the CyanogenMod trees for athene, numbered in the order it was found. Numbers on
this branch start at 1 and are separate from the LineageOS branch.

| # | Problem | Fix | Files |
|---|---|---|---|
| 1 | The 3.10 kernel has no `/dev/log` and `/dev/alarm`. Android 4.4 has no logd: without the log driver nothing is logged, and the alarm manager and `SystemClock` open `/dev/alarm` | `logger.c` and `alarm-dev.c` from Linux 3.10 put back, switched on in the 32-bit `athene_defconfig`. Binder needs nothing: a 32-bit kernel uses the Android 4.4 protocol by default. Not booted yet | kernel/patches/0001-log-and-alarm-drivers.patch, scripts/athene-cm11-kernel.sh |
