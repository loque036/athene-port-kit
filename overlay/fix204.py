# local (204): "DM Config Update" (com.verizon.omadm, DMConfigUpdateLight from the Motorola
# blobs) crashed at every boot:
#   java.lang.NoSuchMethodError: No virtual method invokeOemRilRequestRaw([B[B)I in class
#     Landroid/telephony/TelephonyManager; ... DMConfigUpdateService.sendRilOemHookMsg
# It is Verizon's (US carrier) device-management provisioning app; the TelephonyManager OEM hook
# API it calls was removed from Android years ago, and it has no use on the EMEA XT1622.
# Stop installing it. Run from /src.
p = "vendor/motorola/athene/athene-vendor.mk"
s = open(p).read()
old = "    DMConfigUpdateLight \\\n"
if old not in s:
    print("(204): already")
elif s.count(old) != 1:
    print("!!! PATCH FAILED: (204) %s" % p)
else:
    open(p, "w").write(s.replace(old, ""))
    print("(204): DMConfigUpdateLight (Verizon OMA-DM) no longer installed")
