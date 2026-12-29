# Sound: Qualcomm's audio HAL from CM 11 with the mixer settings of the LineageOS tree.
# Speaker and earpiece are on a CS35L34 amplifier, headphones and microphones on the codec.
LOCAL_PATH := device/motorola/athene

PRODUCT_PACKAGES += \
    audio.primary.msm8916 \
    audio_policy.msm8916 \
    audio.a2dp.default \
    audio.r_submix.default \
    tinymix \
    tinyplay \
    tinycap

PRODUCT_COPY_FILES += \
    $(LOCAL_PATH)/configs/audio_policy.conf:system/etc/audio_policy.conf \
    $(LOCAL_PATH)/configs/mixer_paths.xml:system/etc/mixer_paths.xml

# Starts the sensor hub, which also watches the headphone jack
PRODUCT_PACKAGES += \
    sensorhub_start
