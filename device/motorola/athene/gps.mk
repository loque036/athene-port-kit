# GPS: the modem must run for it (modem/), the driver is in gps/
PRODUCT_PACKAGES += \
    gps.msm8916 \
    modem_start

PRODUCT_COPY_FILES += \
    $(LOCAL_PATH)/configs/gps.conf:system/etc/gps.conf \
    frameworks/native/data/etc/android.hardware.location.gps.xml:system/etc/permissions/android.hardware.location.gps.xml
