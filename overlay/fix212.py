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
if "local (212) v3" in s:
    print("(212): already %s" % P)
elif s.count(old) != 1:
    print("!!! PATCH FAILED: (212) %s v3" % P)
    ok = False
else:
    open(P, "w").write(s.replace(old, new))
    print("(212): CaptureSequencer: JPEG-only flash still request")


# ---- v4 (undone by v5) ---------------------------------------------------------------------
# v3 result (run 56): no hang any more, but the photos still had no flash. v4 (run 57) sent the
# still at most 250 ms into the AE precapture, with the preview in the request again, like the
# LineageOS camera (CameraX) does: its photos are lit by the HAL's pre-flash. Result (run 57):
# no change, and the hang was back. Moto Camera calls autoFocus() before takePicture(); the HAL
# fires the pre-flash for that AF run and finishes its flash estimate there, so the precapture of
# the still converges at once and the HAL again uses its main-flash pulse, which misses the frame.
# v5 undoes v4 (v3 is applied again above).
#
# ---- v5 ------------------------------------------------------------------------------------
# Torch as flash, as CameraX does on devices whose flash timing is broken (UseTorchAsFlashQuirk):
# when a Camera1 app takes a picture with flash on (or auto, with the HAL asking for flash),
# Camera2Client::takePicture switches the preview request to flash mode TORCH, gives AE 700 ms to
# settle on the torch light and then runs the still capture as a torch-mode capture: no main-flash
# pulse, and the still request keeps the preview (v3 only drops it for flash on/auto). The saved
# flash mode comes back on the next startPreview(); setParameters() drops it, as it sets its own.
P = base + "client2/CaptureSequencer.cpp"
s0 = s = open(P).read()
for o, n in (
        ("""    mAeInPrecapture = false;
    mTimeoutCount = kMaxTimeoutsForPrecaptureStart;
    return STANDARD_PRECAPTURE_WAIT;
""", """    mAeInPrecapture = false;
    mPrecaptureStartTime = 0; // local (212) v4
    mTimeoutCount = kMaxTimeoutsForPrecaptureStart;
    return STANDARD_PRECAPTURE_WAIT;
"""),
        ("""    if (mNewAEState) {
        if (!mAeInPrecapture) {
""", """    // local (212) v4: take the still while the HAL's pre-flash is still on; once its flash
    // estimate is done it switches to a main-flash pulse that misses the captured frame
    if (mAeInPrecapture && mPrecaptureStartTime != 0 &&
            systemTime() - mPrecaptureStartTime >= 250000000LL) {
        ALOGV("%s: still capture during the pre-flash", __FUNCTION__);
        return STANDARD_CAPTURE;
    }
    if (mNewAEState) {
        if (!mAeInPrecapture) {
"""),
        ("""                    mAeInPrecapture = true;
                    mTimeoutCount = kMaxTimeoutsForPrecaptureEnd;
""", """                    mAeInPrecapture = true;
                    mPrecaptureStartTime = systemTime(); // local (212) v4
                    mTimeoutCount = kMaxTimeoutsForPrecaptureEnd;
""")):
    if n in s:
        s = s.replace(n, o)
if s != s0:
    open(P, "w").write(s)
    print("(212): v4 undone in %s" % P)

H = base + "client2/CaptureSequencer.h"
h0 = h = open(H).read()
h = h.replace("    nsecs_t mPrecaptureStartTime = 0; // local (212) v4\n", "")
GET = """    // local (212) v5: last AE state, for torch-as-flash in Camera2Client::takePicture
    uint8_t getAeState() {
        Mutex::Autolock l(mInputMutex);
        return mAEState;
    }
"""
ANCHOR = "    // Notifications about AE state changes\n"
if "local (212) v5" not in h:
    if h.count(ANCHOR) != 1:
        print("!!! PATCH FAILED: (212) %s v5" % H)
        ok = False
    else:
        h = h.replace(ANCHOR, GET + "\n" + ANCHOR)
if h != h0:
    open(H, "w").write(h)
    print("(212): CaptureSequencer.h: v5")
else:
    print("(212): already %s" % H)

C = base + "Camera2Client.cpp"
c0 = c = open(C).read()
edits = [
    ("""status_t Camera2Client::takePicture(int /*msgType*/) {
    ATRACE_CALL();
    Mutex::Autolock icl(mBinderSerializationLock);
    status_t res;
    if ( (res = checkPid(__FUNCTION__) ) != OK) return res;

""", """status_t Camera2Client::takePicture(int /*msgType*/) {
    ATRACE_CALL();
    Mutex::Autolock icl(mBinderSerializationLock);
    status_t res;
    if ( (res = checkPid(__FUNCTION__) ) != OK) return res;

    // local (212) v5: torch as flash. The HAL's main-flash pulse misses the captured frame, so
    // light the scene with the torch, let AE settle on it and take a torch-mode still.
    {
        bool torchAsFlash = false;
        {
            SharedParameters::Lock l(mParameters);
            int mode = l.mParameters.flashMode;
            if (l.mParameters.state == Parameters::PREVIEW &&
                    (mode == Parameters::FLASH_MODE_ON ||
                     mode == Parameters::FLASH_MODE_RED_EYE ||
                     (mode == Parameters::FLASH_MODE_AUTO &&
                      mCaptureSequencer->getAeState() ==
                              ANDROID_CONTROL_AE_STATE_FLASH_REQUIRED))) {
                mTorchAsFlashMode = mode;
                l.mParameters.flashMode = Parameters::FLASH_MODE_TORCH;
                if (updateRequests(l.mParameters) == OK) {
                    torchAsFlash = true;
                } else {
                    l.mParameters.flashMode = (Parameters::flashMode_t)mode;
                    mTorchAsFlashMode = -1;
                }
            }
        }
        if (torchAsFlash) usleep(700000);
    }

"""),
    ("""    Mutex::Autolock icl(mBinderSerializationLock);
    status_t res;
    if ( (res = checkPid(__FUNCTION__) ) != OK) return res;
    SharedParameters::Lock l(mParameters);
    return startPreviewL(l.mParameters, false);
}
""", """    Mutex::Autolock icl(mBinderSerializationLock);
    status_t res;
    if ( (res = checkPid(__FUNCTION__) ) != OK) return res;
    SharedParameters::Lock l(mParameters);
    // local (212) v5: flash mode back after a torch-as-flash still
    if (mTorchAsFlashMode >= 0) {
        l.mParameters.flashMode = (Parameters::flashMode_t)mTorchAsFlashMode;
        mTorchAsFlashMode = -1;
    }
    return startPreviewL(l.mParameters, false);
}
"""),
]
if "local (212) v5" in c:
    print("(212): already %s" % C)
else:
    for o, n in edits:
        if c.count(o) != 1:
            print("!!! PATCH FAILED: (212) %s v5" % C)
            ok = False
            break
        c = c.replace(o, n)
    else:
        # setParameters parses its own flash mode: forget the saved one
        SP = "    res = l.mParameters.set(params);\n"
        if c.count(SP) == 1:
            c = c.replace(SP, SP + "    mTorchAsFlashMode = -1; // local (212) v5\n")
            open(C, "w").write(c)
            print("(212): Camera2Client.cpp: torch as flash")
        else:
            print("!!! PATCH FAILED: (212) %s v5 setParameters" % C)
            ok = False

CH = base + "Camera2Client.h"
ch = open(CH).read()
FIELD = "    status_t updateRequests(Parameters &params);\n"
if "local (212) v5" in ch:
    print("(212): already %s" % CH)
elif ch.count(FIELD) != 1:
    print("!!! PATCH FAILED: (212) %s v5" % CH)
    ok = False
else:
    open(CH, "w").write(ch.replace(FIELD, FIELD +
        "    // local (212) v5: flash mode saved while a torch-as-flash still runs, -1 = none\n"
        "    int mTorchAsFlashMode = -1;\n"))
    print("(212): Camera2Client.h: v5")

# ---- v6 ------------------------------------------------------------------------------------
# v5 result (run 58): the still ran in torch mode, but the HAL still fired its main-flash pulse
# (LED_MODE 4 is_capture 1) and the capture hung again. Moto Camera's autoFocus() before the
# picture runs with flash on, so the HAL fires its AF pre-flash and finishes its flash estimate
# there; from then on it flashes the still whatever the request says. v6 lights the AF run with
# the torch as well (no AF pre-flash, no flash estimate). The flash mode comes back when the AF
# run ends or is cancelled; if takePicture() comes first, the torch stays on for the still.
CH = base + "Camera2Client.h"
ch = open(CH).read()
FIELD6 = "    int mTorchAsFlashMode = -1;\n"
if "local (212) v6" in ch:
    print("(212): already %s v6" % CH)
elif ch.count(FIELD6) != 1:
    print("!!! PATCH FAILED: (212) %s v6" % CH)
    ok = False
else:
    open(CH, "w").write(ch.replace(FIELD6, FIELD6 +
        "    // local (212) v6: flash mode saved while the torch lights an autoFocus() run, -1 = none\n"
        "    int mTorchForAfMode = -1;\n"
        "    void torchForAfEndL(Parameters &params);\n"))
    print("(212): Camera2Client.h: v6")

c0 = c = open(C).read()
edits6 = [
    # autoFocus(): torch instead of the HAL's AF pre-flash
    ("""        l.mParameters.currentAfTriggerId = ++l.mParameters.afTriggerCounter;
        triggerId = l.mParameters.currentAfTriggerId;
""", """        // local (212) v6: light the AF run with the torch instead of letting the HAL fire its
        // AF pre-flash: that pre-flash completes the HAL's flash estimate, after which the still
        // gets a main-flash pulse that misses the frame and hangs the capture
        if (mTorchForAfMode < 0 && mTorchAsFlashMode < 0 &&
                l.mParameters.state == Parameters::PREVIEW) {
            int mode = l.mParameters.flashMode;
            if (mode == Parameters::FLASH_MODE_ON ||
                    mode == Parameters::FLASH_MODE_RED_EYE ||
                    (mode == Parameters::FLASH_MODE_AUTO &&
                     mCaptureSequencer->getAeState() ==
                             ANDROID_CONTROL_AE_STATE_FLASH_REQUIRED)) {
                mTorchForAfMode = mode;
                l.mParameters.flashMode = Parameters::FLASH_MODE_TORCH;
                if (updateRequests(l.mParameters) != OK) {
                    l.mParameters.flashMode = (Parameters::flashMode_t)mode;
                    mTorchForAfMode = -1;
                }
            }
        }

        l.mParameters.currentAfTriggerId = ++l.mParameters.afTriggerCounter;
        triggerId = l.mParameters.currentAfTriggerId;
"""),
    # cancelAutoFocus(): flash mode back
    ("""        triggerId = ++l.mParameters.afTriggerCounter;
""", """        triggerId = ++l.mParameters.afTriggerCounter;
        torchForAfEndL(l.mParameters); // local (212) v6
"""),
    # notifyAutoFocus(): AF run done -> flash mode back
    ("""                          __FUNCTION__, newState, triggerId,
                            l.mParameters.focusMode);
                }
        }
    }
    if (sendMovingMessage) {
""", """                          __FUNCTION__, newState, triggerId,
                            l.mParameters.focusMode);
                }
        }
        if (sendCompletedMessage) torchForAfEndL(l.mParameters); // local (212) v6
    }
    if (sendMovingMessage) {
"""),
    # helper
    ("""void Camera2Client::notifyAutoExposure(uint8_t newState, int triggerId) {
""", """// local (212) v6: flash mode back after an autoFocus() run lit by the torch
void Camera2Client::torchForAfEndL(Parameters &params) {
    if (mTorchForAfMode < 0) return;
    params.flashMode = (Parameters::flashMode_t)mTorchForAfMode;
    mTorchForAfMode = -1;
    if (params.state >= Parameters::PREVIEW) updateRequests(params);
}

void Camera2Client::notifyAutoExposure(uint8_t newState, int triggerId) {
"""),
    # takePicture(): torch still on from autoFocus() -> keep it for the still
    ("""            SharedParameters::Lock l(mParameters);
            int mode = l.mParameters.flashMode;
            if (l.mParameters.state == Parameters::PREVIEW &&
""", """            SharedParameters::Lock l(mParameters);
            // local (212) v6: torch still on from autoFocus(): keep it for the still
            if (mTorchForAfMode >= 0 && l.mParameters.state == Parameters::PREVIEW) {
                mTorchAsFlashMode = mTorchForAfMode;
                mTorchForAfMode = -1;
            }
            int mode = l.mParameters.flashMode;
            if (l.mParameters.state == Parameters::PREVIEW &&
"""),
    # setParameters(): its own flash mode wins
    ("""    mTorchAsFlashMode = -1; // local (212) v5
""", """    mTorchAsFlashMode = -1; // local (212) v5
    mTorchForAfMode = -1; // local (212) v6
"""),
]
if "local (212) v6" in c:
    print("(212): already %s v6" % C)
else:
    for o, n in edits6:
        if c.count(o) != 1:
            print("!!! PATCH FAILED: (212) %s v6: %s" % (C, o.strip().splitlines()[0]))
            ok = False
            break
        c = c.replace(o, n)
    else:
        open(C, "w").write(c)
        print("(212): Camera2Client.cpp: torch for autoFocus (v6)")

if not ok:
    sys.exit(1)
