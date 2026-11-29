# local (163): Wi-Fi hotspot: every client fails with "authentication error" (WPA2 4-way
# handshake timeout). Android 17 gives the hotspot a random MAC address. The prima driver keeps
# beaconing and associating clients with its fixed address (client log: "Associated with
# d4:63:c6:9c:df:74"), while hostapd uses the random address of the interface (fe:cd:b6:..),
# so the client drops handshake message 1 and reports a wrong password. The athene tree turned
# this off with WIFI_HIDL_FEATURE_DISABLE_AP_MAC_RANDOMIZATION, which the AIDL Wi-Fi HAL of
# Android 17 no longer reads; the framework setting now lives in the Wi-Fi resources APK (an
# APEX), so it needs a runtime resource overlay. Run from /src.
import os

D = "device/motorola/athene/"
R = D + "rro_overlays/WifiOverlayAthene/"
files = {
    R + "Android.bp":
        '// local (163): hotspot MAC randomization off (prima)\n'
        'runtime_resource_overlay {\n'
        '    name: "WifiOverlayAthene",\n'
        '    product_specific: true,\n'
        '}\n',
    R + "AndroidManifest.xml":
        '<?xml version="1.0" encoding="utf-8"?>\n'
        '<!-- local (163) -->\n'
        '<manifest xmlns:android="http://schemas.android.com/apk/res/android"\n'
        '    package="org.lineageos.overlay.athene.wifi">\n'
        '    <application android:hasCode="false" />\n'
        '    <overlay android:targetPackage="com.android.wifi.resources"\n'
        '        android:targetName="WifiCustomization"\n'
        '        android:isStatic="true"\n'
        '        android:priority="0" />\n'
        '</manifest>\n',
    R + "res/values/config.xml":
        '<?xml version="1.0" encoding="utf-8"?>\n'
        '<resources>\n'
        '    <!-- local (163): prima beacons with its fixed address; a random hotspot MAC breaks\n'
        '         the WPA2 handshake -->\n'
        '    <bool name="config_wifi_ap_mac_randomization_supported">false</bool>\n'
        '</resources>\n',
}
for path, b in files.items():
    os.makedirs(os.path.dirname(path), exist_ok=True)
    if not os.path.exists(path) or open(path).read() != b:
        open(path, "w").write(b)

p = D + "device.mk"
s = open(p).read()
if "local (163)" in s:
    print("(163): already")
else:
    open(p, "w").write(s + "\n# local (163): hotspot MAC randomization off (prima)\n"
                       "PRODUCT_PACKAGES += \\\n"
                       "    WifiOverlayAthene\n")
    print("(163): ok")
