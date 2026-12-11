# local (220): Moto Camera froze when switching to the front camera (photo, video and panorama).
# Camera2Client (the Camera1 API on top of a HAL3 device) remembers the id of the current preview
# surface in mPreviewViewSurfaceID (and of the video surface in mVideoSurfaceID) and ignores
# setPreviewTarget() with the same surface: "New window is same as old window". Neither member is
# initialized. Moto Camera closes camera 0 and opens camera 1 right away with the same
# SurfaceTexture; the new Camera2Client lands in the memory of the old one, inherits its surface
# id, skips the new preview target and stays in WAITING_FOR_PREVIEW_WINDOW forever (seen in
# dumpsys media.camera on run 59: preview stream -1, state WAITING_FOR_PREVIEW_WINDOW).
# Both ids now start at 0 (no surface). Run from /src. Idempotent.
import sys

P = "frameworks/av/services/camera/libcameraservice/api1/Camera2Client.h"
s = open(P).read()
OLD = """    uint64_t mPreviewViewSurfaceID;
    uint64_t mVideoSurfaceID;
"""
NEW = """    // local (220): initialized, a reused allocation kept the old client's surface id
    uint64_t mPreviewViewSurfaceID = 0;
    uint64_t mVideoSurfaceID = 0;
"""
if "local (220)" in s:
    print("(220): already %s" % P)
elif s.count(OLD) != 1:
    print("!!! PATCH FAILED: (220) %s" % P)
    sys.exit(1)
else:
    open(P, "w").write(s.replace(OLD, NEW))
    print("(220): Camera2Client.h: surface ids start at 0")
