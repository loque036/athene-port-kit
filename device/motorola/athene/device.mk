LOCAL_PATH := device/motorola/athene

PRODUCT_AAPT_CONFIG := normal hdpi xhdpi xxhdpi
PRODUCT_AAPT_PREF_CONFIG := xxhdpi
PRODUCT_CHARACTERISTICS := nosdcard

DEVICE_PACKAGE_OVERLAYS += $(LOCAL_PATH)/overlay

# Start files. The ramdisk names come from androidboot.hardware=qcom
PRODUCT_COPY_FILES += \
    $(LOCAL_PATH)/rootdir/fstab.qcom:root/fstab.qcom \
    $(LOCAL_PATH)/rootdir/init.qcom.rc:root/init.qcom.rc \
    $(LOCAL_PATH)/rootdir/init.qcom.usb.rc:root/init.qcom.usb.rc \
    $(LOCAL_PATH)/rootdir/ueventd.qcom.rc:root/ueventd.qcom.rc

PRODUCT_COPY_FILES += \
    frameworks/native/data/etc/android.hardware.touchscreen.multitouch.jazzhand.xml:system/etc/permissions/android.hardware.touchscreen.multitouch.jazzhand.xml

# USB: accessories, and devices on an OTG cable
PRODUCT_COPY_FILES += \
    frameworks/native/data/etc/android.hardware.usb.accessory.xml:system/etc/permissions/android.hardware.usb.accessory.xml \
    frameworks/native/data/etc/android.hardware.usb.host.xml:system/etc/permissions/android.hardware.usb.host.xml

# Graphics
$(call inherit-product, device/motorola/athene/gpu.mk)

# GPS and the modem
$(call inherit-product, device/motorola/athene/gps.mk)
$(call inherit-product, device/motorola/athene/ril.mk)
$(call inherit-product, device/motorola/athene/camera.mk)
$(call inherit-product, device/motorola/athene/video.mk)

# Wi-Fi
$(call inherit-product, device/motorola/athene/wifi.mk)

# Sound
$(call inherit-product, device/motorola/athene/audio.mk)
$(call inherit-product, device/motorola/athene/fm.mk)

# Bluetooth
$(call inherit-product, device/motorola/athene/bluetooth.mk)

# Sensors
$(call inherit-product, device/motorola/athene/sensors.mk)

# Clock
PRODUCT_PACKAGES += clock_keeper

# Settings of the G4: burn-in protection and gestures
PRODUCT_PACKAGES += \
    MotoSettings \
    Torch

# The list of codecs for apps
PRODUCT_COPY_FILES += \
    $(LOCAL_PATH)/configs/media_codecs.xml:system/etc/media_codecs.xml

# Software renderer, listed in egl.cfg next to the GPU driver
PRODUCT_PACKAGES += \
    libGLES_android

PRODUCT_PROPERTY_OVERRIDES += \
    ro.sf.lcd_density=480

# adb from the first second: needed until the screen works.
# persist.sys.usb.config: files (MTP) when a cable is plugged in; the build adds ",adb"
ADDITIONAL_DEFAULT_PROPERTIES += \
    ro.secure=0 \
    ro.adb.secure=0 \
    persist.sys.usb.config=mtp

$(call inherit-product, frameworks/native/build/phone-xxhdpi-2048-dalvik-heap.mk)
