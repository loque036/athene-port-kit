# local (238): the release (user) build drops every userdebug_or_eng() rule of
# device/qcom/sepolicy-legacy, including some the phone needs: the camera daemon could no longer
# read or set its camera properties (run 66). Adds only those to our vendor policy dir (184).
# Run from /src. Needs sepolicy/athene-local4.
import os, shutil
SRC = "/jobs/overlay/fix238/athene_user.te"
DST = "device/motorola/athene/sepolicy/athene-local4/athene_user.te"
if os.path.exists(DST) and open(DST).read() == open(SRC).read():
    print("(238): already")
else:
    shutil.copy(SRC, DST)
    print("(238): camera, display and kernel socket rules for user builds")
