# local (219): Moto Camera with flash on auto in the dark: the flashlight came on while focusing,
# went off, and the picture was taken without it.
# 212 v6 lights an autoFocus() run with the torch when flash is on, or on auto with AE asking for
# flash (AE state FLASH_REQUIRED). When the AF run ends the flash mode goes back to auto and the
# torch goes off; by then AE has converged on the torch-lit scene, so takePicture() no longer sees
# FLASH_REQUIRED and takes the still without the torch-as-flash of 212 v5.
# Now autoFocus() remembers when it needed the torch, and takePicture() on flash auto uses the
# torch as flash when that AF run was less than 3 s ago, as it already does for flash on.
# Run from /src after fix212.py. Idempotent.
import sys

B = "frameworks/av/services/camera/libcameraservice/api1/"
ok = True

H = B + "Camera2Client.h"
h = open(H).read()
ANCHOR_H = "    void torchForAfEndL(Parameters &params);\n"
if "local (219)" in h:
    print("(219): already %s" % H)
elif h.count(ANCHOR_H) != 1:
    print("!!! PATCH FAILED: (219) %s" % H)
    ok = False
else:
    open(H, "w").write(h.replace(ANCHOR_H, ANCHOR_H +
        "    // local (219): when an autoFocus() run last needed the torch (flash auto), 0 = never\n"
        "    nsecs_t mAfTorchTime = 0;\n"))
    print("(219): Camera2Client.h")

C = B + "Camera2Client.cpp"
c = open(C).read()
EDITS = [
    # autoFocus(): remember that this AF run needed the torch
    ("""                mTorchForAfMode = mode;
                l.mParameters.flashMode = Parameters::FLASH_MODE_TORCH;
                if (updateRequests(l.mParameters) != OK) {
""", """                mTorchForAfMode = mode;
                mAfTorchTime = systemTime(); // local (219)
                l.mParameters.flashMode = Parameters::FLASH_MODE_TORCH;
                if (updateRequests(l.mParameters) != OK) {
"""),
    # takePicture(): flash auto also counts a recent torch-lit AF run
    ("""                     (mode == Parameters::FLASH_MODE_AUTO &&
                      mCaptureSequencer->getAeState() ==
                              ANDROID_CONTROL_AE_STATE_FLASH_REQUIRED))) {
                mTorchAsFlashMode = mode;
""", """                     (mode == Parameters::FLASH_MODE_AUTO &&
                      (mCaptureSequencer->getAeState() ==
                              ANDROID_CONTROL_AE_STATE_FLASH_REQUIRED ||
                       // local (219): the AF run needed the torch; AE has converged on its light
                       // since, so it no longer asks for flash
                       (mAfTorchTime != 0 &&
                        systemTime() - mAfTorchTime < 3000000000LL))))) {
                mTorchAsFlashMode = mode;
"""),
    ("""        if (torchAsFlash) usleep(700000);
""", """        mAfTorchTime = 0; // local (219)
        if (torchAsFlash) usleep(700000);
"""),
]
if "local (219)" in c:
    print("(219): already %s" % C)
else:
    for old, new in EDITS:
        if c.count(old) != 1:
            print("!!! PATCH FAILED: (219) %s: %s" % (C, old.strip().splitlines()[0]))
            ok = False
            break
        c = c.replace(old, new)
    else:
        open(C, "w").write(c)
        print("(219): Camera2Client.cpp: flash auto uses the torch after a torch-lit AF run")

if not ok:
    sys.exit(1)
