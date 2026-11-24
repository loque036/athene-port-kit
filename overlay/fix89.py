# local (89): Android 16 dropped the HIDL vibrator 1.0 HAL -> LineageOS AIDL legacy wrapper around
# libhardware vibrator.default (timed_output on the 3.10 kernel). Run from /src, after gen-fcm.
import re
BS = chr(92)

p = "device/motorola/athene/hidl.mk"
lines = open(p).read().split("\n")
out, i, state = [], 0, "missing"
while i < len(lines):
    l = lines[i]
    if l.strip() == "android.hardware.vibrator@1.0-impl " + BS and i + 1 < len(lines) \
            and lines[i + 1].strip() == "android.hardware.vibrator@1.0-service":
        out.append("    android.hardware.vibrator-service.legacy " + BS)
        out.append("    vibrator.default  # local (89)")
        i += 2
        state = "ok"
        continue
    if "vibrator-service.legacy" in l and state == "missing":
        state = "already"
    out.append(l)
    i += 1
open(p, "w").write("\n".join(out))
print("vibrator (89) hidl.mk:", state if state != "missing" else "!!! PATCH FAILED: (89) hidl.mk")

hidl_vib = re.compile(r'\n[ \t]*<hal format="hidl"[^>]*>\s*<name>android\.hardware\.vibrator</name>.*?</hal>', re.S)
for f in ["device/motorola/athene/configs/hidl/manifest.xml",
          "device/motorola/athene/configs/hidl/athene_framework_matrix.xml"]:
    try:
        s = open(f).read()
    except FileNotFoundError:
        print("vibrator (89):", f, "not present")
        continue
    s2 = hidl_vib.sub("", s, count=1)
    if s2 != s:
        open(f, "w").write(s2)
        print("vibrator (89):", f.split("/")[-1], "HIDL entry removed")
    elif hidl_vib.search(s):
        print("!!! PATCH FAILED: (89)", f)
    else:
        print("vibrator (89):", f.split("/")[-1], "already")
