# local (224): Moto Camera video: pause worked but resume did not (the app stopped reacting,
# preview still running), and the stop sound was the wrong one.
# Moto Camera plays its own recording tone, /system/media/audio/ui/VideoRecord.ogg (Android 8
# location), when recording starts, stops, pauses and resumes. On stock Motorola's framework
# extension (CameraMotExt.enableShutterSound) muted the camera service's own sounds for it, so
# start and stop sounded the same. On this ROM:
#  - the file does not exist (UI sounds are in /product/media/audio/ui since Android 10). After
#    pause the app (VideoCameraActions$PostPauseSetupOnEntry) waits for its tone to finish before
#    it leaves VID_PAUSED_SETUP; with no file the tone never plays, the wait never ends and resume
#    is never possible (seen on run 60: VID_PAUSED_SETUP, no further state change).
#  - CameraMotExt is missing ("CameraMotExt Not Supported"), so the camera service plays its own
#    start/stop sounds (VideoRecord / VideoStop) instead.
# Now VideoRecord.ogg is also installed to /system/media/audio/ui (the stock file after 223), and
# Camera2Client leaves the recording start/stop sounds to Moto Camera. Other apps keep the
# camera service sounds. Run from /src. Idempotent.
import sys

ok = True

# 1) the tone where the app looks for it
MK = "device/motorola/athene/device.mk"
s = open(MK).read()
if "local (224)" in s:
    print("(224): already %s" % MK)
else:
    s = s.rstrip("\n") + "\n\n" + (
        "# local (224): Moto Camera plays its recording tone from the Android 8 location\n"
        "PRODUCT_COPY_FILES += \\\n"
        "    frameworks/base/data/sounds/effects/material/ogg/VideoRecord.ogg:"
        "$(TARGET_COPY_OUT_SYSTEM)/media/audio/ui/VideoRecord.ogg\n")
    open(MK, "w").write(s)
    print("(224): %s: VideoRecord.ogg in /system/media/audio/ui" % MK)

# 2) no camera service recording sounds for Moto Camera
C = "frameworks/av/services/camera/libcameraservice/api1/Camera2Client.cpp"
c = open(C).read()
EDITS = [
    ("""    if (!restart) {
        sCameraService->playSound(CameraService::SOUND_RECORDING_START);
""", """    if (!restart) {
        // local (224): Moto Camera plays its own recording tones (stock: CameraMotExt muted ours)
        if (getPackageName() != "com.motorola.cameraone")
        sCameraService->playSound(CameraService::SOUND_RECORDING_START);
"""),
    ("""    sCameraService->playSound(CameraService::SOUND_RECORDING_STOP);
""", """    if (getPackageName() != "com.motorola.cameraone") // local (224)
    sCameraService->playSound(CameraService::SOUND_RECORDING_STOP);
"""),
]
if "local (224)" in c:
    print("(224): already %s" % C)
else:
    for old, new in EDITS:
        if c.count(old) != 1:
            print("!!! PATCH FAILED: (224) %s: %s" % (C, old.strip().splitlines()[0]))
            ok = False
            break
        c = c.replace(old, new)
    else:
        open(C, "w").write(c)
        print("(224): Camera2Client.cpp: recording sounds left to Moto Camera")

if not ok:
    sys.exit(1)
