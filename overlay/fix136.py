# local (136): enable the classic Bluetooth profiles.
# Since Android 13 every profile is gated by bluetooth.profile.<name>.enabled (sysprop, default
# false). The athene device tree predates that and sets none, so only GATT (+ HearingAid) started:
# no A2DP, HFP, AVRCP, OPP, PAN, PBAP, MAP, HID. Settings showed no "Phone calls"/"Media audio"
# and there was no Bluetooth file transfer. Verified on device 2026-11-24 with setprop + BT off/on:
# all 11 profiles start, pairing with a Windows PC and an OPP transfer to it work.
# Run from /src.
p = "device/motorola/athene/device.mk"
s = open(p).read()
profiles = ["a2dp.source", "avrcp.target", "gatt", "hfp.ag", "hid.device", "hid.host",
            "map.server", "opp", "pan.nap", "pan.panu", "pbap.server"]
BS = chr(92)  # backslash (make line continuation)
lines = ["    bluetooth.profile.%s.enabled=true" % x for x in profiles]
add = ("\n# local (136): Bluetooth profiles (A13+ needs bluetooth.profile.*.enabled)\n"
       "PRODUCT_VENDOR_PROPERTIES += " + BS + "\n" + (" " + BS + "\n").join(lines) + "\n")
if "local (136)" in s:
    print("(136): already")
else:
    open(p, "w").write(s + add)
    print("(136): ok")
