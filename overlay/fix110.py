#!/usr/bin/env python3
# local (110): athene is micro-USB: no /sys/class/typec -> example AIDL USB HAL reports NO ports -> framework has
# no data role -> Settings greys out every USB mode (File transfer/PTP/MIDI/tethering). Report one fixed
# device-mode port when no Type-C port exists (idempotent). Run from /src.
import sys
NL = chr(10)
f = "hardware/interfaces/usb/aidl/default/Usb.cpp"
s = open(f).read()
if "local (110)" in s:
    print("fix110: already"); sys.exit(0)
old = "    Status result = getTypeCPortNamesHelper(&names);" + NL + "    int i = -1;" + NL
if s.count(old) != 1:
    sys.exit("fix110: anchor count %d" % s.count(old))
new = old + NL.join([
"    if (result != Status::SUCCESS || names.empty()) {",
"        // local (110): micro-USB, no Type-C class: one fixed sink/device/UFP port",
"        currentPortStatus->resize(1);",
"        PortStatus &p = (*currentPortStatus)[0];",
"        p.portName = \"port0\";",
"        p.currentPowerRole = PortPowerRole::SINK;",
"        p.currentDataRole = PortDataRole::DEVICE;",
"        p.currentMode = PortMode::UFP;",
"        p.canChangeMode = false;",
"        p.canChangeDataRole = false;",
"        p.canChangePowerRole = false;",
"        p.supportedModes.push_back(PortMode::UFP);",
"        p.usbDataStatus.push_back(UsbDataStatus::ENABLED);",
"        return Status::SUCCESS;",
"    }",
""])
open(f, "w").write(s.replace(old, new)); print("fix110: patched")
