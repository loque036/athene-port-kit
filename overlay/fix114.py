#!/usr/bin/env python3
# local (114): LOS 24 dropped doze_settings_help_title/_text from packages/resources/devicesettings -> Doze javac
# "cannot find symbol". Define them in the device Doze app's own strings (text from LOS 23.2). Idempotent.
import sys
NL = chr(10)
f = "device/motorola/athene/doze/res/values/strings_local.xml"
s = open(f).read()
if "doze_settings_help_text" in s:
    print("fix114: already"); sys.exit(0)
add = NL.join([
    "    <!-- local (114): removed from packages/resources/devicesettings in LOS 24 -->",
    "    <string name=\"doze_settings_help_title\">Help</string>",
    "    <string name=\"doze_settings_help_text\">These features use sensor events to launch a doze notification pulse. The chosen sensor is only enabled when the device receives a notification, this helps to reduce battery usage. There is also an option to enable the chosen sensor as soon as the screen turns off, this will cause higher battery usage.</string>",
    ""])
if s.count("</resources>") != 1:
    sys.exit("fix114: anchor")
open(f, "w").write(s.replace("</resources>", add + "</resources>")); print("fix114: patched")
