# local (120): Android 17 ueventd no longer reads /vendor/ueventd.rc. Run from /src.
from fixlib24 import edit
edit("120", "device/motorola/athene/rootdir/Android.mk",
     "LOCAL_SRC_FILES    := etc/ueventd.qcom.rc\nLOCAL_MODULE_PATH  := $(TARGET_OUT_VENDOR)\n",
     "LOCAL_SRC_FILES    := etc/ueventd.qcom.rc\nLOCAL_MODULE_PATH  := $(TARGET_OUT_VENDOR_ETC)\n")
