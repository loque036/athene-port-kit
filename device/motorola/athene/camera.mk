# Cameras: the HAL of the stock Android 8.1 in a tree of its own (camera/).
# scripts/athene-cm11-camera-files.sh takes its files from the stock system image.
ATHENE_CAMERA := vendor/motorola/athene/camera
PRODUCT_COPY_FILES += \
    $(call find-copy-subdir-files,*,$(ATHENE_CAMERA)/tree,system/camera81) \
    $(call find-copy-subdir-files,*,$(ATHENE_CAMERA)/bin,system/vendor/bin/camera81) \
    $(call find-copy-subdir-files,*,$(ATHENE_CAMERA)/firmware,system/etc/firmware) \
    frameworks/native/data/etc/android.hardware.camera.flash-autofocus.xml:system/etc/permissions/android.hardware.camera.flash-autofocus.xml \
    frameworks/native/data/etc/android.hardware.camera.front.xml:system/etc/permissions/android.hardware.camera.front.xml

PRODUCT_PACKAGES += \
    camera.msm8916 \
    camera_server \
    camera_start \
    libnohidl \
    log_bridge
