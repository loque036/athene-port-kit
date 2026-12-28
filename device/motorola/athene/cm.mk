# CyanogenMod 11 for the Motorola Moto G4 (athene)
$(call inherit-product, $(SRC_TARGET_DIR)/product/full_base_telephony.mk)
$(call inherit-product, device/motorola/athene/device.mk)

TARGET_SCREEN_WIDTH := 1080
TARGET_SCREEN_HEIGHT := 1920
$(call inherit-product, vendor/cm/config/common_full_phone.mk)

PRODUCT_NAME := cm_athene
PRODUCT_DEVICE := athene
PRODUCT_BRAND := motorola
PRODUCT_MODEL := Moto G4
PRODUCT_MANUFACTURER := motorola
PRODUCT_RELEASE_NAME := Moto G4
