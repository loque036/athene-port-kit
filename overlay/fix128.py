# local (128): Wi-Fi chip mode id mismatch. Run from /src.
# Without WIFI_HAL_INTERFACE_COMBINATIONS the AIDL wifi HAL offers V1 modes (0 = STA, 1 = AP).
# After the first successful start it reloads the driver's concurrency matrix and renames the
# mode to 3 (kV3); the framework caches that as wifi_static_chip_info. On every later HAL start
# the chip offers 0/1 again, the framework asks for 3 -> configureChip ERROR_INVALID_ARGS ->
# Wi-Fi never comes up. Declaring the combinations makes the HAL use mode 3 from the start.
# Prima/pronto: 1 STA + 1 P2P, or 1 AP on its own.
import sys; sys.path.insert(0, "/jobs/overlay")
from fixlib24 import edit
edit("128", "device/motorola/athene/BoardConfig.mk",
     "WIFI_HIDL_FEATURE_DISABLE_AP_MAC_RANDOMIZATION := true\n",
     "WIFI_HIDL_FEATURE_DISABLE_AP_MAC_RANDOMIZATION := true\n"
     "# local (128): use chip mode 3 from the start (matches the driver-reported matrix)\n"
     "WIFI_HAL_INTERFACE_COMBINATIONS := {{{STA}, 1}, {{P2P}, 1}}, {{{AP}, 1}}\n",
     mark="local (128)")
