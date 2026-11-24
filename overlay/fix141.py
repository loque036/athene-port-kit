# local (141): stop shipping android.hardware.drm@1.0-service.
# Fix 138 made the device manifest declare only what exists (drm @1.2 widevine). The legacy
# @1.0 service registers IDrmFactory/default, which is no longer declared, so it aborts:
#   Service android.hardware.drm@1.0::IDrmFactory/default must be in VINTF manifest
# and init restarts it every few seconds. Nothing needs it: widevine is its own @1.2 service and
# clearkey is the AIDL android.hardware.drm-service.clearkey on A17. Remove the service package
# (the -impl passthrough lib stays, it is inert without the service).
# Run from /src.
p = "device/motorola/athene/hidl.mk"
s = open(p).read()
old = ("# DRM\nPRODUCT_PACKAGES += \\\n"
       "    android.hardware.drm@1.0-impl \\\n"
       "    android.hardware.drm@1.0-service\n")
new = ("# DRM\n# local (141): drm@1.0-service removed (default instance not declared, aborts)\n"
       "PRODUCT_PACKAGES += \\\n"
       "    android.hardware.drm@1.0-impl\n")
if "local (141)" in s:
    print("(141): already")
elif s.count(old) != 1:
    print("!!! PATCH FAILED: (141) %s" % p)
else:
    open(p, "w").write(s.replace(old, new))
    print("(141): ok")
