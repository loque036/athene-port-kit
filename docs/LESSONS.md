# Lessons (things that cost hours)

## Flashing and data

- **Never flash the 23.x/24 `recovery.img`**: it has no device tree and will not boot.
  Flash only `boot` and `system`. For maintenance, boot a LOS 21 recovery from RAM
  (`fastboot boot recovery.img`).
- **Never use Settings -> Factory reset**: it writes a `--wipe_data` command to `misc` that no
  recovery on this device completes -> boot loop. Wipe from recovery instead.
- Check `misc` for a pending wipe command before every `fastboot boot` of a recovery.
- **Never touch the `metadata` partition**.
- `/data` is unencrypted f2fs. Format it with plain `make_f2fs -f -l data <userdata>`.
  **Not** `make_f2fs -g android`: the 3.10 kernel's f2fs only knows the `encrypt` feature and the
  phone boot-loops at the Motorola logo.
- Android 15+ `fsck.f2fs` "repairs" (corrupts) the 3.10 f2fs: keep `check` off for /data (fix 86).
- fastboot cannot erase/flash `misc` or `userdata` on this bootloader ("permission denied").

## Kernel 3.10 vs. modern Android

- Compressed APEX (capex) freezes the phone: the decompressed images are mounted via loop +
  dm-verity and every read is "beyond end of device" -> livelock (fix 67). Keep
  `OVERRIDE_PRODUCT_COMPRESSED_APEX=false`. Flat APEX on /system is fine.
- No cgroup2, no BPF ringbuf (5.8+), no bpf-based netd: several framework aborts had to be turned
  into "feature absent" paths (fixes 14, 21, 69, 125, ...).
- Serial console at 115200 makes log storms much worse; keep it off the cmdline (fix 68).

## Display (command-mode panel, HWC1 via adapter)

- Gesture-driven animations tore in a stepped/tiled pattern on the panel while
  `screenrecord` was clean. Kernel fences were correct (traced with `/sys/kernel/debug/tracing`
  mdss + kgsl + sync events); the fix was 3 framebuffer slots (fix 127).
- `debug.sf.latch_unsignaled`, disabling HW overlays and MDSS partial update were not the cause.

## HAL and VINTF on old blobs

- Prebuilt HAL binaries copied with PRODUCT_COPY_FILES don't pull in their interface libraries:
  check `readelf -d` NEEDED against what is on /vendor (fix 130).
- Pre-R prebuilt HIDL interface libs register into the exported `gBnConstructorMap`; modern
  libhidlbase must share that map or every such service aborts at registerAsService (fix 131).
- AIDL services started lazily need `interface aidl <name>/<instance>` in their init service
  (fix 129).
- Wi-Fi HAL: if `WIFI_HAL_INTERFACE_COMBINATIONS` is unset the chip offers V1 modes 0/1, but after
  the first start it reloads the driver matrix as mode 3 and the framework caches that
  (`wifi_static_chip_info`); every later start fails with INVALID_ARGS (fix 128).
- The prima driver is built into the kernel and only starts on a write of `sta` to
  `/sys/module/wlan/parameters/fwpath`; the AIDL HAL only does that in the V1 chip modes (fix 132).

## Old blobs vs. modern userspace

- The 2016 Adreno blob uses x18 as a scratch register. Preloaded in zygote, it leaves every app
  with a garbage shadow-call-stack pointer; SCS-built code (Bluetooth) then faults on
  `str x30, [x18]`. `ro.zygote.disable_gl_preload=true` (fix 133).
- The 3.10 kernel has `RT_GROUP_SCHED`: SCHED_FIFO fails with EPERM in every cpu cgroup whose
  `cpu.rt_runtime_us` is 0, which is all of them on modern init. Bluetooth aborts on that (fix 134).
- Netlink address messages from 3.10 carry no `IFA_FLAGS` (added in 3.14); the A17 parser rejected
  them, so IpClient never saw its own DHCP address and Wi-Fi stayed on "Obtaining IP address" (fix 135).
- Android 13+ starts a Bluetooth profile only if `bluetooth.profile.<name>.enabled=true`; an old device
  tree sets none, so only GATT runs: no audio, calls or file transfer (fix 136). The OPP share
  activities ship disabled and nothing enables them (fix 137).
- VNDK-29 compat libs (`libprotobuf-cpp-lite-v29.so`) can serve Android 10 era vendor blobs: patchelf the
  NEEDED entry and declare the HAL at the version the blob really serves (fix 138).
- A freed object can break an unrelated driver: SLUB merges caches of the same size, so a write through a stale USB
  request cleared the completion callback of a disk read (fix 241). For a page that stays locked with no I/O
  pending, boot with `SLUB_DEBUG` and `slub_debug=FPU slub_nomerge`; it names who freed the object.

## Build

- LOS 24 Soong analysis needs ~70 GB virtual memory: RAM + ~90 GB swap, otherwise soong_build is
  OOM-killed. Code-only rebuilds then take ~25 min; build-setting changes redo the 4-5 h analysis.
- Never `pkill -f` a pattern that also appears in your own ssh/adb command line.
- `sed -i` fails in the LOS 21 recovery (rename not supported); write via a temp file + `cat >`.

## Testing remotely

- Deep sleep cannot be measured on USB: `msm_otg` and `smbchg_wake` stay active while a cable is in,
  and system_suspend's autosuspend thread blocks reading `/sys/power/wakeup_count`. Test unplugged
  (adb over Wi-Fi).
- A Windows PC works as Bluetooth test partner: pair from the phone, confirm the code on both sides,
  receive files with `fsquirt.exe` ("Receive files"). Keep the phone screen on during pairing or the
  pairing dialog is dismissed.
