# local (215): video recording stuck at 0:00. The video core (venus) firmware is loaded when the
# first video session opens. The kernel first looks in firmware_class.path
# (/vendor/firmware_mnt/image, no venus there) and then asks ueventd, which sometimes cannot
# open the loading node of one piece ("couldn't open firmware loading fd for venus.b03"); the
# kernel then waits 60 s, the load fails, the encoder cannot be created and MediaRecorder.start
# hangs (tested: 60 s binder call, empty video file). The kernel's own search list also has
# /lib/firmware: a root symlink /lib/firmware -> /system/vendor/firmware lets the kernel load
# the venus pieces (and the other /vendor/firmware files) directly. Files in the firmware
# partition still win (firmware_class.path is searched first).
# Run from /src, after fix184.py (sepolicy/athene-local4).
import os, shutil, sys
sys.path.insert(0, "/jobs/overlay")
from fixlib24 import edit

TAG = "215"
edit(TAG, "device/motorola/athene/BoardConfig.mk",
     "    /vendor/firmware_mnt:/firmware\n",
     "    /vendor/firmware_mnt:/firmware \\\n"
     "    /system/vendor/firmware:/lib/firmware\n",
     mark="/system/vendor/firmware:/lib/firmware")
P = "device/motorola/athene/sepolicy/athene-local4"
if not os.path.isdir(P):
    raise SystemExit("!!! PATCH FAILED: (%s) %s missing (184 not applied?)" % (TAG, P))
a, b = "/jobs/overlay/fix215/athene_fwload.te", P + "/athene_fwload.te"
if not os.path.exists(b) or open(a).read() != open(b).read():
    shutil.copy(a, b)
    print("(%s): policy copied" % TAG)
else:
    print("(%s): policy already" % TAG)
