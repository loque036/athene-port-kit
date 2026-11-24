# local (123): install the display-config lib that fix 116 made the QTI power HAL link. Run from /src.
# The lib lives in the commonsys-intf/display Soong namespace; export that namespace to Make
# (as upstream does for QSSI platforms) so the HAL dependency gets installed.
p = "device/motorola/athene/device.mk"
s = open(p).read()
old = ("\n# local (123): runtime dependency of the QTI power HAL (fix 116)\n"
       "PRODUCT_PACKAGES += vendor.qti.hardware.display.config-V12-ndk.vendor\n")
new = ("\n# local (123b): runtime dependency of the QTI power HAL (fix 116)\n"
       "PRODUCT_SOONG_NAMESPACES += vendor/qcom/opensource/commonsys-intf/display\n")
t = s.replace(old, "")
if new not in t:
    t = t + new
if t != s:
    open(p, "w").write(t)
    print("(123): ok")
else:
    print("(123): already")
