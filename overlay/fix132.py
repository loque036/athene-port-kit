# local (132): Wi-Fi driver start in chip mode 3.
# The prima/pronto driver is built into the 3.10 kernel and only initialises (creates wlan0/p2p0)
# when "sta" is written to /sys/module/wlan/parameters/fwpath. The AIDL wifi HAL writes it only
# in the V1 chip modes (changeFirmwareMode); with WIFI_HAL_INTERFACE_COMBINATIONS (fix 128) the
# chip runs in mode 3, nothing writes fwpath and the legacy HAL times out:
#   WifiHAL: Timed out wating on Driver ready ... / Failed to start legacy HAL: TIMED_OUT
# Fix: also switch the firmware to STA for every mode except V1 AP. Re-writing "sta" when the
# driver is already up is a no-op (tested on device).
# Run from /src.
import sys; sys.path.insert(0, "/jobs/overlay")
from fixlib24 import edit

edit("132", "hardware/interfaces/wifi/aidl/default/wifi_chip.cpp",
     "    if (mode_id == feature_flags::chip_mode_ids::kV1Sta) {\n"
     "        success = mode_controller_.lock()->changeFirmwareMode(IfaceType::STA);\n",
     "    // local (132): built-in prima only starts on a fwpath write; do it in mode 3 too\n"
     "    if (mode_id != feature_flags::chip_mode_ids::kV1Ap) {\n"
     "        success = mode_controller_.lock()->changeFirmwareMode(IfaceType::STA);\n",
     mark="local (132)")
