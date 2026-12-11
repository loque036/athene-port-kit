# local (218): Moto Camera photos failed ("camera error", app closed) unless the first photo of the
# session was taken with flash on auto.
# Moto Camera turns preview callbacks on, so a Camera1 still request asks for preview + JPEG +
# callback stream. The msm8952 QCamera3 HAL returns the JPEG of such a request but never the
# preview and callback buffers: waitUntilDrained times out after 5 s ("Can't idle after still
# capture: Connection timed out"), the device goes to error state and the app loses the camera.
# 212 v3 only dropped the preview for flash stills (bright flash-auto photos went out JPEG +
# callback and worked, flash-off photos went out with the preview and hung).
# Now every still capture goes to the JPEG output only, like Camera2 apps send it. Camera1 stops
# the preview for takePicture() anyway. Video snapshots keep the preview and recording streams.
# Run from /src. Idempotent.
import sys

P = "frameworks/av/services/camera/libcameraservice/api1/client2/CaptureSequencer.cpp"
s0 = s = open(P).read()

EDITS = [
    ("""    // local (212) v3: the HAL never returns the preview buffer of a main-flash still request
    if (l.mParameters.state != Parameters::STILL_CAPTURE ||
            l.mParameters.flashMode == Parameters::FLASH_MODE_OFF ||
            l.mParameters.flashMode == Parameters::FLASH_MODE_TORCH) {
        outputStreams.push(client->getPreviewStreamId());
    }
""", """    // local (212) v3, widened by (218): still captures go to the JPEG output only: the HAL never
    // returns the preview and callback buffers of a still request (v3 did this for flash only)
    if (l.mParameters.state != Parameters::STILL_CAPTURE) {
        outputStreams.push(client->getPreviewStreamId());
    }
"""),
    ("""    if (l.mParameters.previewCallbackFlags &
            CAMERA_FRAME_CALLBACK_FLAG_ENABLE_MASK) {
        outputStreams.push(client->getCallbackStreamId());
    }
""", """    if (l.mParameters.state != Parameters::STILL_CAPTURE && // local (218)
            (l.mParameters.previewCallbackFlags &
            CAMERA_FRAME_CALLBACK_FLAG_ENABLE_MASK)) {
        outputStreams.push(client->getCallbackStreamId());
    }
"""),
]

if "local (218)" in s:
    print("(218): already %s" % P)
    sys.exit(0)
for old, new in EDITS:
    if s.count(old) != 1:
        print("!!! PATCH FAILED: (218) %s: %s" % (P, old.strip().splitlines()[0]))
        sys.exit(1)
    s = s.replace(old, new)
open(P, "w").write(s)
print("(218): CaptureSequencer: JPEG-only still requests")
