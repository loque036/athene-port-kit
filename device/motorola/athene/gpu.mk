# Adreno 405 driver, fetched by scripts/athene-cm11-gpu-driver.sh
ATHENE_GPU := vendor/motorola/athene/gpu
PRODUCT_COPY_FILES += \
    $(ATHENE_GPU)/etc/firmware/a420_pfp.fw:system/etc/firmware/a420_pfp.fw \
    $(ATHENE_GPU)/etc/firmware/a420_pm4.fw:system/etc/firmware/a420_pm4.fw \
    $(foreach f,egl/eglsubAndroid.so egl/libEGL_adreno.so egl/libGLESv1_CM_adreno.so egl/libGLESv2_adreno.so \
        libC2D2.so libadreno_utils.so libc2d30-a4xx.so libgsl.so libllvm-qcom.so libsc-a2xx.so libsc-a3xx.so, \
        $(ATHENE_GPU)/vendor/lib/$(f):system/vendor/lib/$(f))

# Open source display HAL (hardware/qcom/display-caf-new) and brightness
PRODUCT_PACKAGES += \
    copybit.msm8916 \
    gralloc.msm8916 \
    hwcomposer.msm8916 \
    lights.msm8916 \
    memtrack.msm8916

PRODUCT_PROPERTY_OVERRIDES += \
    ro.opengles.version=196608 \
    debug.composition.type=c2d \
    persist.hwc.mdpcomp.enable=true
