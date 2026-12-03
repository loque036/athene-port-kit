#!/usr/bin/env python3
# local (177): camcorder profiles that match the hardware.
#
# device/motorola/athene/configs/media/media_profiles_vendor.xml is a generic msm8952 file:
#  - "high", "timelapsehigh", "2160p" and "timelapse2160p" ask for 3840x2160 H.264, but the
#    msm8952 video encoder stops at 1920x1920 ("Unsupported video resolution ... max (1920)x(1920)"),
#    so MediaRecorder.prepare fails for CamcorderProfile.QUALITY_HIGH / 2160p.
#  - "480p" asks for 720x480, which neither camera offers (they have 640x480).
#  - the h264 VideoEncoderCap advertises 3840x2160.
# 2160p profiles are dropped, "high"/"timelapsehigh" become 1080p (the encoder's real maximum),
# 480p becomes 640x480 and the h264 cap ends at 1920x1088. Idempotent.
import re
import sys

PATH = "device/motorola/athene/configs/media/media_profiles_vendor.xml"

with open(PATH, newline="") as f:
    s = f.read()

if 'quality="2160p"' not in s and 'quality="timelapse2160p"' not in s:
    print("fix177: already applied")
    sys.exit(0)

counts = {"drop": 0, "high": 0, "480p": 0}


def fix_profile(m):
    blk, q = m.group(0), m.group(2)
    if q in ("2160p", "timelapse2160p"):
        counts["drop"] += 1
        return ""
    if q in ("high", "timelapsehigh"):
        blk, n = re.subn(r'bitRate="42000000"(\s+)width="3840"(\s+)height="2160"',
                         r'bitRate="20000000"\1width="1920"\2height="1080"', blk)
        counts["high"] += n
    elif q == "480p":
        blk, n = re.subn(r'width="720"(\s+)height="480"', r'width="640"\1height="480"', blk)
        counts["480p"] += n
    return blk


s = re.sub(r'(\r?\n[ \t]*<EncoderProfile quality="([a-z0-9]+)"[^>]*>.*?</EncoderProfile>[ \t]*)',
           fix_profile, s, flags=re.S)
s, cap = re.subn(r'(<VideoEncoderCap name="h264".*?maxFrameWidth=")3840(".*?maxFrameHeight=")2160"',
                 r'\g<1>1920\g<2>1088"', s, count=1, flags=re.S)

print("fix177: dropped %d, high->1080p %d, 480p->640x480 %d, h264 cap %d"
      % (counts["drop"], counts["high"], counts["480p"], cap))
if (counts["drop"], counts["high"], counts["480p"], cap) != (4, 3, 2, 1):
    print("!!! PATCH FAILED: (177)")
    sys.exit(1)

with open(PATH, "w", newline="") as f:
    f.write(s)
