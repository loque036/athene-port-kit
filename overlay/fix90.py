# local (90): LineageOS 23 hardware/qcom-caf/common defines mkdir modules vendor_firmware_mnt_mountpoint and
# vendor_dsp_mountpoint; the device Android.mk rules for the same dirs -> "overriding commands for target".
# Drop the device rules for those two, install the Lineage modules instead, keep the fsg rule. Run from /src.
import re
p = "device/motorola/athene/Android.mk"
s = open(p).read()
orig = s
for var in ["FIRMWARE_MOUNT_POINT", "DSP_MOUNT_POINT"]:
    s = re.sub(r"\n%s := [^\n]*\n\$\(%s\):[^\n]*\n\t[^\n]*\n\t[^\n]*\n" % (var, var), "\n", s, count=1)
s = s.replace("ALL_DEFAULT_INSTALLED_MODULES += $(FIRMWARE_MOUNT_POINT) $(DSP_MOUNT_POINT) $(FSG_MOUNT_POINT)",
              "ALL_DEFAULT_INSTALLED_MODULES += $(FSG_MOUNT_POINT)  # local (90)")
if s != orig:
    open(p, "w").write(s)
    print("mountpoints (90) Android.mk: ok")
elif "# local (90)" in s:
    print("mountpoints (90) Android.mk: already")
else:
    print("!!! PATCH FAILED: (90) Android.mk")
if "FIRMWARE_MOUNT_POINT" in s or "DSP_MOUNT_POINT" in s:
    print("!!! PATCH FAILED: (90) Android.mk still has FIRMWARE/DSP rules")

d = "device/motorola/athene/device.mk"
t = open(d).read()
if "vendor_firmware_mnt_mountpoint" not in t:
    t += "\n# local (90): Lineage mkdir modules for /vendor/firmware_mnt and /vendor/dsp\nPRODUCT_PACKAGES += vendor_firmware_mnt_mountpoint vendor_dsp_mountpoint\n"
    open(d, "w").write(t)
    print("mountpoints (90) device.mk: ok")
else:
    print("mountpoints (90) device.mk: already")
