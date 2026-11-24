# local (130): Bluetooth HAL. The Motorola prebuilt android.hardware.bluetooth@1.0-service-qti
# (+ -impl-qti) is only copied in via PRODUCT_COPY_FILES, so its interface library
# android.hardware.bluetooth@1.0.so never got installed on vendor:
#   CANNOT LINK EXECUTABLE ... library "android.hardware.bluetooth@1.0.so" not found
# -> no HCI HAL -> com.android.bluetooth crash-loops. Install the vendor variant.
# Run from /src.
p = "device/motorola/athene/device.mk"
s = open(p).read()
add = ("\n# local (130): interface lib needed by the prebuilt BT HAL service/impl\n"
       "PRODUCT_PACKAGES += android.hardware.bluetooth@1.0.vendor\n")
if "local (130)" in s:
    print("(130): already")
else:
    open(p, "w").write(s + add)
    print("(130): ok")
