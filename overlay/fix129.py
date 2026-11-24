# local (129): wpa_supplicant is AIDL on A14+ and the framework starts it lazily through
# servicemanager -> init needs "interface aidl ...ISupplicant/default" on the service.
# The device rc only declared the old HIDL supplicant@1.x names, so it could never be started.
# Run from /src.
import sys; sys.path.insert(0, "/jobs/overlay")
from fixlib24 import edit
edit("129", "device/motorola/athene/rootdir/etc/init.qcom.rc",
     "    interface android.hardware.wifi.supplicant@1.0::ISupplicant default\n"
     "    interface android.hardware.wifi.supplicant@1.1::ISupplicant default\n"
     "    interface android.hardware.wifi.supplicant@1.2::ISupplicant default\n",
     "    # local (129): AIDL supplicant (lazy start via servicemanager)\n"
     "    interface aidl android.hardware.wifi.supplicant.ISupplicant/default\n",
     mark="local (129)")
