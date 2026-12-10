# local (81): A15 gen_build_prop only accepts product-config keys as overrides (line-based, idempotent)
import re
p = "device/motorola/athene/lineage_athene.mk"
out = []
for l in open(p).read().split("\n"):
    t = l.strip()
    if t.startswith("PRIVATE_BUILD_DESC="): l = l.replace("PRIVATE_BUILD_DESC=", "BuildDesc=")
    elif t.startswith("PRODUCT_NAME=\"athene\""): l = l.replace("PRODUCT_NAME=", "DeviceProduct=")
    elif t.startswith("TARGET_DEVICE=\"athene\""): l = "\tDeviceName=\"athene\""
    elif t.startswith("DEVICE_MAINTAINERS="): continue
    out.append(l)
s = "\n".join(out)
open(p).read() == s or open(p, "w").write(s)
ok = all(k in s for k in ("BuildDesc=", "DeviceProduct=", "DeviceName=\"athene\"\n")) and "PRIVATE_BUILD_DESC" not in s and "DEVICE_MAINTAINERS" not in s
print("buildprop (81):", "ok" if ok else "!!! PATCH FAILED: (81)")
# (81b) device.mk BUILD_UTC_DATE=0 override is not a product-config key either
p = "device/motorola/athene/device.mk"
s = open(p).read()
# Only an uncommented line may be replaced: the old str.replace also matched the text inside its own
# comment, so every build added one more "# local (81b) dropped: " prefix and changed device.mk.
# Collapse those repeats first.
s = re.sub(r"^(# local \(81b\) dropped: )+", "# local (81b) dropped: ", s, flags=re.M)
s = re.sub(r"^PRODUCT_BUILD_PROP_OVERRIDES \+= BUILD_UTC_DATE=0$", "# local (81b) dropped: PRODUCT_BUILD_PROP_OVERRIDES += BUILD_UTC_DATE=0", s, flags=re.M)
open(p).read() == s or open(p, "w").write(s)
print("buildprop (81b):", "!!! PATCH FAILED: (81b)" if "\nPRODUCT_BUILD_PROP_OVERRIDES += BUILD_UTC_DATE" in s else "ok")
