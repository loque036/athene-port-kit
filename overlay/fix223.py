#!/usr/bin/env python3
# local (223): stock Motorola camera sounds.
# Moto Camera has no shutter sounds of its own: the camera service plays
# /product/media/audio/ui/camera_click.ogg for photos (and camera_focus.ogg), and the app plays
# VideoRecord.ogg / VideoStop.ogg for video, so on this ROM it sounded like LineageOS. The stock
# Moto G4 firmware (Android 8.1) has its own versions of these four files (none matches any
# AOSP/LineageOS variant). They replace the LineageOS ones in the build tree before the build:
#   effects/ogg/camera_focus.ogg, effects/material/ogg/{camera_click,VideoRecord,VideoStop}.ogg
#   (frameworks/base/data/sounds, installed by AudioPackage14.mk)
# camera_click.ogg is also the screenshot sound, as on stock.
# Input (not in this repo, proprietary): the four files from the stock system image
# (/system/media/audio/ui), by default in /storage/athene/stock-o-extract/sounds
# (override: STOCK_SOUNDS=...); e.g. debugfs -R "dump /media/audio/ui/camera_click.ogg ..." system.ext4.
# Without them the LineageOS sounds stay. Run from /src. Idempotent.
import hashlib
import os
import shutil
import sys

SRC = os.environ.get("STOCK_SOUNDS", "/storage/athene/stock-o-extract/sounds")
BASE = "frameworks/base/data/sounds/effects/"
FILES = {
    "camera_click.ogg": BASE + "material/ogg/camera_click.ogg",
    "VideoRecord.ogg": BASE + "material/ogg/VideoRecord.ogg",
    "VideoStop.ogg": BASE + "material/ogg/VideoStop.ogg",
    "camera_focus.ogg": BASE + "ogg/camera_focus.ogg",
}


def sha(p):
    return hashlib.sha256(open(p, "rb").read()).hexdigest()


missing = [f for f in FILES if not os.path.isfile(os.path.join(SRC, f))]
if missing:
    print("(223): stock sounds not found in %s (%s), LineageOS sounds stay" % (SRC, ", ".join(missing)))
    sys.exit(0)

done = 0
for name, dst in FILES.items():
    if not os.path.isfile(dst):
        print("!!! PATCH FAILED: (223) %s missing" % dst)
        sys.exit(1)
    src = os.path.join(SRC, name)
    if sha(src) == sha(dst):
        continue
    shutil.copyfile(src, dst)
    done += 1
print("(223): stock camera sounds: %d replaced, %d already" % (done, len(FILES) - done))
