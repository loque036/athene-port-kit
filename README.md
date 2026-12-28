# athene port kit

<!-- badges: static shields.io images; the build badge is updated after every build -->
![LineageOS](https://img.shields.io/badge/LineageOS-24.0_(Android_17)-167C80)
![Build](https://img.shields.io/badge/build-passing_(run_68)-brightgreen)
![Last good build](https://img.shields.io/badge/last_good_build-2026--12--26-brightgreen)
![SELinux](https://img.shields.io/badge/SELinux-enforcing-brightgreen)
![License](https://img.shields.io/badge/license-Apache_2.0-blue)

Unofficial LineageOS builds for the **Motorola Moto G4 (athene, XT1622)**, from LineageOS 17.1 up to
**LineageOS 24 (Android 17)**, on the original 2016 hardware and its 3.10 kernel.

**64-bit.** Every version here (17.1 to 24) is an arm64 build: a 64-bit kernel and a 64-bit Android
(`arm64-v8a`, `zygote64_32`) that still runs 32-bit code (`armeabi-v7a`). Motorola's stock firmware for
this phone is 32-bit only. The 32-bit side stays because many of the old Qualcomm and Motorola
vendor binaries (camera daemon, parts of audio) only exist as 32-bit, and some apps only ship
32-bit code.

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
| 24.0 | 17 | yes | run 68 (update install with GApps tested; clean install tested on run 64), see below |

**CyanogenMod** (CM 11 = Android 4.4, then CM 12.1 = Android 5.1) is on the [`cyanogenmod`](https://github.com/loque036/athene-port-kit/tree/cyanogenmod) branch: how far back this phone can go.

### What works on LineageOS 24

Status of the 2026-12-26 release (run 68). Each item was tested on the phone, on this build or an earlier one. The release kernel no longer has the debug settings that rebooted the phone on a stuck task (240, run 68). Numbers in brackets are fixes; see [docs/CHANGELOG.md](docs/CHANGELOG.md) for every build.

| ✅ Working | ❌ Not working |
|---|---|
| **Display**: 1080p 60 Hz, brightness, auto-brightness, rotation, night light, no tearing (127), Qualcomm color calibration daemon (207, 210) |  |
| **Touch**: 10 points, ~170 Hz, whole screen | **Encryption**: /data is not encrypted (3.10 kernel f2fs) |
| **GPU**: Adreno 405, OpenGL ES 3.2, Vulkan 1.1 | **GPU stress test**: 5.5 FPS average (warning) |
| **Cameras** (153, 170, 172, 175, 178, 188, 212, 230, 231): rear and front, preview, photos at 4160x3120, flash (in apps using the older camera interface, such as Moto Camera, the flashlight lights the scene for flash photos, because the real flash pulse misses the picture: 212; in the LineageOS camera and other apps using the newer interface the same since run 62 (230), focused in the flashlight's light since run 63 (231)), face detection (188), switching between photo and video without a stall, closing after a photo. No RAW capture: the camera daemon crashes on it, so RAW is not offered (173, 176) |  |
| **Reboot and shutdown**: shutdown in about 5 s instead of a minute (205) |  |
| **Video recording** (166, 167, 177, 215): 480p, 720p and 1080p on both cameras; no 4K, the video encoder stops at 1080p |  |
| **Flashlight tile** (168, 186) |  |
| **Wi-Fi**: scan, connect, IP, DNS, internet, reconnect after boot (128, 129, 132, 135); no longer sometimes missing after boot together with Bluetooth and the cameras (187) |  |
| **Wi-Fi hotspot**: clients connect and get internet (147, 163) |  |
| **SELinux enforcing** (184): own device policy with labels and domains (157, 181, 182, 183, 185, 186, 189, 191, 193, 194, 206, 210); fallback: flash a permissive boot image made with `tools/pc/boot-permissive.sh` |  |
| **Bluetooth**: on/off, discovery, pairing, all classic profiles (A2DP, HFP, AVRCP, OPP, PAN, PBAP, MAP, HID), file transfer, phone calls through a headset with its mic (wideband speech) (130, 133, 134, 136, 137) |  |
| **Bluetooth audio**: headphones and speakers, aptX, equalizer, headphone buttons (148) |  |
| **Audio**: speaker, earpiece, all 3 mics, ringtone, alarm, notification sounds, volume |  |
| **Headphone jack**: playback, headset mic and play/pause button |  |
| **FM radio** (190, 191): tuning, station search, RDS station text, sound through wired headphones (they are the antenna) |  |
| **GPS** (192, 193, 194): outdoor fixes within seconds, about 3 m accuracy, GPS and GLONASS satellites; works without a SIM |  |
| **Mobile network** (192 to 202): both SIM slots (dual SIM): carrier, signal, LTE, mobile data, SMS sent from each SIM, incoming and outgoing calls on both SIMs, baseband version, IMEI |  |
| **Sensors**: accelerometer, gyroscope, light, front and rear proximity, step counter, Moto gestures (glance, flat, stowed) |  |
| **Hardware video codecs**: H.264, VP8, MPEG-4, H.263, MPEG-2; software HEVC, VP9, AV1; video playback in the gallery (169); screen capture |  |
| **Storage**: internal storage, SD card (read, write, eject, remount); no more full freezes under memory pressure (eMMC command queueing off, 174) |  |
| **Battery**: charging, charging while off, battery saver, CPU scaling, thermal sensors, correct current readings (155) |  |
| **Sleep**: deep sleep (146), deep Doze (161); 2 h of Doze screen off used no measurable battery (165) |  |
| **Buttons**: power, volume, navigation gestures |  |
| **Vibration** and **notification LED** |  |
| **Alarms** (also when powered off), notifications, WebView (185) |  |
| **Widevine DRM**: L3, standard definition streaming (138); ClearKey |  |
| **USB**: MTP and PTP file transfer, adb, `adb install` (179, 211), switching modes without losing adb (164), USB tethering (mobile data to a PC) | **Freezes while connected to a PC** (file transfer or adb), sometimes with a reboot, in builds up to run 67. Cause found and fixed in the kernel (241), from run 68 |

Everything in the list above has been tested on 24.
The XT1622 has no fingerprint sensor (162), NFC, compass (154) or TV tuner; the Digital TV app for the Brazilian models (208) and two Motorola Settings plug-ins that cannot run without the Motorola Settings app (209) are no longer installed.

### Extra features

Things this ROM adds on top of LineageOS, beyond making the hardware work:

| Feature | Where | Fix |
|---|---|---|
| **Blur effects switch**: turn off the blur behind the notification shade for a smoother shade on this GPU | Moto Settings > Display | 158 |
| **Pixel-style dark shade**: dark top behind the quick settings and a lighter notification card, following the wallpaper colors; kept after the screen turns off and on | Notification shade | 145, 160 |
| **Moto Actions gestures** (camera twist, chop-chop torch: 214, hand wave, flip to mute, lift to silence) in the current Settings style | Settings > System > Gestures | 142, 214 |
| **More free space on /system** (about 480 MB): /product lives on the unused Motorola `oem` partition | Flashing | 159 |
| **Torch strength slider**: the flashlight tile opens a brightness slider with 10 steps (20 to 200 mA, default 100 mA as before), like recent Pixels; the brightness changes smoothly while sliding (tested) | Quick settings > Flashlight | 171, 216, 217 |
| **Moto Camera**: Motorola's own camera app from the stock firmware, next to the LineageOS camera. Tested: photos with flash on, off and auto, timer, front camera in every mode, panorama (saves; it refuses to save when the pan drifts too far up or down), manual focus and exposure, Motorola shutter and video sounds, video in 16:9 (1080p, 720p) and 480p with pause/resume, flashlight and photos while recording, camera gestures. Flash auto skipped the flash once in a first session on run 60; not reproducible since (also not after a reboot). Since run 62: recording starts about a second faster and white balance presets work (tested); panorama ends with the Motorola tone and is stitched from 1280x960 frames instead of 640x480 (tested) | App drawer > Camera (the second one) | 212, 213, 215, 218, 219, 220, 221, 222, 223, 224, 225, 226, 227, 228, 229 |

## Layout

```
scripts/     athene-<ver>.sh (sync + first build), athene-<ver>-rebuild.sh (rebuild),
             athene-local.sh (all numbered fixes, idempotent, gated by version)
overlay/     fixNNN.py patch scripts and the files they install
patches/     per-version patches for AOSP / LineageOS projects
kernel/      our own kernel commits (local-patches/) and the list of backports used
tools/       phone-side debugging (pc/) and build-server helpers (server/)
docs/        INSTALL.md, BUILDING.md, FIXES.md (index), CHANGELOG.md (every working build),
             LESSONS.md (things that cost hours)
```

Fix numbers are global and in the order they were found. A fix is tagged with the first version
that needed it and stays active for later versions unless its version gate says otherwise.

## Installing

**Download:** [LineageOS 24.0, 2026-12-26](https://sourceforge.net/projects/athene-port-kit/files/LineageOS-24.0-20261226/) on SourceForge (ROM, Google apps add-on, TWRP, checksums).

**[docs/INSTALL.md](docs/INSTALL.md)**: unlock, flash TWRP, wipe, install the ROM zip, optional
Google apps (MindTheGapps 17.0.0 arm64 followed by the `athene-gapps-fix` add-on, 233/234/239),
troubleshooting. Use [TWRP for athene](https://github.com/loque036/android_device_motorola_athene-twrp/releases/latest) build 6; never flash the LineageOS
recovery image of 23.x/24 (no device tree, does not boot).

## Building

**[docs/BUILDING.md](docs/BUILDING.md)**: build host, Docker image, source sync with the local
manifest, the kernel (prebuilt, source in the release), release keys, test and release builds.
In short: `athene-local.sh` applies the fixes, `athene-24.0-rebuild.sh` makes a test build
(userdebug, test keys) and `athene-24.0-release.sh` the signed release build (235-238).

## Credits

Moto-G4-Plus-CAF (device tree, kernel), acroreiser (kernel backports), LineageOS, AOSP.

## License

Apache License 2.0, the same as LineageOS: see [LICENSE](LICENSE).

Exceptions: the kernel patches (`kernel/`, `patches/kernel-*`) modify the Linux kernel and are
GPL-2.0. Patches to other upstream projects keep the license of the project they apply to.
