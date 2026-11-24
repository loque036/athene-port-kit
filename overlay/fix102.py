# local (102): libdisplayconfig (libqdutils/Android.mk) was a system module, but its only user is
# hwcomposer.msm8952 (vendor) and it links vendor libs (libqdutils, libqservice). With the isolated A16 vendor
# namespace the HWC fails: "libdisplayconfig.so not found ... in namespace (default)" (logcat fix 101, 2026-11-19).
# Build it as a vendor module. Run from /src.
p = "hardware/qcom-caf/msm8952/display/libqdutils/Android.mk"
s = open(p).read()
old = "LOCAL_MODULE                    := libdisplayconfig\n"
if "local (102)" in s:
    print("(local (102)): already")
elif s.count(old) != 1:
    print("!!! PATCH FAILED: (102) %s matches=%d" % (p, s.count(old)))
else:
    open(p, "w").write(s.replace(old, old + "# local (102): vendor, user is hwcomposer\nLOCAL_VENDOR_MODULE             := true\n", 1))
    print("(local (102)): ok")
