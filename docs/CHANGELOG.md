# Changelog

Every build that booted on the phone (Moto G4 XT1622), newest first. Builds that failed to
compile or did not boot are left out, except where they explain a gap. Numbers in brackets are
fixes: see [FIXES.md](FIXES.md) or `git log --grep='^fix N:'`. "Run N" is the build server's
counter for that LineageOS version.

Flash **boot and system only** on every LineageOS 23.2 and 24 build (from 24 run 19 also
**product**, which goes to the `oem` partition; the zip does all three): their recovery image
has no device tree and does not boot.

## LineageOS 24 (Android 17)

### 2026-12-26, run 68: the LineageOS 24 release (fixes up to 241)

- Flashlight (171): the flashlight tile has a brightness slider now, like recent Pixels: 10 steps from 20 to 200 mA, starting at the same 100 mA as before. The slider and all 10 levels reach the flash driver, but the brightness did not visibly change. All 10 positions work and change the brightness now (tested), but the light blinked off and on at every step while sliding. The next build (run 57) changed the level without switching the light off: no more blinking, but the brightness stopped changing. Fix 217 now handles the change in the flash driver itself. Tested: the brightness changes at every step, without blinking.
- USB (211): `adb install` from a computer failed again since SELinux was switched to enforcing; it works again. Tested.
- Camera (212): in camera apps that use the older camera interface, such as Moto Camera, flash photos came out without flash: the flash lit up for metering and went off before the picture was taken. The camera no longer closes after a flash photo, but the flash still went off just before the picture. The next build lights flash photos in these apps with the flashlight instead: it comes on, the exposure adjusts for a moment, and the picture is taken while it is on. In the first test the camera still fired its own flash and hung (Moto Camera measures the flash while focusing); the torch now also lights the focusing step, so the camera never starts its own flash measurement. Tested: flash photos in Moto Camera are saved and lit, several in a row, without the camera hanging.
- Moto Camera (213): Motorola's own camera app from the stock firmware is built in now, next to the LineageOS camera. It crashed on start because it looks for an SD card in a folder apps can no longer list; that is fixed, and the "isn't compatible with the latest version of Android" warning is gone. Tested as a built-in app: it starts and takes photos (flash photos: see 212).
- Gestures (214): the chop-chop gesture vibrated but no longer turned the flashlight on (Moto Actions crashed: it switched the flash LED directly, which only the camera service may do now). It now uses the same flashlight switch as the quick settings tile. Not tested yet.
- Video (215): recording sometimes stayed at 0:00 and the camera app had to be closed from the recent apps: loading the video chip's firmware timed out after a minute. The system now loads that firmware directly, without the step that timed out. Tested: recording starts at once and the video is saved.
- Haptics (216): the flashlight slider and the other quick settings sliders buzzed at every step. That vibration is meant to be a faint texture, which this phone's vibrator cannot play softly, so it is left out now; the single tick at each end of a slider stays. Tested: no buzz while sliding.
- Flashlight (217): the flashlight brightness slider changes the brightness again, without the blinking. The flash chip only takes a new brightness when it is switched on, so the kernel now re-triggers it for a fraction of a millisecond on each step (kernel patch 0016). Tested.
- Moto Camera (218): photos only saved if the first photo after opening the app was taken with flash on auto; otherwise the app showed a camera error and closed. The camera asked the hardware for the preview and a copy of it together with the photo, and the camera chip never hands those back for a photo, so the camera timed out. Photos now go to the photo output only, like in newer camera apps. Not tested yet.
- Moto Camera (219): with flash on auto in the dark, the flashlight came on while focusing, went off, and the photo was taken without it. The camera now remembers that focusing needed the light and lights the photo too, the same way as with flash on. Not tested yet.
- Moto Camera (220): switching to the front camera froze the app in photo, video and panorama mode. When the app swapped cameras, the camera service mixed up the new camera's preview with the old one and never started it (a value in Android's camera service was left uninitialized). Not tested yet.
- Moto Camera (221): the video resolution list had three sizes the phone cannot record (2448p, 1836p and 1944p, which are photo sizes), and recording at them failed with a misleading "microphone is being used by another app" message. The phone's media settings claimed an H.265 video encoder up to 4K that this chip does not have; that entry is off now, so the list stops at 1080p. Not tested yet.
- Moto Camera (222): in manual mode, the focus dial and the white balance presets changed nothing (exposure compensation did work). Android's camera service did not know Qualcomm's manual focus setting and rejected it, and the white balance was overridden because face detection put the camera into a face priority mode that forces automatic white balance. Manual focus (macro to infinity) and the white balance presets work now. ISO and shutter speed are still not offered. Not tested yet.
- Camera sounds (223): the shutter, focus and video start/stop sounds are Motorola's own from the stock firmware again, in every camera app (the shutter sound is also the screenshot sound, as on stock). Not tested yet.
- Moto Camera (224): pausing a video worked, but it could never be resumed: the app waits for its pause sound to finish playing, and that sound file was not where the app (made for Android 8) looks for it. The file is there now. The app also plays the same sound for stopping a video again, like on stock, instead of the different stop sound you heard. Tested: pause and resume work.
- Moto Camera (225): the video list had two 1080p modes, one of them 1440x1080 (4:3), and a 4:3 960p mode. Video is now 16:9 at 1080p and 720p; 480p stays 4:3 (640x480) because the camera has no wide output below 720p. 60 fps is not possible: the camera stops at 30 fps. Tested. If Moto Camera crashes when switching to video after updating, clear its storage once (Settings > Apps > Camera > Storage): it still has the removed 1440x1080 mode saved.
- Moto Camera (226): after tapping record, the phone took about two seconds before recording started. Most of that was a one-second safety wait in this ROM's camera workaround from fix 175 (it unsticks the camera when an app switches modes); it now reacts after 0.4 s, which makes recording start about a second faster. The half second the app waits for its start sound stays, as on stock. Tested on run 62.
- Moto Camera (227): the white balance presets in manual mode (incandescent, fluorescent, daylight, cloudy) still did nothing. Android quietly uses a "face priority" scene as the default, and Motorola's camera driver lets that scene force automatic white balance. The default scene no longer counts as a scene the app chose, so presets reach the camera. Tested on run 62.
- Moto Camera (228): a panorama now ends with the same Motorola tone it starts with, like video recording does, instead of Android's video stop sound. Only Moto Camera is affected. Tested on run 62.
- Moto Camera (229): panoramas are now stitched from 1280x960 frames instead of 640x480, twice the resolution in each direction. Motorola's app only allowed the small frames on phones with less than 2 GB of RAM; the G4 reports 1.89 GB. Tested on run 62.
- LineageOS camera (230): flash photos with flash on and flash auto now light the scene. Like Moto Camera since fix 212, the flash photo is lit by the flashlight, because Motorola's camera driver fires its real flash too late for the photo. Tested on run 62: the flash fires, but the photos were out of focus (fixed in 231).
- LineageOS camera (231): flash photos were out of focus. The camera focused in the dark right before the flashlight came on. It now waits until the flashlight lights the scene, then focuses, and keeps that focus for the photo. Tested on run 63.
- Installing (232): the zip now shows what it is installing while it runs in the recovery: the LineageOS logo, the LineageOS and Android versions, the security patch level, the build date and the source link, then what it writes, a line for each step, and a Done message that reminds you to install GApps before the first boot. Not tested yet.
- GApps (233): Google apps (MindTheGapps) did not fit: the partition they install to was almost full. The web view moved to the bigger system partition, which leaves about 415 MB for Google apps. Needs TWRP build 4 or newer, which can find that partition (older TWRP builds copied Play Services and the Play Store nowhere, and only Google Services Framework ended up installed). Tested on run 64: the Google apps now install, except Play Services (see 234).
- Google setup (239): after installing Google apps, the first start only showed the LineageOS setup, without the Google sign-in and "copy apps and data" steps, because the GApps installer leaves those apps out on this phone. The GApps add-on now adds them from the MindTheGapps zip. Tested on run 66 up to the Google services page (offline), and it starts on run 67; sign-in during setup not tested yet.
- GApps (234): Play Services did not start after installing MindTheGapps, and apps asked to install it. Android 17 GApps pack Play Services in a format this phone's old kernel cannot read. A small add-on zip, flashed right after the GApps zip, unpacks it in the recovery and installs it as a normal app. Tested on run 64: Google sign-in and the Play Store work.
- Release build (235): the final build is a real release build: signed with private keys instead of the public test keys every Android developer has, no debugging enabled (USB debugging is off until you turn it on in Developer options), and no details of the build machine inside. It needs a clean install over the earlier test builds of this project. Tested: set up from scratch on run 66, update without a wipe on run 68.
- Release build SELinux check (236): the old Qualcomm SELinux rules break the build-time checks that only user builds run; these checks are now skipped, as they always were in test builds. The phone still runs SELinux enforcing. Tested on run 66.
- Release signing (237): the signing tool expected a setting that only phones with verified boot have; the sign script now provides it. Tested on run 66.
- Release build SELinux rules (238): some rules the camera, display and modem parts need existed only in debug builds, so the first release build blocked the camera service from its own settings. They are now in every build. Tested on run 67: the blocked camera accesses are gone (855 to 0), rear and front photos, flash and 1080p video work, also Moto Camera.
- Kernel (240): removed leftover debug settings from the LineageOS 21 freeze hunt. They rebooted the phone when a task was stuck for 30 seconds or a processor core stopped responding. The phone's hardware watchdog is still on. In run 68.
- Freezes with a PC connected (241): the phone could freeze, and sometimes reboot, while connected to a PC for file transfer or adb, for example when changing the display size. The USB driver wrote to memory it had already given back; if storage was using that memory by then, a read never finished and everything waiting for it hung. Fixed in the kernel. Tested with adb and file transfer under load: no freeze, while the old kernel failed within a minute in the same test. In run 68, which has not crashed in two days on the phone since.
- Reboot (205): every reboot or shutdown took about a minute longer than needed, because the speaker driver kept waiting for optional tuning files that do not exist on this phone. It now gives up at the first missing file. Tested.
- Mobile network (206): SELinux blocked some of the radio service's own settings and its lookup of the motion sensors it uses to lower transmit power when the phone is held against the body (SAR). Allowed now. Tested without a SIM; the SIM test is still to come.
- Display (207): the Qualcomm display color daemon (factory color calibration and content-adaptive backlight) runs again; it was switched off in fix 143 because it needed a power manager function Android 17 no longer has, which a small compatibility library now provides. Tested.
- Display (210): SELinux let the color daemon run but blocked the memory it uses for its display buffers. Allowed now. Tested.
- Apps (208): the Digital TV app is gone. It is for the TV tuner of the Brazilian Moto G4 models, which the XT1622 does not have, so it only said "not supported on this device", could not be uninstalled and crashed. Tested.
- Apps (209): a Motorola settings plug-in crashed twice at every boot. It and its carrier counterpart only work inside the stock Motorola Settings app, which this ROM does not have, so both are gone. Tested.

### 2026-12-08, run 44 (fixes up to 204)

- Same as run 43 otherwise: mobile network in both SIM slots (195 to 202).
- Launcher (203): the home screen app (Trebuchet) crashed in the recent-apps screen when browser tabs were open: it could not open the tab icons other apps send it, a side effect of fix 144 on this old kernel. Icons are now shared in a form the kernel allows. Tested in run 44: no crash scrolling through recent apps with browser tabs.
- DM Config Update (204): a Verizon (US carrier) setup app in the Motorola files crashed at every boot; it uses a phone function Android removed years ago and has no use outside Verizon, so it is no longer installed. Tested in run 44: gone, no app crashes at boot.

### 2026-12-07, run 43 (fixes up to 202)

- Tested in run 43 with SIMs: mobile network works in both SIM slots: carrier, signal, LTE, mobile data, SMS sent from each SIM, incoming and outgoing calls on both SIMs, baseband version and IMEI.
- Known issues: the launcher (Trebuchet) sometimes crashes in the recent-apps screen while loading an app icon; DM Config Update (a Verizon app in the Motorola files) crashes at boot, harmless. Same as run 35 otherwise.
- Mobile network (195): Android 17 refused the radio interface of this phone (it was too old), so there was no SIM, baseband version or IMEI even with the modem running. A LineageOS adapter now presents it in the newer form Android 17 accepts.
- Mobile network (196): the radio service never loaded the Qualcomm radio library, because the device still used an old setting name. Without it the phone app restarted every few seconds in the background.
- Mobile network (197): the Qualcomm radio library needs an older version of a data library (protobuf) than Android 17 ships; the version it was built for is now installed next to the new one.
- Mobile network (198, 199): the Qualcomm radio library used a text function Android removed years ago; a LineageOS compatibility library now provides it (199: the first way of loading it, 198, does not exist anymore in LineageOS 24).
- Mobile network (200): the Qualcomm radio service now starts, but registers itself a second time a moment later and pushed the Android 17 adapter (195) out; the adapter now notices and restarts on top of it.
- Mobile network (201): the phone did not know it is a dual-SIM model (the setting is made at boot and silently failed), so an inserted SIM was seen but never switched on: greyed out in Settings, no signal.
- Mobile network (202): the Qualcomm radio service accidentally ran twice for each SIM slot (a Motorola helper it starts was blocked, and the copy made for it carried on as a second radio service). SIM 2 did not work, and the phone retried it hundreds of times a second, which made it laggy and mobile data unreliable. Tested in run 43: one radio service per slot, no more lag.

### 2026-12-06, run 35 (fixes up to 194)

Tested on the build: boots enforcing; the modem boots and stays up (no restarts); the owner ran all GPS tests of a device test app outdoors: position within seconds, about 3 m accuracy, GPS and GLONASS satellites, no SIM in the phone. Cameras still open normally. Runs 33 and 34 were test builds: on 33 the modem booted but restarted in a loop, which led to 193; on 34 the partition fix was refused by SELinux, which led to 194.

- Modem (192, 193, 194): the modem chip was never switched on, so there was no baseband, IMEI, mobile network or GPS. The part that switches it on crashed on Android 17 (an old Qualcomm library); it is replaced with an open-source version. The modem then restarted in a loop because SELinux blocked it from reading its carrier settings partition; that partition now gets its own label and the modem's storage service may read it.
- GPS (192, 193, 194): works. Its main configuration files were also never installed (193).
- Not working yet: mobile network. Android 17 no longer accepts this phone's old radio interface (RIL), so the baseband version and IMEI stay empty; that is the next step.

### 2026-12-05, run 32 (fixes up to 191)

Tested on the build: boots enforcing; the FM radio powers up, tunes and receives RDS text, and the owner listened with headphones: sound, volume and changing stations all work. The SELinux denials from 189 and 191 are gone (left: two modem items, for the modem work). Run 31 (fixes up to 190) was a test build: FM did not power up there, which led to 191.

- SELinux cleanup (189): the last denials of the enforcing boot are fixed (modem file server, Wi-Fi, the Qualcomm power-off alarm and telephony apps). A safety setting for formatting /data (fix 64) was being ignored since SELinux became enforcing, so a factory reset could have made /data unreadable for this kernel; it is applied again. Some debug settings that would have weakened adb security were removed (they were already blocked).
- FM radio (190, 191): the FM Radio app used code for a different chip and never found the radio, Android blocked the step that switches the radio on, and Android never let the app reach the FM audio input. All fixed: FM radio works, with headphones plugged in as the antenna.
- SELinux (191): two more denials from the boot fixed (audio DSP firmware, power-off alarm app).

### 2026-12-04, run 30 (fixes up to 188)

Tested on the build: boots enforcing, both cameras, Wi-Fi and Bluetooth on. The face module now allocates its frame buffers and processes the preview frames (no frame dropped); the owner checked face detection on both cameras in the ROM test app and it finds faces. Also checked with the face detection settings back at their defaults.

- Face detection works (188): camera apps never got face boxes because Qualcomm's face detection code threw away every camera frame (it marked them to be copied into buffers it never allocated). Fixed with a 2-byte patch to that library.

### 2026-12-04, run 29 (fixes up to 187)

Tested on the build: boots enforcing in about 83 s; the kernel command line has the firmware path from 187 and no Wi-Fi/Bluetooth firmware went through the slow path; both cameras listed, Wi-Fi and Bluetooth on; the ROM test app's Wi-Fi, Bluetooth and camera auto tests pass. The full auto test run and the camera tests were done on run 28 (same as run 29 without 187): 238 tests, no new failures (the open ones are the modem, SIM, GPS, FM radio and encryption). Known: once in a while (seen in runs 25 and 29) the camera daemon times out a few seconds into the first boot while the system is still busy, and restarts by itself; the cameras work afterwards. Runs 27 and 28 were overnight test builds and were not released.

- SELinux enforcing (184): the phone now boots with SELinux enforcing, the normal Android security mode. The last rules (camera HAL, Wi-Fi HAL) come from a test where run 26 was switched to enforcing and used normally. If something breaks, `tools/pc/boot-permissive.sh boot.img` makes a permissive copy of the boot image: `fastboot boot` it to try once, or `fastboot flash boot` it to keep it. (`adb shell setenforce 0` does not work once enforcing: the shell is not allowed to change the mode.)
- Fix for SELinux enforcing (185): opening web content in an app (WebView) could restart the whole system under enforcing. Fixed.
- Fix for SELinux enforcing (186): the flashlight (quick settings tile and apps) did not turn on. Fixed.
- Fix (187): some boots ended with Wi-Fi off, Bluetooth crashing in a loop and no cameras, after a 60 s stall while the Wi-Fi/Bluetooth chip firmware loaded. The kernel now loads that firmware itself. Fixed.

### 2026-12-03, run 26 (fixes up to 183)

Tested on the build: the owner used the phone normally and found nothing broken. Checked after flashing: boots in about 90 s, still permissive, SELinux denials down from 223 (run 24 with the audit kernel) to 10 (harmless duplicate property sets at boot, a lookup for a display service this phone does not have, and the debug-only dmesg setting the platform blocks on purpose); all 22 sensors running, both cameras listed, Wi-Fi on, no crash at boot. Run 25 (fixes up to 182) was only a checkpoint and was not released.

- The kernel now reports SELinux denials (181). Groundwork for SELinux enforcing: until now the kernel was built without audit support, so most problems were invisible. New kernel.
- SELinux step 2 (182): the phone now has its own SELinux policy. Hardware files, devices and settings get proper labels, and the sensor hub and the Motorola display panel service run in their own domains. Still permissive: nothing should change for you, but most of the denials logged since 181 should be gone.
- SELinux step 3 (183): rules and labels for the denials left after 182 (camera, DRM, display calibration, Wi-Fi, scheduler tuning, the perf service). Still permissive; enforcing comes after an on-device test.

### 2026-12-03, run 24 (fixes up to 180)

Tested on the build: `adb install` without `--no-streaming` installs ("Performing Streamed Install", Success), the boot logger no longer starts, the patched camera library is in place and the back camera records at 480p, 720p and 1080p with no camera crash. The camera daemon did not abort on this first boot after flashing either.

- A debug logger from the early bring-up no longer runs on every boot (180). It wrote all system logs to internal storage the whole time the phone was on, which costs battery and wears the storage for nothing. It can still be switched on for debugging (`setprop persist.athene.bootlog 1`).
- `adb install` works without `--no-streaming` (179). Installing an app over adb failed with "splice failed: EINVAL": Android copies the app from adb's connection with a kernel shortcut that this phone's older kernel does not support for that kind of connection, and there was no fallback. It now copies it the normal way.
- Fixed a rare camera crash when an app opens a camera (178). The camera service sometimes crashed as a new camera session started, for example when the ROM test app opened the back camera right after the flash test; apps saw a short camera error and had to reopen it. Qualcomm's autofocus code checked a message after handing it to another thread, which may already have freed it; Android 7 kept freed memory around, Android 17 gives it back at once. It now checks the message before handing it over. Tested by patching the running phone: repeated camera open, reopen and video tests, no crash.

### 2026-12-03, run 23 (fixes up to 177)

Tested on the build: boots in about 80 s, the kernel reports eMMC command queueing off (174), neither camera offers RAW (173, 176), the ROM test app records video at 480p, 720p and 1080p on both cameras (175, 177) with no camera crash. Known issue (also on run 22): the camera daemon aborts once about 15 s after boot because the kernel sensor probe is still running; it restarts by itself and the cameras work.

- The camera no longer crashes after taking a photo (170). Each time the camera closed after a photo, the camera service crashed and restarted, which made apps that opened the camera right after wait or fail (the ROM test app hung, and the system showed "isn't responding"). A library used by the JPEG encoder was unloaded while a camera thread still needed it; it now stays loaded. Tested by patching the running phone: photo, close, no crash.
- The camera no longer crashes when switching modes (172). Going from photo to video and between the front and back cameras crashed the camera service, because each mode unloaded the previous mode's tuning data while autofocus still used it. All tuning data now stays loaded (3.3 MB). Tested by patching the running phone: repeated switches in Aperture and the ROM test app's camera tests, no crash.
- The front camera no longer offers RAW photos (173). Asking for a RAW photo from the front camera crashed the camera service and closed every open camera, because the front sensor has no working RAW mode even though the camera driver advertised one. The front camera now reports no RAW support, so apps don't ask for it; the back camera keeps RAW. Tested by patching the running phone: the front camera no longer lists RAW, front and back photos work.
- Fixed random freezes where the screen stopped responding but the phone was still running (174). The kernel sometimes lost track of a read from internal storage when memory was tight, and everything waiting on that file (including the touch input) hung for good. The cause was the storage chip's command queueing, which is now turned off. New kernel. Tested: the freeze came back in about 25 minutes of camera use with memory pressure; with queueing off, 22 minutes of the same test ran without a freeze. Storage may be a little slower with many reads and writes at once.
- Fixed back camera video recording and mode switches in apps that use the standard Android camera API (175). When an app stopped the preview to start a video or RAW session, the camera driver held on to the last preview frame, so Android waited 5 seconds and then gave up with a camera error. The camera wrapper now notices a stuck frame after 1 second and cancels it (never a photo or RAW capture in progress). Tested by patching the running phone: the ROM test app records back camera video at 480p, 720p and 1080p, which failed before; switching takes about 1 second longer than in Aperture.
- The back camera no longer offers RAW photos either (176). Like the front camera (173), asking it for a RAW photo stopped the sensor after two frames and crashed the camera service. Neither camera reports RAW support now; normal photos and video are not affected.
- Video recording profiles now match the hardware (177). The phone told apps it could record 4K, which its video encoder can't do, so apps that pick the "best" quality failed to start recording; that is now 1080p. The 480p profile asked for a size neither camera has and now uses 640x480.

### 2026-12-02, run 22 (fixes up to 169)

- Video recording works (167). Two causes: the camera service crashed when Aperture switched to video (a Qualcomm DSP library was unloaded while a thread still needed it; it now stays loaded), and saving the video failed with "Bad address" (the kernel could not write data straight from the encoder's memory to internal storage; it now copies it first). New kernel. Tested on the build: an 8 s 1080p video was saved as a complete file.
- The flashlight tile works (168). Motorola's camera driver is older than Android's torch support, and Android 17 no longer has the old workaround, so the tile was never available. A small wrapper around the driver now adds the torch and switches the flash LED. Tested on the build: the tile turns the LED on and off.
- Videos play (169). Every video stayed black at 0:00 in the gallery: the display memory allocator sent video decoder buffers to a memory area for the camera that this kernel does not have, so the decoder never got its buffers. Those buffers now use the normal memory area. Tested on the build: the new video plays in the gallery with picture and progress, no decoder errors.

### 2026-12-01, run 21 (fixes up to 166)

- Cameras work (166). Both cameras show up in Aperture, the preview is correct (sharp, right way up, normal colours), photos are saved at the full 4160x3120, and the flash works. Aperture stayed open for minutes without crashing. The Motorola camera driver was built for Android 7 and needed several fixes: a small compatibility library for code Android 17 changed, a fix for a crash when the camera closes, and a corrected service declaration. Still broken: video recording stops with a crash after about 1 s, and the flashlight toggle does nothing.
- The kernel no longer sends a dummy input event to every button and touch device each time the phone wakes briefly from sleep; it is now only sent when a button really was released (165). New kernel. Tested: the input wakeups are gone (about 11,400 per device in 2 h before, none after). The battery drain seen in that Doze test was caused by the test itself: an open wireless adb connection wakes the phone about once a second. Without it the phone woke 5 times in 10 minutes and was awake 2% of the time with the screen off. A 2 h Doze test without adb then used no measurable battery (57% to 57%): 26 wakeups, awake 0.7% of the time, deep idle the whole time.

### 2026-11-29, run 20 (fixes up to 164)

- USB: switching from File transfer back to charging no longer drops adb until a reboot. The kernel kept a USB endpoint open after adb cancelled its pending reads, so the restarted adb could not open the USB connection (164). New kernel. Tested: six File transfer and charging round trips, adb stayed connected.
- Wi-Fi hotspot: clients connect again instead of failing with an authentication error. The hotspot used a random address that the Wi-Fi chip does not use, so connecting phones rejected the handshake as a wrong password (163).
- XT1622: the phone no longer claims a fingerprint sensor (only that model has none; the XT1642 and XT1643 keep it) (162).
- Deep Doze works: Android needs a motion sensor to confirm the phone is lying still and did not find one, so only light Doze ran. It now uses the sensor hub's Motion Detect sensor (161).
- The notification shade keeps its look after the screen turns off and on. Before, the
  two-tone shade (dark top, lighter notification card) was gone after every screen off with blur
  on, leaving only the raw blur, and with blur off the shade turned black. Cause: this phone's
  display is blanked when it wakes, and that path skipped the shade colors (160).

### 2026-11-26, run 19 (fixes up to 159)

- More room on /system: /product (473 MB of apps and overlays) moved to its own partition,
  the `oem` partition. On Motorola firmware that holds the carrier's customisation (carrier
  apps, boot animation); LineageOS never used it. /system went from 11 MB to 483 MB free.
  Flashing stock firmware puts the carrier contents back (159).
- Camera services no longer crash loop. The Motorola camera service restarted every 5 seconds
  and killed the camera daemon each time, which stalled the GPU and froze the notification
  shade and SystemUI for seconds at a time; its startup file is no longer installed (153).
- Apps no longer think the phone has a compass (the Moto G4 has no magnetometer) (154).
- Battery apps show the right current: discharging is negative and charging positive, as
  Android expects; the Qualcomm fuel gauge reports it the other way round (155). Checked with
  load: screen on reads about -700 mA, screen off about -130 mA.
- SELinux, first step: four vendor services (DRM, sensors, fingerprint, Motorola power) run in
  their own security domains instead of init's. SELinux stays permissive (157).
- New "Blur effects" switch in Moto Settings > Display. Blur behind the notification shade
  roughly doubles the time each shade frame takes on this phone; turning it off makes the shade
  smoother. Takes effect right away (158).
- Withdrawn: the bigger system partition (156). The resize zip works, but the Motorola
  bootloader writes the stock partition table back on the next boot.
- Wired headsets work: mic and play/pause button tested with an over-ear headset. Older
  OMTP-wired earphones (mic and ground swapped) show up as headphones without a mic.
- Boots in about 100 s. Build1 of this run was not released: its system image still had an old
  `/product` link from earlier builds and stopped in fastboot mode (fixed in 159, build2).
- Known issues: the standard camera provider now restarts every 5 seconds
  (`camera.msm8952.so` needs a libui symbol that Android 17 no longer has); it does not freeze
  the UI. Cameras still do not show up. Installing with TWRP 14.1 build2 needs
  `ln -s /dev/block/platform/soc.0/7824900.sdhci /dev/block/bootdevice` in the TWRP terminal
  first (fixed in the next TWRP build).

### 2026-11-25, run 18 (fixes up to 151)

- Bluetooth headphones and speakers play audio: A2DP now goes through the Bluetooth Audio HAL
  that Android 17 requires; before, audio stayed on the phone speaker (148). Tested with
  headphones: aptX, good quality, the LineageOS equalizer works, headphone buttons work.
- Camera: the next missing piece for the camera HAL (two Qualcomm libraries the Motorola camera
  engine needs) is in place (149). Cameras still do not show up.
- GPS: the Qualcomm location launcher no longer restarts every few seconds; it starts its
  helper daemons again (150).
- Space: the system partition was full, so the build failed after 148 and 149. The LineageOS
  Updater (no update server for unofficial builds) and the carrier VoLTE sign-up app (this
  phone has no VoLTE) are left out, freeing about 12 MB (151).
- Device test report: 95 pass, 5 fail. DRM re-tested: Widevine (L3) and ClearKey work; the
  DRM hang from run 13 is gone.
- Known issue: SystemUI can freeze for seconds and the shade blur tint can be missing after
  boot. Cause: the Motorola camera service restart loop (fixed in run 19). Workaround: remove
  `/vendor/etc/init/motorola.hardware.camera.provider@2.4-service_delayed.rc` (moving it out
  of that folder; renaming it inside the folder is not enough).

### 2026-11-25, run 17 (fixes up to 147)

- Deep sleep works: a kernel bug left one wakelock held forever after boot, so the phone never
  suspended (0 % deep sleep, about 8 % battery per hour with the screen off). New kernel (146).
  Test with the screen off and unplugged: 69 % deep sleep, no battery used in 23 minutes.
- Wi-Fi hotspot stays on: the hotspot's DHCP/DNS helper could not start on the 3.10 kernel
  (missing close_range system call), so tethering switched the hotspot off again (147).
- Moto Actions gestures (camera twist, chop-chop torch, hand wave silencer, flip to mute, lift to
  silence) are back in Settings → System → Gestures. LineageOS 24 removed the old link, so the
  screen could not be opened (142).
- Moto Actions: Ambient display and gesture screens in the current Settings style; the first row
  is no longer hidden under the title bar (142).
- Display color daemon (mm-pp-daemon) is no longer started: it cannot run on Android 17 and
  restarted about once a minute, waking the CPU (143).
- Apps no longer crash when they send large images to widgets or notifications (the music app
  crashed with Bluetooth headphones connected): the 3.10 kernel lacks a memory seal Android 17
  asks for, so an equivalent older one is used (144).
- Darker notification shade in dark mode, like recent Pixels: a dark top behind the quick
  settings and a lighter notification card, both following the wallpaper colors (145).
- DRM: the unused drm@1.0 service, which crashed and restarted every few seconds after 138, is no
  longer shipped (141).
- Camera: the camera HAL no longer depends on a Motorola JNI library (140). It now stops at the
  next missing library (libfastcvopt.so); cameras are still not detected.
- Known issues: Bluetooth audio plays through the speaker (the Bluetooth audio HAL is not built
  yet); the home wallpaper was reset to the default after flashing (cause not known yet).
- Run 16 (fixes up to 141) compiled but was never flashed: run 17 was started right after it.

### 2026-11-24, run 15 (fixes up to 139)

- Bluetooth: all classic profiles start at boot: audio (A2DP), calls (HFP), media controls
  (AVRCP), file transfer (OPP), tethering (PAN), contacts (PBAP), messages (MAP), input devices
  (HID) (136).
- Bluetooth: "Bluetooth" is in the share menu again and sending with Bluetooth off no longer
  crashes the Bluetooth app (137).
- Widevine DRM works at L3 (standard definition streaming); the test app result went from
  "HAL not responding" to L3 (138).
- Camera: first fix, a missing system library for the Motorola camera libs (139). Cameras still
  not detected.
- Known issue: drm@1.0 service crash loop (fixed in run 16).
- Run 14 did not compile (137 patched only one of two Bluetooth manifests).

### 2026-11-24, run 13 (fixes up to 135)

- Wi-Fi gets an IP address, DNS and internet, and reconnects after boot (132, 135).
- Bluetooth turns on at boot without manual steps (133, 134).
- Faster, smoother boot: no GL driver preload in zygote (133); real-time budget for audio and
  display threads (134).

### 2026-11-24, run 12 (fixes up to 131)

- Moto Settings works again (ported to SettingsLib), with a burn-in protection toggle (126).
- No more screen tearing: three framebuffer slots; window blur enabled (127).
- Wi-Fi and Bluetooth HALs start (128, 129, 130).
- Vendor HIDL services no longer crash loop (131).

### 2026-11-23, run 11: first LineageOS 24 build that boots (fixes up to 125)

- Boots to the lock screen in about 135 s; upgrade from 23.2 keeps user data.
- Getting here took the Android 17 BPF and ueventd changes on the 3.10 kernel (119, 120, 125),
  legacy gralloc (121), the zygote ion allowlist (122), the power HAL display lib (123) and the
  real 2560 MiB system partition, which brought back the apps removed in 117 (124).
- Test report (2026-11-23): display, touch, GPU, audio, sensors, video, storage, battery,
  buttons and USB file transfer work. Not working: mobile network, camera, Widevine, deep sleep,
  FM radio, headset button, encryption.
- Run 10 booted only as far as system_server, which aborted at the Wi-Fi service (fixed by 125).
- Run 8 was the first complete LineageOS 24 build, carrying 96-118: kernel built with GCC (113),
  model name "Moto G4" (109), USB modes no longer greyed out (110), AIDL lights (111), and a
  slimmer app set so the system image fits (117, 118).

## LineageOS 23.2 (Android 16)

### 2026-11-19, run 15 (fixes 96-99, 101-107)

- First 23.2 build with every fix built in. The device testing was done on run 13 with fixes
  101-107 copied on by hand, which is functionally the same.
- Boots to the setup wizard. The phone needed: the separate device tree image back in boot.img
  (96), arc4random without MADV_WIPEONFORK (97), SELinux policy the 3.10 kernel can load (98),
  cgroup setup that tolerates the old kernel (99), the hardware composer without libmedia (101),
  and vendor libraries for Android 16's isolated vendor namespace (102-107).
- Test report (2026-11-19): 79 PASS. Cameras do not work; the chop-chop flashlight gesture does.
- Fix 100 (legacy linker config) was withdrawn: it hung the boot.

## LineageOS 22.2 (Android 15)

### 2026-11-14, build2 (fixes up to 86)

- Deep sleep works: 99.1 % over 73 minutes (0 % on 21.0).
- No more hard-lockup kernel panics; 6.9 h uptime in testing.
- /data is no longer checked with fsck.f2fs at boot. On the 3.10 kernel the check corrupts the
  file system (86). **Do not flash build1**, which still has the check.
- Test report: 81 PASS / 9 FAIL / 11 WARN (RIL, Wi-Fi, Bluetooth, location, camera and USB
  skipped).
- Known issue: Settings → Factory reset leaves the phone in a recovery loop. Do not use it.

## LineageOS 21.0 (Android 14)

### 2026-11-13, build12 (fixes up to 72)

- Boots to the setup wizard. Dalvik heap settings built in (72).
- Tested as build11 with the heap settings added by hand: 82 PASS / 13 FAIL / 14 WARN, no
  regressions from 20.0.
- Better than 20.0: hardware video encode and decode for every codec, screen wake, hardware keys,
  notification LED, charging, CPU scaling, emergency numbers.
- Compressed APEX disabled (67).

## LineageOS 20.0 (Android 13)

### 2026-11-11, build4

- First Android 13 boot: lock screen and Settings usable, system_server stable.
- Kernel with the bpf() syscall and eBPF/cgroup backports.
- Test report: 72 PASS / 22 FAIL / 16 WARN.

## LineageOS 19.1 (Android 12)

### 2026-11-11, build4

- First Android 12 boot (the first milestone of the project).
- Kernel with f_fs AIO (adb works) and the newer binder driver (keystore works) (19, 20), and
  cgroup v1 fallbacks (21).
- Test report: 97 PASS / 15 FAIL. Wi-Fi (including hotspot and P2P), audio, display, all
  hardware codecs, Vulkan, storage and USB tethering work. Tester note: works, but laggy.

## LineageOS 18.1 (Android 11)

### 2026-11-10, build1

- Boots and works. Wi-Fi works.
- Known issues: no mobile network (empty IMEI), camera app crashes when taking a photo or video,
  GNSS, falsely declared NFC and compass.

## LineageOS 17.1 (Android 10)

### 2026-11-09, build1

- First build, from the Moto-G4-Plus-CAF device tree. Boots and works.
