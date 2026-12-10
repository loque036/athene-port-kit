# local (214): chop-chop (Moto Actions) vibrated but no longer turned the flashlight on, and Moto
# Actions crashed: "Can't open flash device", EACCES on /sys/class/leds/led:switch/brightness.
# Its TorchAction wrote the flash LED sysfs nodes itself (FlashDevice); since the flashlight goes
# through the camera HAL (168, 171) those nodes are for the camera provider only. TorchAction now
# toggles the flashlight with CameraManager.setTorchMode, like the quick settings tile, so the tile
# and the brightness level stay in sync too (overlay/fix214/TorchAction.java).
# Run from /src.
import os, shutil, sys

src = "/jobs/overlay/fix214/TorchAction.java"
dst = "device/motorola/athene/MotoActions/src/com/moto/actions/actions/TorchAction.java"

if not os.path.exists(dst):
    print("!!! PATCH FAILED: (214) %s missing" % dst)
    sys.exit(1)
cur = open(dst).read()
if "local (214)" not in cur and "mFlashDevice.setFlashMode(" not in cur:
    print("!!! PATCH FAILED: (214) %s is not the expected TorchAction" % dst)
    sys.exit(1)
if open(src, "rb").read() != open(dst, "rb").read():
    shutil.copyfile(src, dst)
    print("(214): TorchAction uses CameraManager.setTorchMode")
else:
    print("(214): already %s" % dst)
