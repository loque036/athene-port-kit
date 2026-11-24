#!/usr/bin/env python3
# local (109): LOS 23 init takes the vendor init lib from soong_config libinit.vendor_init_lib; nothing maps
# TARGET_INIT_VENDOR_LIB to it any more -> libinit_athene not linked -> model "lineage_athene", no ro.hw.radio,
# no multisim / default_network / dalvik heap props. Set it explicitly (idempotent). Run from /src.
NL = chr(10)
b = "device/motorola/athene/BoardConfig.mk"
s = open(b).read()
if "# local (109)" in s:
    print("fix109: already")
else:
    s = s.rstrip(NL) + NL + NL + "# local (109): wire libinit_athene into init (LOS 23 select() on soong_config libinit.vendor_init_lib)" + NL + \
        "$(call soong_config_set,libinit,vendor_init_lib,//device/motorola/athene:libinit_athene)" + NL
    open(b, "w").write(s); print("fix109: appended")
