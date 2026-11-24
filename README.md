# athene port kit

<!-- badges: static shields.io images; the build badge is updated after every build -->
![LineageOS](https://img.shields.io/badge/LineageOS-24.0_(Android_17)-167C80)
![Build](https://img.shields.io/badge/build-passing_(run_13)-brightgreen)
![Last good build](https://img.shields.io/badge/last_good_build-2026--11--24-brightgreen)
![License](https://img.shields.io/badge/license-Apache_2.0-blue)

Unofficial LineageOS builds for the **Motorola Moto G4 (athene, XT1622)**, from LineageOS 17.1 up to
**LineageOS 24 (Android 17)**, on the original 2016 hardware and its 3.10 kernel.

This repository is the kit that produces them: per-version build scripts, every device and platform
fix as its own commit, the kernel patch series, and the tools used to debug the phone.
It does **not** contain Motorola's proprietary blobs or any built images.

> **Made by an AI.** The build scripts, fixes, kernel patches, tools and docs in this repository
> were written by **Claude** (Anthropic's AI model, working through Claude Code): the debugging
> and root-cause analysis too, on a build server and over adb. [@loque036](https://github.com/loque036)
> owns the project and the phone. They decided what to work on, tested every build on the real
> device and reported what was broken. Commit messages explain the reasoning behind each fix.
> Review the code before you rely on it, as you would any other unofficial ROM.

## Status

| Version | Android | Boots | Notes |
|---|---|---|---|
| 17.1 | 10 | yes | base: Moto-G4-Plus-CAF device tree |
| 18.1 | 11 | yes | |
| 19.1 | 12 | yes | |
| 20.0 | 13 | yes | |
| 21.0 | 14 | yes | compressed APEX disabled (fix 67) |
| 22.2 | 15 | yes | fsck.f2fs disabled on /data (fix 86) |
| 23.2 | 16 | yes | |
| 24.0 | 17 | yes | bug-fix phase, see below |

LineageOS 24, build 2026-11-24 run 13 (fixes up to 135):

- works: display, touch, sensors, audio (speaker, earpiece, mics), video codecs, SD card,
  charging, MTP/PTP, vibration, notification LED, blur, no tearing (127),
  Wi-Fi with IP, DNS and internet (128, 129, 132, 135), Bluetooth on + discovery (130, 133, 134)
- open: modem / "No service", camera (mm-qcamera-daemon link error), Widevine DRM
  (libprotobuf-cpp-lite missing), deep sleep, FM radio, headset button, hotspot untested,
  switching USB mode drops adb until reboot

## Layout

```
scripts/     athene-<ver>.sh (sync + first build), athene-<ver>-rebuild.sh (rebuild),
             athene-local.sh (all numbered fixes, idempotent, gated by version)
overlay/     fixNNN.py patch scripts and the files they install
patches/     per-version patches for AOSP / LineageOS projects
kernel/      our own kernel commits (local-patches/) and the list of backports used
tools/       phone-side debugging (pc/) and build-server helpers (server/)
docs/        FIXES.md (index), LESSONS.md (things that cost hours)
```

Fix numbers are global and in the order they were found. A fix is tagged with the first version
that needed it and stays active for later versions unless its version gate says otherwise.

## Building (outline)

1. Build host with Docker (see `tools/server/Dockerfile.athene`), ~100 GB swap for the A17
   Soong analysis, a few hundred GB of disk.
2. `scripts/athene-<ver>.sh` syncs the LineageOS tree with the Moto-G4-Plus-CAF device repos and
   builds; `athene-local.sh` applies the fixes; `athene-<ver>-rebuild.sh` rebuilds.
3. Flash **boot and system only**. Never flash the 23.x/24 recovery image (no device tree, does
   not boot); use a LOS 21 recovery for maintenance.

## Credits

Moto-G4-Plus-CAF (device tree, kernel), acroreiser (kernel backports), LineageOS, AOSP.

## License

Apache License 2.0, the same as LineageOS: see [LICENSE](LICENSE).

Exceptions: the kernel patches (`kernel/`, `patches/kernel-*`) modify the Linux kernel and are
GPL-2.0. Patches to other upstream projects keep the license of the project they apply to.
