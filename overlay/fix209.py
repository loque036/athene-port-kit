# local (209): CoreSettingsExt (com.motorola.coresettingsext) and CarrierSettingsExt
# (com.motorola.carriersettingsext) from the Motorola blobs. Both are plug-ins that add Motorola
# entries to the stock Motorola Settings app through Motorola's extensions framework
# (shared library com.motorola.frameworks.core.addon, com.motorola.extensions.*). That framework
# is not in the blobs and LineageOS Settings does not host these plug-ins, so:
#   SharedLibrariesImpl: ... com.motorola.coresettingsext requires unavailable shared library
#     com.motorola.frameworks.core.addon; failing!
# and at every boot (SimSwapReceiver broadcast) coresettingsext crashed twice:
#   ClassNotFoundException: com.motorola.coresettingsext.CoreSettingsDynamicPrefProvider
#     Caused by: ClassNotFoundException: com.motorola.extensions.DynamicPreferenceDataProvider2
# Stop installing both. Run from /src.
BS = chr(92)
p = "vendor/motorola/athene/athene-vendor.mk"
s = open(p).read()
names = ("CarrierSettingsExt", "CoreSettingsExt")
lines = ["    %s %s\n" % (n, BS) for n in names]
if not any(l in s for l in lines):
    print("(209): already")
elif any(s.count(l) != 1 for l in lines):
    print("!!! PATCH FAILED: (209) %s" % p)
else:
    for l in lines:
        s = s.replace(l, "")
    open(p, "w").write(s)
    print("(209): CoreSettingsExt, CarrierSettingsExt (Motorola Settings plug-ins) no longer installed")
