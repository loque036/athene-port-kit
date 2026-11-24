# local (137): Bluetooth OPP UI activities are shipped disabled and nothing enables them.
# BluetoothOppService.start() only enables the provider, receiver and transfer activities. The
# launcher (share target "Bluetooth"), BtEnable/BtEnabling/BtError activities stay
# android:enabled="false", so "Share via Bluetooth" is missing and an OPP send with BT off
# crashes com.android.bluetooth (ActivityNotFoundException for BluetoothOppBtEnableActivity).
# Verified on device 2026-11-24: after `pm enable` of the launcher a share to a paired PC works.
# Fix: ship these four activities enabled (they check the OPP profile state themselves).
# Run from /src.
import sys; sys.path.insert(0, "/jobs/overlay")
from fixlib24 import edit
p = "packages/modules/Bluetooth/android/app/AndroidManifest.xml"
s = open(p).read()
for cls in ["BluetoothOppLauncherActivity", "BluetoothOppBtEnableActivity",
            "BluetoothOppBtErrorActivity", "BluetoothOppBtEnablingActivity"]:
    head = "<activity android:name=\"com.android.bluetooth.opp.%s\"" % cls
    i = s.find(head)
    j = s.find(">", i)
    block = s[i:j]
    if i < 0:
        print("!!! PATCH FAILED: (137) %s not found" % cls); continue
    if "android:enabled=\"false\"" not in block:
        print("(137): already %s" % cls); continue
    s = s[:i] + block.replace("android:enabled=\"false\"", "android:enabled=\"true\"", 1) + s[j:]
    print("(137): ok %s" % cls)
open(p, "w").write(s) if open(p).read() != s else None
