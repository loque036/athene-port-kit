# Video chip (Venus): OpenMAX codecs of CM 11 on our kernel's driver (patches/hardware_qcom_media).
# Its firmware comes with the camera files (scripts/athene-cm11-camera-files.sh).
PRODUCT_PACKAGES += \
    libc2dcolorconvert \
    libdivxdrmdecrypt \
    libOmxCore \
    libOmxVdec \
    libOmxVenc \
    libstagefrighthw

PRODUCT_COPY_FILES += \
    $(LOCAL_PATH)/configs/media_profiles.xml:system/etc/media_profiles.xml
