# athene port kit: CyanogenMod

<!-- badges: static shields.io images, updated after every build -->
![CyanogenMod](https://img.shields.io/badge/CyanogenMod-11_(Android_4.4)-0E9C8F)
![Status](https://img.shields.io/badge/status-build23:_mobile_network-orange)
![License](https://img.shields.io/badge/license-Apache_2.0-blue)

How far back can the **Motorola Moto G4 (athene, XT1622)** go? This branch ports **CyanogenMod**
to a phone that shipped with Android 6.0.1 in 2016. The goal is a fully working **CyanogenMod 11
(Android 4.4 KitKat)**.

The LineageOS builds (17.1 to 24, Android 10 to 17) are on the
[`lineageos`](https://github.com/loque036/athene-port-kit/tree/lineageos) branch; that line is
finished. This branch shares no code with it: different build system, a 32-bit build, older HALs.

> **Made by an AI.** The build scripts, fixes and docs in this repository are written by **Claude**
> (Anthropic's AI model, working through Claude Code), the debugging and root-cause analysis too.
> [@loque036](https://github.com/loque036) owns the project and the phone, decides what to work on
> and tests every build on the real device.

## Status

| Version | Android | Boots | Notes |
|---|---|---|---|
| CM 11 | 4.4 | yes, [build23](https://github.com/loque036/athene-port-kit/releases/tag/cm-11-20270102-build23) (2027-01-02) | early test build, see below |

### What works on CyanogenMod 11

Status of build23 (2027-01-02), checked on an XT1622. What did not change since an earlier build was not tested again. Numbers in brackets are fixes; see [docs/FIXES.md](docs/FIXES.md).

| ✅ Working | ❌ Not working |
|---|---|
| **Start and restart**: in under 30 seconds from the phone's own storage (10, 11, 45), with the original CyanogenMod boot animation (17, 26) | **Mobile network**: registers on 4G and 2G and shows the operator, but 4G reception is noisy, cause not known yet (67). Calls connect; they were silent until build21, and the fix in build22 is not tested with a real call yet (68). SMS is not tested. Mobile data has a first version, IPv4 only, not tested with a network yet (69) |
| **Display**: 1080p 60 Hz, screen off and on, brightness (12, 14, 20) | **USB OTG** failed in the ROM test app; set up in build12 (53), not tested yet |
| **GPU**: Adreno 405, OpenGL ES 3.0, smooth scrolling, see-through status and navigation bars (20, 21, 22) | **Moto Actions** that need calls or Ambient display |
| **Touch**: 10 points, ~172 Hz, whole screen (14), and the on-screen **navigation bar** (15) |  |
| **Wi-Fi**: scan, connect, internet, reconnect after a restart (24, 28); the hotspot starts, but no device has joined it yet |  |
| **Storage**: internal storage and SD card (23) | **FM radio through the loudspeaker** is not set up |
| **Moto Settings** with the burn-in workaround (25) and **Moto Actions**: chop-chop for the flashlight, flip to silence (42), double twist for the camera (51) | **SD card**: works, but on build3 the phone froze and shut down once when a card was inserted while it was on. Not seen again since, also not on build4 or build5; cause unknown |
| **Cameras**: photos with the rear camera (13 MP, autofocus, flash) and the front camera (5 MP) (44, 48, 49) |  |
| **Video**: recording in 1080p, 720p and 480p with both cameras, and hardware codecs for playback (47, 55, 57) |  |
| **Processor**: all eight cores, with the speed settings of LineageOS (16) |  |
| **Software codecs** for apps (27); the crash when a codec is closed is fixed (29), the HEVC decoder fix (30) is not tested on this build yet | **Security**: /data is not encrypted, adb gives root without asking |
| **Sound**: speaker, earpiece, microphones, ringtones, volume (31) |  |
| **Headphone jack**: headphones, their microphone and button; sound moves over and back (33) |  |
| **Bluetooth**: on and off, search, pairing, music, headset buttons, file transfer, internet sharing (34, 35) |  |
| **FM radio** with headphones, which are its antenna (32, 33) |  |
| **Sensors**: rotation, automatic brightness, proximity, gyroscope, steps and Moto gestures (36) |  |
| **GPS**: tested with 8 satellites; first position after about 2 minutes from a cold start, 4 seconds from a warm one (38, 39) |  |
| **Flashlight** in the Torch app (41) |  |
| **Notification LED**: one white LED, so no colours (43) |  |
| **Vibration** |  |
| **USB**: adb (9), file transfer (MTP), camera (PTP) and tethering modes (53) |  |
| **Clock**: keeps the time while the phone is off (52) |  |
| **SIM card**: found, and the PIN is asked for 13 seconds after the start (58 to 61, 63 to 65) |  |
| **SELinux**: enforcing, with the rules of Android 4.4 (54, 56) |  |

Not tested yet: orbit data after a reset of the GPS (40), and tap sounds while a Bluetooth headset is connected (37).

Not confirmed yet: CyanogenMod name in Settings and setup (18), statistics off by default (19), Wi-Fi Direct, and call sound over Bluetooth.

## Why it is hard

- **No blobs for this version.** Motorola never shipped KitKat for athene: its
  proprietary files start at Marshmallow and expect a newer Android. Other Snapdragon 615/617
  phones shipped with 4.4, so drivers of that era exist for this GPU family.
- **32-bit only on KitKat.** Android 4.4 has no 64-bit support. Motorola's own firmware for the G4
  was 32-bit too, so the kernel can be built the same way.
- **Old platform code.** CM 11's Qualcomm display HAL knows the msm8974/8226 generation, not the
  msm8952; audio and media need the same kind of bring-up.

## Layout

```
kernel/      patches/: our changes on top of Moto-G4-Plus-CAF's 3.10 kernel (branch main)
scripts/     athene-cm11-sync.sh (source sync), athene-cm11-kernel.sh (32-bit kernel),
             athene-cm11-build.sh (boot.img and system.img), athene-cm11-repack.sh (boot.img only),
             athene-cm11-gpu-driver.sh (fetches the closed Adreno driver into the synced tree),
             athene-cm11-radio-files.sh (fetches the closed radio files into the synced tree),
             athene-cm11-wifi-files.sh (copies the Wi-Fi calibration from a LineageOS vendor tree),
             athene-cm11-camera-files.sh (takes the closed camera files from the stock Android 8.1 image)
patches/     changes to the CM 11 platform, one folder per project; the sync script applies them
device/      motorola/athene: the CM 11 device tree (display and GPU driver, touch, adb)
tools/       server/Dockerfile.athene-cm11 (Ubuntu 14.04, Java 7, make 3.81, Python 2.7)
docs/        FIXES.md (index of every fix, numbered from 1 on this branch)
```

## Goal: a fully working CyanogenMod 11

1. The 3.10 kernel built as 32-bit from Motorola's own 32-bit `athene_defconfig`, plus the log and
   alarm drivers (`/dev/log`, `/dev/alarm`) that Android 4.4 needs and later kernels dropped (1).
2. A minimal device tree for the first boot (2, 8, 9). SELinux was permissive until build13 (54).
3. Done after that: touch, GPU, storage, Wi-Fi and sound.
4. One at a time: sensors, GPS, cameras, video and clock (done). Now calls, SMS and mobile data.

## Building (so far)

```
docker build -t rom-build:athene-cm11 -f tools/server/Dockerfile.athene-cm11 tools/server
```

The tree is synced with `scripts/athene-cm11-sync.sh` in a container with a current `repo`
(LineageOS keeps the old `cm-11.0` branches); building needs the Ubuntu 14.04 image above, because
KitKat does not build on current hosts.

## Credits

CyanogenMod and LineageOS (archived cm-11.0 sources), AOSP, Moto-G4-Plus-CAF (athene device tree,
vendor and kernel).

## License

Apache License 2.0: see [LICENSE](LICENSE).
