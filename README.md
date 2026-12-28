# athene port kit: CyanogenMod

<!-- badges: static shields.io images, updated after every build -->
![CyanogenMod](https://img.shields.io/badge/CyanogenMod-11_(Android_4.4)-0E9C8F)
![Status](https://img.shields.io/badge/status-build3:_GPU_driver_works-orange)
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
| CM 11 | 4.4 | yes, [build3](https://github.com/loque036/athene-port-kit/releases/tag/cm-11-20261228-build3) (2026-12-28) | early test build, see below |

### What works on CyanogenMod 11

Status of build3 (2026-12-28), checked on an XT1622. Numbers in brackets are fixes; see [docs/FIXES.md](docs/FIXES.md).

| ✅ Working | ❌ Not working |
|---|---|
| **Start**: from the phone's own storage (10, 11) | **Wi-Fi**: in the next build (24) |
| **Display**: 1080p 60 Hz, screen off and on, brightness (12, 14, 20) | **Settings → Apps**: crashes, and apps have no shared storage; fixed in the next build, with SD card support (23) |
| **GPU**: Adreno 405, OpenGL ES 3.0, smooth scrolling, see-through status and navigation bars (20, 21, 22) | **Cameras**: no driver yet, so apps find no cameras and the camera app hides itself |
| **Touch**: 10 points, ~172 Hz, whole screen (14), and the on-screen **navigation bar** (15) | **Sound** |
| **Processor**: all eight cores, with the speed settings of LineageOS (16) | **Bluetooth** |
| **Vibration** | **Mobile network**: calls, SMS and data |
| **USB**: adb (9) | **Sensors**, so no rotation or auto-brightness, and no Moto Actions |
|  | **SD card**: the phone froze and shut down once when a card was inserted while it was on. Two later tries, with the card in at startup, worked; being investigated |
|  | **Codec list**: missing, so apps that play video can crash; fixed in the next build (27) |
|  | **GPS**: no driver yet, so apps find no GPS hardware |
|  | **Clock**: shows a date in 1971 |
|  | **Security**: SELinux is permissive, /data is not encrypted, adb gives root without asking |

Not confirmed yet: boot animation (17), CyanogenMod name in Settings and setup (18), statistics off by default (19). FM radio, the flashlight and hardware video codecs have not been set up. Notification LED, USB modes and USB OTG failed in the ROM test app and are not looked into yet.

Next build: internal storage and SD card (23), Wi-Fi (24), Moto Settings with the burn-in workaround (25), the original CyanogenMod boot animation (26), codec list for apps (27).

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
             athene-cm11-wifi-files.sh (copies the Wi-Fi calibration from a LineageOS vendor tree)
patches/     changes to the CM 11 platform, one folder per project; the sync script applies them
device/      motorola/athene: the CM 11 device tree (display and GPU driver, touch, adb)
tools/       server/Dockerfile.athene-cm11 (Ubuntu 14.04, Java 7, make 3.81, Python 2.7)
docs/        FIXES.md (index of every fix, numbered from 1 on this branch)
```

## Goal: a fully working CyanogenMod 11

1. The 3.10 kernel built as 32-bit from Motorola's own 32-bit `athene_defconfig`, plus the log and
   alarm drivers (`/dev/log`, `/dev/alarm`) that Android 4.4 needs and later kernels dropped (1).
2. A minimal device tree for the first boot (2, 8, 9). SELinux is permissive for now.
3. Done after that: touch and GPU.
4. Now, one at a time: Wi-Fi, sound, Bluetooth, calls, GPS, sensors, cameras, clock. Then make it stable.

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
