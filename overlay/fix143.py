# local (143): do not start mm-pp-daemon (Qualcomm display post-processing / color daemon).
# On A17 it cannot link:
#   CANNOT LINK EXECUTABLE "/vendor/bin/mm-pp-daemon": cannot locate symbol
#   "_ZN7android13IPowerManager11asInterfaceERKNS_2spINS_7IBinderEEE"
#   referenced by "/system/vendor/lib/libmm-qdcm-diag.so"
# init starts vendor.ppd when the hwcomposer is running and restarts it after every exit, so it
# crash looped about once a minute all day (334 link errors in one log), waking the CPU.
# Brightness, night light and colors do not need it. A proper fix (shim for the removed
# IPowerManager symbol) needs a new module, so it is left for a later build.
# Only the start trigger is removed; the service definition stays so a later fix can restore it.
# Run from /src.
p = "device/motorola/athene/rootdir/etc/init.qcom.rc"
s = open(p).read()
old = """on property:init.svc.vendor.hwcomposer-2-1=running
    start vendor.ppd
"""
new = """# local (143): mm-pp-daemon cannot link on A17 (IPowerManager symbol), do not start it
on property:init.svc.vendor.hwcomposer-2-1=running
    stop vendor.ppd
"""
if "local (143)" in s or "local (143, 207)" in s:
    print("(143): already")
elif s.count(old) != 1:
    print("!!! PATCH FAILED: (143) %s" % p)
else:
    open(p, "w").write(s.replace(old, new))
    print("(143): ok")
