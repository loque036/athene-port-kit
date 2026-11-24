# local (107): A16 isolated vendor namespace: Qualcomm blobs link system libs that are vendor_available but had no
# vendor variant installed. liblbs_core.so needs libsqlite.so -> vendor.qti.gnss@1.0-impl fails to load ->
# IGnss/default never registers -> system_server main thread waits forever in GnssNative.native_class_init_once
# (LocationManagerService boot phase) -> watchdog kill every ~90 s (logcat fix 106, 2026-11-19).
# libcneapiclient.so needs libnetutils.so (data/CNE). Install the .vendor variants. Run from /src.
NL = chr(10)
d = "device/motorola/athene/device.mk"
s = open(d).read()
if "local (107)" in s:
    print("(local (107)): already")
else:
    s += (NL + "# local (107): vendor variants of vendor_available system libs used by Qualcomm blobs (A16 isolated vendor ns)" + NL +
          "PRODUCT_PACKAGES += libsqlite.vendor libnetutils.vendor" + NL)
    open(d, "w").write(s)
    print("(local (107)): ok")
