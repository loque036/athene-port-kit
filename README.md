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

### What works on LineageOS 24

Combined from the on-device test reports of every version (18.1 to 24.0, same test app each time)
and the runtime tests of build 2026-11-24 run 13 (fixes up to 135). Numbers in brackets are fixes.

| ✅ Working | ❌ Not working |
|---|---|
| **Display**: 1080p 60 Hz, brightness, auto-brightness, rotation, night light, no tearing (127) | **Mobile network**: no SIM, calls, SMS or data; modem firmware not loaded (never worked on any version) |
| **Touch**: 10 points, ~170 Hz, whole screen | **Camera**: no cameras detected; first fix (139) in the next build |
| **GPU**: Adreno 405, OpenGL ES 3.2, Vulkan 1.1 | **Widevine DRM** (streaming apps): service did not start; fixed in the next build (138) |
| **Wi-Fi**: scan, connect, IP, DNS, internet, reconnect after boot (128, 129, 132, 135) | **Deep sleep**: 0 % deep sleep, battery drains (worked on 18.1, 19.1 and 22.2) |
| **Bluetooth**: on/off, discovery, pairing, file transfer to a PC (130, 133, 134; 136, 137 in the next build) | **FM radio**: app opens but no audio and no tuning (all versions) |
| **Audio**: speaker, earpiece, all 3 mics, ringtone, alarm, notification sounds, volume | **Headset button**: not detected (headphone playback and headset mic work) |
| **Headphone jack**: playback and headset mic | **Encryption**: /data is not encrypted (3.10 kernel f2fs) |
| **Sensors**: accelerometer, gyroscope, light, front and rear proximity, step counter, Moto gestures (glance, flat, stowed) | **SELinux**: permissive |
| **Video**: hardware H.264, VP8, MPEG-4, H.263, MPEG-2; software HEVC, VP9, AV1; screen capture | **USB**: switching USB mode drops adb until reboot |
| **Storage**: internal storage, SD card (read, write, eject, remount) | **Display color daemon** (mm-pp-daemon): crash loop, missing symbol |
| **Battery**: charging, charging while off, battery saver, CPU scaling, thermal sensors | |
| **Buttons**: power, volume, navigation gestures | |
| **Vibration** and **notification LED** | |
| **Alarms** (also when powered off), notifications, WebView | |
| **USB**: MTP and PTP file transfer, adb | |

Not tested on 24 yet: GPS (no fix on 19.1, not run since), Wi-Fi hotspot (worked on 19.1),
Bluetooth audio and calls, USB tethering, Doze. The XT1622 has no fingerprint sensor, NFC or compass.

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
