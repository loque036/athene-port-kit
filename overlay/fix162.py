# local (162): the XT1622 has no fingerprint sensor, but the athene tree declares
# android.hardware.fingerprint for every model (the XT1642/XT1643 have one). Only on the XT1622
# (bootloader SKU, ro.boot.hardware.sku), init bind-mounts a file with <unavailable-feature>
# over the fingerprint permissions file before system_server reads it, so apps and Settings no
# longer offer fingerprint unlock. Other models keep the feature. Run from /src.
import os

D = "device/motorola/athene/"
x = D + "configs/permissions/athene_no_fingerprint.xml"
rc = D + "rootdir/etc/init.athene.sku.rc"
os.makedirs(os.path.dirname(x), exist_ok=True)
os.makedirs(os.path.dirname(rc), exist_ok=True)
body = ('<?xml version="1.0" encoding="utf-8"?>\n'
        '<!-- local (162): XT1622 has no fingerprint sensor (bind-mounted by init.athene.sku.rc) -->\n'
        '<permissions>\n'
        '    <unavailable-feature name="android.hardware.fingerprint" />\n'
        '</permissions>\n')
rcbody = ('# local (162): model-specific features, by bootloader SKU\n'
          'on post-fs && property:ro.boot.hardware.sku=XT1622\n'
          '    mount none /vendor/etc/athene/no_fingerprint.xml '
          '/vendor/etc/permissions/android.hardware.fingerprint.xml bind\n')
for path, b in ((x, body), (rc, rcbody)):
    if not os.path.exists(path) or open(path).read() != b:
        open(path, "w").write(b)

p = D + "device.mk"
s = open(p).read()
if "local (162)" in s:
    print("(162): already")
else:
    open(p, "w").write(s + "\n# local (162): no fingerprint feature on the XT1622\n"
                       "PRODUCT_COPY_FILES += \\\n"
                       "    device/motorola/athene/configs/permissions/athene_no_fingerprint.xml:"
                       "$(TARGET_COPY_OUT_VENDOR)/etc/athene/no_fingerprint.xml \\\n"
                       "    device/motorola/athene/rootdir/etc/init.athene.sku.rc:"
                       "$(TARGET_COPY_OUT_VENDOR)/etc/init/init.athene.sku.rc\n")
    print("(162): ok")
