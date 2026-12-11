#!/usr/bin/env python3
# local (221): Moto Camera offered video sizes the phone cannot record (3264x2448, 3264x1836,
# 2592x1944, shown as 2448p, 1836p, 1944p) and refused to start recording at them ("microphone is
# being used by another app": the app shows that for any MediaRecorder.start() failure).
# Camera2Client lists every camera output size up to max width x max height of all video encoder
# caps in media_profiles_vendor.xml (Parameters::initialize). The generic msm8952 file has an hevc
# cap of 3840x2160, but the msm8952 video core has no HEVC encoder at all (media_codecs_8952.xml:
# HEVC decoder only), so the bound was 3840x2160 instead of the 1920x1088 of h264 (177) and m4v.
# The hevc cap is disabled now (MediaProfiles skips caps with enabled="false"), so Camera1 apps
# get video sizes up to 1080p. Run from /src. Idempotent.
import re
import sys

PATH = "device/motorola/athene/configs/media/media_profiles_vendor.xml"
with open(PATH, newline="") as f:
    s = f.read()

if '<VideoEncoderCap name="hevc" enabled="false"' in s:
    print("(221): already applied")
    sys.exit(0)
s, n = re.subn(r'<VideoEncoderCap name="hevc" enabled="true"',
               '<VideoEncoderCap name="hevc" enabled="false"', s)
if n != 1:
    print("!!! PATCH FAILED: (221) hevc VideoEncoderCap not found")
    sys.exit(1)
with open(PATH, "w", newline="") as f:
    f.write(s)
print("(221): hevc video encoder cap disabled (no HEVC encoder on msm8952)")
