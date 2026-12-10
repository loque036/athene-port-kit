# local (212): Camera1 apps (Moto Camera) take flash photos without the flash.
# The full-size JPEG stream is slower than 30 fps, so Camera2Client runs in slowJpegMode and only
# creates the JPEG stream in CaptureSequencer::manageStandardCapture, i.e. AFTER the AE precapture
# (pre-flash) sequence. Creating the stream reconfigures the HAL; the msm8952 QCamera3 HAL drops
# its flash estimate on reconfigure, so the still request (capture intent 2) goes out with
# "LED_MODE 2 is_capture 0" and the main flash never fires: the torch blinks for the pre-flash,
# turns off, and the picture is taken in the dark.
# Fix: in slowJpegMode create the JPEG stream at the start of the sequence (and resume preview so
# AE gets frames), then always run precapture on the new configuration (the AE state seen before
# the reconfigure is stale). Preview stays fast between shots.
# Run from /src.
import sys

ok = True

def patch(p, old, new, what):
    global ok
    s = open(p).read()
    if "local (212)" in s:
        print("(212): already %s" % p)
        return
    if s.count(old) != 1:
        print("!!! PATCH FAILED: (212) %s" % p)
        ok = False
        return
    open(p, "w").write(s.replace(old, new))
    print("(212): %s" % what)

base = "frameworks/av/services/camera/libcameraservice/api1/"

patch(base + "Camera2Client.h",
"""    status_t createJpegStreamL(camera2::Parameters &params);
""",
"""    // local (212): resume = restart preview after creating the stream
    status_t createJpegStreamL(camera2::Parameters &params, bool resume = false);
""", "Camera2Client.h: createJpegStreamL(resume)")

patch(base + "Camera2Client.cpp",
"""status_t Camera2Client::createJpegStreamL(Parameters &params) {
""",
"""status_t Camera2Client::createJpegStreamL(Parameters &params, bool resume) {
""", "Camera2Client.cpp: createJpegStreamL signature")

# second hunk in the same file (marker already present after the first hunk -> patch directly)
p = base + "Camera2Client.cpp"
s = open(p).read()
old = """    res = updateProcessorStream(mJpegProcessor, params);
    return res;
}
"""
new = """    res = updateProcessorStream(mJpegProcessor, params);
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
"""
if "keep preview running so the precapture" in s:
    print("(212): already createJpegStreamL resume")
elif s.count(old) != 1:
    print("!!! PATCH FAILED: (212) %s resume" % p)
    ok = False
else:
    open(p, "w").write(s.replace(old, new))
    print("(212): Camera2Client.cpp: createJpegStreamL resume")

patch(base + "client2/CaptureSequencer.cpp",
"""    {
        SharedParameters::Lock l(client->getParameters());
        // Skip AE precapture when it is already converged and not in force flash mode.
        if (l.mParameters.flashMode != Parameters::FLASH_MODE_ON && isAeConverged) {
            return STANDARD_CAPTURE;
        }
""",
"""    {
        SharedParameters::Lock l(client->getParameters());
        // local (212): slowJpegMode creates the JPEG stream late, after precapture; the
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
        // Skip AE precapture when it is already converged and not in force flash mode.
        if (l.mParameters.flashMode != Parameters::FLASH_MODE_ON && isAeConverged) {
            return STANDARD_CAPTURE;
        }
""", "CaptureSequencer: create slow JPEG stream before precapture")

if not ok:
    sys.exit(1)
