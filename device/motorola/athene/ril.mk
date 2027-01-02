# Radio (calls, SMS, mobile data). The programs that talk to the modem are closed files of
# another CM 11 phone with a modem of the same family; they are not in this repository.
ATHENE_RIL := vendor/motorola/athene/ril
PRODUCT_COPY_FILES += \
    $(ATHENE_RIL)/bin/qmuxd:system/bin/qmuxd \
    $(ATHENE_RIL)/bin/netmgrd:system/bin/netmgrd \
    $(ATHENE_RIL)/lib/librmnetctl.so:system/lib/librmnetctl.so \
    $(foreach f,libconfigdb libdiag libdsi_netctrl libdsnetutils libdsutils libidl libmdmdetect libnetmgr \
        libqcci_legacy libqdi libqdp libqmi libqmi_cci libqmi_client_qmux libqmi_common_so libqmi_csi \
        libqmi_csvt_srvc libqmi_encdec libqmiservices libril-qc-qmi-1 libril-qcril-hook-oem libtime_genoff libxml, \
        $(ATHENE_RIL)/vendor/lib/$(f).so:system/vendor/lib/$(f).so) \
    frameworks/native/data/etc/android.hardware.telephony.gsm.xml:system/etc/permissions/android.hardware.telephony.gsm.xml

# Open helpers (modem/): who may talk to the modem, and which SIM card it uses
PRODUCT_PACKAGES += \
    modem_access \
    sim_start

# 9: LTE, 3G and 2G. The path of the radio library is in system.prop
PRODUCT_PROPERTY_OVERRIDES += \
    persist.radio.apm_sim_not_pwdn=1 \
    ro.telephony.default_network=9
