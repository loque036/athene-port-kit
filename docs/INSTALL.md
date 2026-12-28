# Installing LineageOS 24 on the Moto G4 (athene)

This is an **unofficial** build. It is the final LineageOS 24 build for athene: there are no
over-the-air updates. Read the whole page before you start.

## Before you start

- **Phone:** tested on the **Moto G4 XT1622**. The other athene models (Moto G4 XT1621/XT1625/
  XT1626 and the Moto G4 Plus XT1640–XT1644) use the same build but are **not tested**; the G4
  Plus fingerprint sensor in particular has never been tried.
- **Unlocked bootloader.** Motorola unlocks it through its official unlock program: run
  `fastboot oem get_unlock_data`, request a code on Motorola's bootloader unlock page, then
  `fastboot oem unlock <code>`. Unlocking wipes the phone and may void the warranty.
- **A PC** with Android platform-tools (`adb` and `fastboot`) and a USB cable.
- **Battery** above 50 %.
- **Back up** everything you want to keep. A clean install erases apps, accounts and settings.
  Internal storage (photos, downloads) is kept by the steps below, but back it up anyway.

## Files

From [SourceForge](https://sourceforge.net/projects/athene-port-kit/files/LineageOS-24.0-20261226/) (build of 2026-12-26):

| File | What it is |
|---|---|
| [`lineage-24.0-20261226-UNOFFICIAL-athene.zip`](https://sourceforge.net/projects/athene-port-kit/files/LineageOS-24.0-20261226/lineage-24.0-20261226-UNOFFICIAL-athene.zip/download) | the ROM |
| `twrp-athene-build6.img` | TWRP recovery for athene (build 4 or newer is required; [download build 6](https://github.com/loque036/android_device_motorola_athene-twrp/releases/latest), it has the USB freeze fix) |
| [`athene-gapps-fix-20261226.zip`](https://sourceforge.net/projects/athene-port-kit/files/LineageOS-24.0-20261226/athene-gapps-fix-20261226.zip/download) | only if you install Google apps (see step 6) |
| [`SHA256SUMS`](https://sourceforge.net/projects/athene-port-kit/files/LineageOS-24.0-20261226/SHA256SUMS/download) | checksums: compare them before you flash |

Google apps (optional): **MindTheGapps 17.0.0, arm64** from the MindTheGapps GitHub releases.

## Steps

1. **Copy the zips to the phone** (internal storage, for example `Download/`), or keep them on
   the PC and use `adb sideload` in step 5.

2. **Flash TWRP.** Power the phone off, then hold **Power + Volume Down** to reach the
   bootloader. On the PC:

   ```
   fastboot flash recovery twrp-athene-build6.img
   ```

   The bootloader prints `Image not signed or corrupt`: that is normal on an unlocked Moto.
   With the volume keys select **Recovery Mode** and press Power. Go straight into TWRP: the
   stock firmware can put its own recovery back if Android boots first.

3. **Optional: back up** the current system in TWRP (Backup).

4. **Wipe.** Wipe → Advanced Wipe → tick **Dalvik / ART Cache**, **Cache** and **Data**, then
   swipe. Do not tick Internal Storage (that erases your files) and do not use Format Data.
   Wiping System is not needed: the zip writes the whole system image.
   If TWRP cannot mount Data (coming from an encrypted stock install), see
   [Troubleshooting](#troubleshooting).

5. **Install the ROM.** Install → select `lineage-24.0-…-athene.zip` → swipe. The install
   screen shows the LineageOS logo, the build information and each step; it writes the system,
   oem (LineageOS product apps) and boot partitions and ends with **Done**.
   (Sideload instead: Advanced → ADB Sideload, then `adb sideload lineage-24.0-…-athene.zip`.)

6. **Optional: Google apps.** Before the first boot, in this order:
   1. Install **MindTheGapps-17.0.0-arm64-….zip**.
   2. Leave the MindTheGapps zip on the phone and install **athene-gapps-fix-….zip**. It adds
      two things MindTheGapps cannot do on this phone. First, Google's setup (sign-in, copying apps
      and data): the add-on takes it from the MindTheGapps zip, so with `adb sideload` you only get
      the LineageOS setup and sign in later. Second, Play Services: Android 17 Google apps pack it in a
      format (an EROFS APEX) this phone's 3.10 kernel cannot read; the add-on unpacks it and
      installs Play Services as a normal system app. Without it, Play Services is missing and
      apps ask you to install it.

   If you boot without Google apps first, you have to wipe Data again before adding them.

7. **Reboot → System.** The first boot takes several minutes (longer with Google apps).

## Updating to a newer build

For release builds (signed with this project's release keys; run 64 and older need the clean
install above). No wipe is needed: apps, accounts, settings and files stay.

1. In TWRP, install the new `lineage-24.0-…-athene.zip`.
2. **If you use Google apps, install MindTheGapps and then `athene-gapps-fix-….zip` again, before
   you reboot.** The update removes them from the system. The installer's own backup of Google
   apps does not run on this phone (TWRP's log says "Backup/restore is not possible.
   Incompatible ROM version: 24"): it cannot find the product partition, and it would not keep
   the unpacked Play Services either.
3. Reboot → System.

Tested from the 2026-12-23 build to the 2026-12-26 build, with Google apps installed but no Google
account signed in.

## After installing

- **USB debugging is off.** This is a release build: to turn adb on, tap Settings → About phone →
  Build number seven times, then Settings → System → Developer options → USB debugging.
- **Play Integrity:** the phone shows as "not certified" in the Play Store. That is expected for
  an unofficial build; the Play Store, sign-in and app installs work.
- **Encryption:** data is not encrypted. File-based encryption needs kernel features the 3.10
  kernel does not have.
- What works and what is known not to: see [the README](../README.md#what-works-on-lineageos-24).

## Troubleshooting

- **TWRP says "Unable to mount /data"** after coming from stock: the stock firmware encrypted
  Data. In TWRP: Wipe → Advanced Wipe → tick Data → Repair or Change File System → Change File
  System → **EXT4** → swipe. This erases all of Data, internal storage included, so the zips you
  copied are gone too: copy them again, or use ADB Sideload. This path is not tested on our phone.
- **Install fails with `E1001` or "Failed to update system image":** you are using an older TWRP.
  Flash `twrp-athene-build6.img` (step 2).
- **Google apps installed but Play Services missing:** the add-on of step 6.2 was not flashed.
  Boot into TWRP, install `athene-gapps-fix-….zip`, reboot. No wipe is needed.
- **Coming from an earlier build of this project (run 64 or older):** those were test-key
  builds. The release build is signed with different keys, so it needs the clean install above;
  installing it over an older build without wiping Data leaves apps unable to start.
