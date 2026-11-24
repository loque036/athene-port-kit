#!/usr/bin/env python3
# local (116): LOS 24 QTI power HAL (PowerHintSession.cpp) includes the vendor.qti.hardware.display.config AIDL,
# only linked when soong_config qtidisplay.headers_namespace is set. Point it at commonsys-intf/display (the only
# user of that variable). At runtime the service is absent on msm8952 and the HAL just logs it. Idempotent.
NL = chr(10)
b = "device/motorola/athene/BoardConfig.mk"
s = open(b).read()
if "# local (116)" in s:
    print("fix116: already")
else:
    s = s.rstrip(NL) + NL + NL + "# local (116): display config AIDL headers/ndk lib for the QTI power HAL" + NL + \
        "$(call soong_config_set,qtidisplay,headers_namespace,vendor/qcom/opensource/commonsys-intf/display)" + NL
    open(b, "w").write(s); print("fix116: appended")
