# FM radio: the CM 11 app and its helper library (hardware/qcom/fm). The radio is part of the
# Wi-Fi chip and needs no firmware of its own. The headphone cable is the antenna.
PRODUCT_PACKAGES += \
    FM2 \
    FMRecord \
    libqcomfm_jni \
    qcom.fmradio \
    qcom.fmradio.xml
