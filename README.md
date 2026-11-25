# athene port kit

<!-- badges: static shields.io images; the build badge is updated after every build -->
![LineageOS](https://img.shields.io/badge/LineageOS-24.0_(Android_17)-167C80)
![Build](https://img.shields.io/badge/build-passing_(run_17)-brightgreen)
![Last good build](https://img.shields.io/badge/last_good_build-2026--11--25-brightgreen)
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

From the LineageOS 24 on-device test report (build 2026-11-23) and the runtime tests of build
2026-11-25 run 17 (fixes up to 147). Numbers in brackets are fixes.

| ✅ Working | ❌ Not working |
|---|---|
| **Display**: 1080p 60 Hz, brightness, auto-brightness, rotation, night light, no tearing (127) | **Mobile network**: no SIM, calls, SMS or data; baseband version empty (modem firmware not loaded) |
| **Touch**: 10 points, ~170 Hz, whole screen | **Camera**: no cameras detected; the camera HAL does not load yet (139, 140 done; next: missing libfastcvopt.so) |
| **GPU**: Adreno 405, OpenGL ES 3.2, Vulkan 1.1 | **Bluetooth audio**: headphones pair but audio plays through the speaker (Bluetooth audio HAL not built yet) |
| **Wi-Fi**: scan, connect, IP, DNS, internet, reconnect after boot (128, 129, 132, 135) | **Display color daemon** (mm-pp-daemon): cannot run on Android 17, disabled (143) |
| **Bluetooth**: on/off, discovery, pairing, all classic profiles (A2DP, HFP, AVRCP, OPP, PAN, PBAP, MAP, HID) start at boot, file transfer to a PC, "Bluetooth" in the share menu (130, 133, 134, 136, 137) | **FM radio**: tester reported a problem |
| **Audio**: speaker, earpiece, all 3 mics, ringtone, alarm, notification sounds, volume | **Headset button**: not detected (headphone playback and headset mic work) |
| **Headphone jack**: playback and headset mic | **Encryption**: /data is not encrypted (3.10 kernel f2fs) |
| **Sensors**: accelerometer, gyroscope, light, front and rear proximity, step counter, Moto gestures (glance, flat, stowed) | **SELinux**: permissive |
| **Video**: hardware H.264, VP8, MPEG-4, H.263, MPEG-2; software HEVC, VP9, AV1; screen capture | **USB**: switching USB mode drops adb until reboot |
| **Storage**: internal storage, SD card (read, write, eject, remount) | **GPU stress test**: 5.5 FPS average (warning) |
| **Battery**: charging, charging while off, battery saver, CPU scaling, thermal sensors, deep sleep (146) | |
| **Buttons**: power, volume, navigation gestures; Moto Actions gestures in Settings (142) | |
| **Vibration** and **notification LED** | |
| **Alarms** (also when powered off), notifications, WebView | |
| **Widevine DRM**: L3, standard definition streaming (138) | |
| **USB**: MTP and PTP file transfer, adb | |
| **Wi-Fi hotspot** (147) | |

Not tested on 24 yet: GPS, Bluetooth calls, USB tethering, Doze.
The XT1622 has no fingerprint sensor, NFC or compass.

## Layout

```
scripts/     athene-<ver>.sh (sync + first build), athene-<ver>-rebuild.sh (rebuild),
             athene-local.sh (all numbered fixes, idempotent, gated by version)
overlay/     fixNNN.py patch scripts and the files they install
patches/     per-version patches for AOSP / LineageOS projects
kernel/      our own kernel commits (local-patches/) and the list of backports used
tools/       phone-side debugging (pc/) and build-server helpers (server/)
docs/        FIXES.md (index), CHANGELOG.md (every working build), LESSONS.md (things that cost hours)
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
