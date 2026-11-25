#!/usr/bin/env python3
"""Build the two recovery zips from update-binary.sh:
   athene-system-resize-<date>.zip   (stock -> 3392 MB system)
   athene-system-restore-<date>.zip  (back to the stock 2560 MB system)
usage: pack.py <outdir> [date]"""
import os, sys, time, zipfile

here = os.path.dirname(os.path.abspath(__file__))
out = sys.argv[1]
date = sys.argv[2] if len(sys.argv) > 2 else time.strftime("%Y%m%d")
src = open(os.path.join(here, "update-binary.sh"), newline="").read().replace("\r\n", "\n")
readme = open(os.path.join(here, "README.md"), newline="").read().replace("\r\n", "\n")
os.makedirs(out, exist_ok=True)
for mode in ("resize", "restore"):
    path = os.path.join(out, f"athene-system-{mode}-{date}.zip")
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        def add(name, data, exe=False):
            zi = zipfile.ZipInfo(name, date_time=(int(date[:4]), int(date[4:6]), int(date[6:8]), 0, 0, 0))
            zi.compress_type = zipfile.ZIP_DEFLATED
            zi.external_attr = ((0o100755 if exe else 0o100644) << 16)
            z.writestr(zi, data)
        add("META-INF/com/google/android/update-binary", src.replace("@MODE@", mode), exe=True)
        add("META-INF/com/google/android/updater-script", "# dummy: update-binary is a shell script\n")
        add("README.md", readme)
    print(path, os.path.getsize(path))
