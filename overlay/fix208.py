# local (208): "Digital TV" (com.motorola.dtv, DTVPlayer) and its com.motorola.dtvservice from the
# Motorola blobs. They drive the ISDB-T broadcast TV tuner that only the Brazilian Moto G4 models
# carry. The XT1622 has no tuner (no device on the DTV SPI bus), so the player only says
# "not supported on this device", cannot be uninstalled (system app), and the service crashed:
#   java.lang.UnsatisfiedLinkError: dlopen failed: library "libdtvtuner.so" not found
#     at com.motorola.dtvservice.DTVService.<clinit>
# Stop installing both. Run from /src.
BS = chr(92)
p = "vendor/motorola/athene/athene-vendor.mk"
s = open(p).read()
old = "    atfwd " + BS + "\n    DTVService " + BS + "\n    DTVPlayer\n"
new = "    atfwd\n"
if "DTVPlayer" not in s and "DTVService" not in s:
    print("(208): already")
elif s.count(old) != 1:
    print("!!! PATCH FAILED: (208) %s" % p)
else:
    open(p, "w").write(s.replace(old, new))
    print("(208): Digital TV (DTVPlayer, DTVService) no longer installed")
