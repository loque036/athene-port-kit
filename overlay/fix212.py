# local (212): Camera1 apps (Moto Camera) take flash photos without the flash.
# The full-size JPEG stream is slower than 30 fps, so Camera2Client runs in slowJpegMode and only
# creates the JPEG stream in CaptureSequencer::manageStandardCapture, i.e. AFTER the AE precapture
# (pre-flash) sequence. Creating the stream reconfigures the HAL; the msm8952 QCamera3 HAL drops
# its flash estimate on reconfigure, so the still request (capture intent 2) goes out with
# "LED_MODE 2 is_capture 0" and the main flash never fires: the torch blinks for the pre-flash,
# turns off, and the picture is taken in the dark.
#
# v1 created the JPEG stream before the precapture instead. The flash then fired
# ("LED_MODE 4 is_capture 1"), but the reconfigure in the middle of the sequence left a preview
# buffer stuck in the HAL: "Can't idle after still capture: Connection timed out" and the camera
# closed on the second photo.
# v2: no slowJpegMode on this device. The JPEG stream is set up together with the preview (like
# Camera2 apps do, and like Camera1 on any device with a fast JPEG stream), so there is no
# reconfigure between precapture and capture. Preview requests do not include the JPEG stream,
# so the preview frame rate is not affected.
# v2 also undoes the v1 changes on trees that still have them.
# Run from /src.
import sys

ok = True
base = "frameworks/av/services/camera/libcameraservice/api1/"

# ---- undo v1 -------------------------------------------------------------------------------
V1 = [
    (base + "Camera2Client.h",
     """    // local (212): resume = restart preview after creating the stream
    status_t createJpegStreamL(camera2::Parameters &params, bool resume = false);
""",
     """    status_t createJpegStreamL(camera2::Parameters &params);
"""),
    (base + "Camera2Client.cpp",
     """status_t Camera2Client::createJpegStreamL(Parameters &params, bool resume) {
""",
     """status_t Camera2Client::createJpegStreamL(Parameters &params) {
"""),
    (base + "Camera2Client.cpp",
     """    res = updateProcessorStream(mJpegProcessor, params);
    // local (212): keep preview running so the precapture sequence gets frames
    if (res == OK && resume) {
        status_t r = mStreamingProcessor->togglePauseStream(/*pause*/false);
        if (r != OK) {
            ALOGE("%s: Camera %d: Can't resume streaming: %s (%d)",
                    __FUNCTION__, mCameraId, strerror(-r), r);
        }
    }
    return res;
}
""",
     """    res = updateProcessorStream(mJpegProcessor, params);
    return res;
}
"""),
    (base + "client2/CaptureSequencer.cpp",
     """        // local (212): slowJpegMode creates the JPEG stream late, after precapture; the
        // reconfigure makes the HAL forget its flash decision. Create it now, before precapture,
        // and (unless flash is off) do not trust the AE state from before the reconfigure.
        if (l.mParameters.slowJpegMode &&
                client->getCaptureStreamId() == Camera2Client::NO_STREAM) {
            status_t res = client->createJpegStreamL(l.mParameters, /*resume*/true);
            if (res != OK) {
                ALOGE("%s: Camera %d: cannot create jpeg stream before precapture: %s (%d)",
                        __FUNCTION__, client->getCameraId(), strerror(-res), res);
            } else if (l.mParameters.flashMode != Parameters::FLASH_MODE_OFF) {
                isAeConverged = false;
            }
        }
""",
     ""),
]
for p, v1, orig in V1:
    s = open(p).read()
    if v1 in s:
        open(p, "w").write(s.replace(v1, orig))
        print("(212): undid v1 hunk in %s" % p)

# ---- v2 ------------------------------------------------------------------------------------
P = base + "client2/Parameters.cpp"
HUNKS = [
    ("""    slowJpegMode = isSlowJpegModeForced || minFrameDurationNs > kSlowJpegModeThreshold;
""",
     """    // local (212): no slowJpegMode on athene, see initialize()/set() below
    slowJpegMode = isSlowJpegModeForced;
    (void)minFrameDurationNs;
"""),
    ("""    if (previewFpsRange[1] > 1e9/jpegMinFrameDurationNs + FPS_MARGIN) {
        slowJpegMode = true;
    }
""",
     """    // local (212): keep the JPEG stream configured with the preview (no late reconfigure,
    // which made the QCamera3 HAL lose its flash decision)
    (void)jpegMinFrameDurationNs;
"""),
]
s = open(P).read()
if "local (212)" in s:
    print("(212): already %s" % P)
else:
    for old, new in HUNKS:
        if s.count(old) != 1:
            print("!!! PATCH FAILED: (212) %s" % P)
            ok = False
            break
        s = s.replace(old, new)
    else:
        open(P, "w").write(s)
        print("(212): Parameters.cpp: slowJpegMode off")

# ---- v3 ------------------------------------------------------------------------------------
# With v2 the main flash fires, but the HAL (stock Motorola QCamera3 blob) never returns the
# preview buffer of a still request whose capture uses the main flash ("LED_MODE 4 is_capture 1"):
# the request stays in flight, waitUntilDrained times out after 5 s, the device goes to error state
# and the app loses the camera. Camera2 apps send stills to the JPEG output only; do the same for
# Camera1 still captures that may use the flash. Preview is stopped for a still capture anyway.
# No-flash and torch-mode captures keep the upstream request (preview + JPEG).
P = base + "client2/CaptureSequencer.cpp"
old = """    outputStreams.push(client->getPreviewStreamId());

    int captureStreamId = client->getCaptureStreamId();
"""
new = """    // local (212) v3: the HAL never returns the preview buffer of a main-flash still request
    if (l.mParameters.state != Parameters::STILL_CAPTURE ||
            l.mParameters.flashMode == Parameters::FLASH_MODE_OFF ||
            l.mParameters.flashMode == Parameters::FLASH_MODE_TORCH) {
        outputStreams.push(client->getPreviewStreamId());
    }

    int captureStreamId = client->getCaptureStreamId();
"""
s = open(P).read()
if "local (212) v3" in s or "local (212) v4" in s:
    print("(212): already %s" % P)
elif s.count(old) != 1:
    print("!!! PATCH FAILED: (212) %s v3" % P)
    ok = False
else:
    open(P, "w").write(s.replace(old, new))
    print("(212): CaptureSequencer: JPEG-only flash still request")


# ---- v4 ------------------------------------------------------------------------------------
# v3 result (run 56): no hang any more, but the photos still had no flash. HAL log of a Moto
# Camera flash photo: pre-flash on at the precapture trigger, the HAL finishes its flash
# estimate about 1.4 s later and switches the pre-flash off, Camera2Client then sees the
# precapture end and sends the still request, the HAL fires a separate main-flash pulse
# ("LED_MODE 4 is_capture 1") and builds the JPEG from a frame 2 frames after it, before the LED
# lights the exposure. The LineageOS camera (Camera2, CameraX) sends its still request about
# 0.2 s after the precapture trigger: the pre-flash is still on, the HAL keeps the normal flash
# mode ("LED_MODE 2 is_capture 0") and the JPEG is lit by the pre-flash (tested in the dark).
# v4: Camera2Client waits at most 250 ms in the AE precapture state before it sends the still
# request, and the still request includes the preview again (v3 undone): the request then
# looks like the LineageOS camera's, which the HAL completes.
P = base + "client2/CaptureSequencer.cpp"
s0 = s = open(P).read()
v3 = new
up = old
if "local (212) v3" in s:
    s = s.replace(v3, up)
    print("(212): v3 undone")
old4a = """    mAeInPrecapture = false;
    mTimeoutCount = kMaxTimeoutsForPrecaptureStart;
    return STANDARD_PRECAPTURE_WAIT;
"""
new4a = """    mAeInPrecapture = false;
    mPrecaptureStartTime = 0; // local (212) v4
    mTimeoutCount = kMaxTimeoutsForPrecaptureStart;
    return STANDARD_PRECAPTURE_WAIT;
"""
old4b = """    if (mNewAEState) {
        if (!mAeInPrecapture) {
"""
new4b = """    // local (212) v4: take the still while the HAL's pre-flash is still on; once its flash
    // estimate is done it switches to a main-flash pulse that misses the captured frame
    if (mAeInPrecapture && mPrecaptureStartTime != 0 &&
            systemTime() - mPrecaptureStartTime >= 250000000LL) {
        ALOGV("%s: still capture during the pre-flash", __FUNCTION__);
        return STANDARD_CAPTURE;
    }
    if (mNewAEState) {
        if (!mAeInPrecapture) {
"""
old4c = """                    mAeInPrecapture = true;
                    mTimeoutCount = kMaxTimeoutsForPrecaptureEnd;
"""
new4c = """                    mAeInPrecapture = true;
                    mPrecaptureStartTime = systemTime(); // local (212) v4
                    mTimeoutCount = kMaxTimeoutsForPrecaptureEnd;
"""
if "local (212) v4" in s:
    print("(212): already v4 %s" % P)
else:
    for o, n in ((old4a, new4a), (old4b, new4b), (old4c, new4c)):
        if s.count(o) != 1:
            print("!!! PATCH FAILED: (212) %s v4" % P)
            ok = False
            break
        s = s.replace(o, n)
    else:
        print("(212): CaptureSequencer: still capture during the pre-flash")
if ok and s != s0:
    open(P, "w").write(s)
H = base + "client2/CaptureSequencer.h"
h = open(H).read()
FIELD = "    bool mAeInPrecapture;\n"
if "local (212) v4" in h:
    print("(212): already v4 %s" % H)
elif h.count(FIELD) != 1:
    print("!!! PATCH FAILED: (212) %s v4" % H)
    ok = False
else:
    open(H, "w").write(h.replace(FIELD,
        FIELD + "    nsecs_t mPrecaptureStartTime = 0; // local (212) v4\n"))
    print("(212): CaptureSequencer.h: precapture start time")

if not ok:
    sys.exit(1)
