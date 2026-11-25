# local (150): start loc_launcher as root, like the stock ROM, so it can drop privileges itself.
# vendor.loc_launcher exited with status 255 within ~50 ms of every start, without logging,
# and init restarted it every few seconds (GPS helper daemons never started). The 2016 Qualcomm
# blob calls setgroups()/setuid()/capset() to start its daemons (xtra-daemon, ...) and switch to
# the gps user itself; started by init as "user gps" the setgroups() call fails and it exits.
# Run by hand as root it keeps running and starts xtra-daemon as gps (checked on run 17).
# Stock athene starts it without "user" (root) and with the location groups.
# Run from /src.
import sys

p = "device/motorola/athene/rootdir/etc/init.qcom.rc"
s = open(p).read()
old = """service vendor.loc_launcher /vendor/bin/loc_launcher
    class late_start
    user gps
    group gps
"""
new = """# local (150): the blob drops to the gps user itself (setgroups/setuid); as "user gps" it exits 255
service vendor.loc_launcher /vendor/bin/loc_launcher
    class late_start
    group gps inet net_raw diag net_admin wifi
"""
if "local (150)" in s:
    print("(150): already")
elif s.count(old) != 1:
    print("!!! PATCH FAILED: (150) %s" % p)
    sys.exit(1)
else:
    open(p, "w").write(s.replace(old, new))
    print("(150): ok")
