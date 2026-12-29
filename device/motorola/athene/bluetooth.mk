# Bluetooth: part of the Wi-Fi chip (WCN36xx), reached over shared memory (/dev/smd2 and /dev/smd3).
# The CM 11 driver library starts the chip itself, see patches/hardware_qcom_bt
PRODUCT_PACKAGES += \
    libbt-vendor

PRODUCT_COPY_FILES += \
    frameworks/native/data/etc/android.hardware.bluetooth.xml:system/etc/permissions/android.hardware.bluetooth.xml \
    frameworks/native/data/etc/android.hardware.bluetooth_le.xml:system/etc/permissions/android.hardware.bluetooth_le.xml

PRODUCT_PROPERTY_OVERRIDES += \
    qcom.bluetooth.soc=smd \
    ro.qualcomm.bt.hci_transport=smd
