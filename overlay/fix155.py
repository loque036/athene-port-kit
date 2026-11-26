# local (155): battery current with Android's sign. The Qualcomm fuel gauge (qpnp-fg, 3.10
# kernel) reports current_now positive while discharging; Android expects negative, so battery
# apps showed charging while on battery (device test: "Positive while discharging").
# Ship the AOSP example health service with the sign flipped (overlay/fix155/main.cpp) instead
# of android.hardware.health-service.example. Same rc and VINTF entry, own binary name, labeled
# like the example in the device sepolicy.
# Run from /src.
import os, shutil, sys
sys.path.insert(0, "/jobs/overlay")
from fixlib24 import edit

src = "/jobs/overlay/fix155"
dst = "device/motorola/athene/health"
os.makedirs(dst, exist_ok=True)
for f in sorted(os.listdir(src)):
    a, b = os.path.join(src, f), os.path.join(dst, f)
    if not os.path.exists(b) or open(a, "rb").read() != open(b, "rb").read():
        shutil.copyfile(a, b)
        print("(155): copied %s" % f)

edit("155", "device/motorola/athene/device.mk",
     "    android.hardware.health-service.example \\\n",
     "    android.hardware.health-service.athene \\\n")

fc = "device/motorola/athene/sepolicy/legacy/file_contexts"
line = ("/(vendor|system/vendor)/bin/hw/android\\.hardware\\.health-service\\.athene"
        "    u:object_r:hal_health_default_exec:s0\n")
s = open(fc).read()
if line in s:
    print("(155): file_contexts already")
else:
    open(fc, "w").write(s + ("" if s.endswith("\n") else "\n") + "# local (155)\n" + line)
    print("(155): file_contexts ok")
