# local (225): Camera1 video sizes in 16:9 (plus 480p).
# Moto Camera builds its video list from the camera's video sizes and showed two "1080p" entries:
# "1080p" = 1440x1080 (4:3, Motorola's EQU_FHD) and "1080p Full HD" = 1920x1080; 1280x960 is
# offered as well. Wanted: 480p, 720p and 1080p, wide where the camera can. The 4:3 sizes above
# 480p (1440x1080, 1280x960) are dropped from the Camera1 video sizes (video-size-values), so
# 1080p is 1920x1080 and 720p is 1280x720. 480p stays 640x480: the camera has no 16:9 output
# below 720p. Photo and preview sizes are not changed. 60 fps is not possible: the camera's AE
# target fps ranges stop at 30 and it has no high-speed video configurations.
# Run from /src. Idempotent.
import sys

P = "frameworks/av/services/camera/libcameraservice/api1/client2/Parameters.cpp"
s = open(P).read()
OLD = """    res = getFilteredSizes(
        VIDEO_SIZE_LOWER_BOUND, videoSizeUpperBound, &availableVideoSizes);
    if (res != OK) return res;
"""
NEW = """    res = getFilteredSizes(
        VIDEO_SIZE_LOWER_BOUND, videoSizeUpperBound, &availableVideoSizes);
    if (res != OK) return res;
    // local (225): no 4:3 video sizes above 480p (1440x1080 and 1280x960 next to 1080p/720p)
    for (size_t i = availableVideoSizes.size(); i > 0; i--) {
        const Size &v = availableVideoSizes[i - 1];
        if (v.height > 480 && v.width * 3 == v.height * 4) {
            availableVideoSizes.removeAt(i - 1);
        }
    }
"""
if "local (225)" in s:
    print("(225): already %s" % P)
elif s.count(OLD) != 1:
    print("!!! PATCH FAILED: (225) %s" % P)
    sys.exit(1)
else:
    open(P, "w").write(s.replace(OLD, NEW))
    print("(225): Parameters.cpp: no 4:3 video sizes above 480p")
