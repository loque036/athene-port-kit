# local (137): Bluetooth OPP UI activities are shipped disabled and nothing enables them.
# BluetoothOppService.start() only enables the provider, receiver and transfer activities. The
# launcher (share target "Bluetooth"), BtEnable/BtEnabling/BtError activities stay
# android:enabled="false", so "Share via Bluetooth" is missing and an OPP send with BT off
# crashes com.android.bluetooth (ActivityNotFoundException for BluetoothOppBtEnableActivity).
# Verified on device 2026-11-24: after `pm enable` of the launcher a share to a paired PC works.
# Fix: ship these four activities enabled (they check the OPP profile state themselves).
# The activities are declared twice: in the app manifest and in BluetoothLib's
# LibAndroidManifest.xml. Both must match, or manifest-merger fails with
# "Attribute activity#...@enabled value=(true) ... add tools:replace" (build run 14).
# Run from /src.
CLASSES = ["BluetoothOppLauncherActivity", "BluetoothOppBtEnableActivity",
           "BluetoothOppBtErrorActivity", "BluetoothOppBtEnablingActivity"]
D = "packages/modules/Bluetooth/android/app/"
for p in [D + "AndroidManifest.xml", D + "LibAndroidManifest.xml"]:
    s = open(p).read()
    orig = s
    for cls in CLASSES:
        head = "<activity android:name=\"com.android.bluetooth.opp.%s\"" % cls
        i = s.find(head)
        if i < 0:
            print("!!! PATCH FAILED: (137) %s not found in %s" % (cls, p)); continue
        j = s.find(">", i)
        block = s[i:j]
        if "android:enabled=\"false\"" not in block:
            print("(137): already %s (%s)" % (cls, p.rsplit("/", 1)[1])); continue
        s = s[:i] + block.replace("android:enabled=\"false\"", "android:enabled=\"true\"", 1) + s[j:]
        print("(137): ok %s (%s)" % (cls, p.rsplit("/", 1)[1]))
    if s != orig:
        open(p, "w").write(s)
