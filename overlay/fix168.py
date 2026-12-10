# local (168): flashlight. Motorola's camera.msm8952.so is camera module API 2.3 without
# set_torch_mode, so the camera provider reports torch as unsupported and the flashlight tile
# is never available (Android 13 dropped the camera service's fallback that opened the camera
# with FLASH_MODE_TORCH). New vendor HAL module camera.athene (overlay/fix168/camera_wrapper.c),
# picked by ro.hardware.camera=athene: it passes everything through to camera.msm8952.so,
# reports API 2.4 and switches the flash LED through the qpnp flash LED driver (led:torch_0
# for the current, led:switch to fire it). Those nodes now belong to group camera, which the
# camera provider (user cameraserver) is in.
# Run from /src.
import os, shutil, sys
sys.path.insert(0, "/jobs/overlay")
from fixlib24 import edit

TAG = "168"
src = "/jobs/overlay/fix168"
dst = "device/motorola/athene/camera_wrapper"
os.makedirs(dst, exist_ok=True)
for f in sorted(os.listdir(src)):
    a, b = os.path.join(src, f), os.path.join(dst, f)
    if not os.path.exists(b) or open(a, "rb").read() != open(b, "rb").read():
        shutil.copyfile(a, b)
        print("(%s): copied %s" % (TAG, f))

edit(TAG, "device/motorola/athene/device.mk",
     "PRODUCT_VENDOR_PROPERTIES += ro.hardware.egl=adreno\n",
     "PRODUCT_VENDOR_PROPERTIES += ro.hardware.egl=adreno\n"
     "# local (168): camera HAL wrapper with torch support\n"
     "PRODUCT_PACKAGES += camera.athene\n"
     "PRODUCT_VENDOR_PROPERTIES += ro.hardware.camera=athene\n")

# torch_1 since (171): the torch strength sets both torch channels
for led in ("led:switch", "led:torch_0", "led:torch_1"):
    edit(TAG, "device/motorola/athene/rootdir/etc/init.qcom.rc",
         "    chown system system /sys/class/leds/%s/brightness\n" % led,
         "    # local (168): group camera for the flashlight in the camera HAL wrapper\n"
         "    chown system camera /sys/class/leds/%s/brightness\n" % led)
