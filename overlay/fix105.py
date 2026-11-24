# local (105): A16 Fingerprint/FaceService.getDeclaredInstances() always append a "virtual" instance (the virtual
# HAL moved to a system_ext APEX without VINTF entry). athene has no AIDL fingerprint/face HAL (HIDL FPC only) and
# does not ship com.android.hardware.biometrics.{fingerprint,face}.virtual (only cuttlefish does) -> the provider
# waits for IVirtualHal/virtual forever -> system_server main thread blocked -> watchdog restart every ~90 s
# (logcat fix 104, 2026-11-19). Only append it when that APEX is actually active. Run from /src.
NL = chr(10)
B = "frameworks/base/services/core/java/com/android/server/biometrics/sensors/"
for f, kind in ((B + "fingerprint/FingerprintService.java", "fingerprint"), (B + "face/FaceService.java", "face")):
    s = open(f).read()
    tag = "local (105)"
    old = '        if (!ArrayUtils.contains(a, "virtual")) {' + NL
    new = ('        // local (105): only when the virtual HAL APEX is installed (athene: HIDL-only, no vhal)' + NL +
           '        if (!ArrayUtils.contains(a, "virtual") && new java.io.File(' + NL +
           '                "/apex/com.android.hardware.biometrics.' + kind + '.virtual").exists()) {' + NL)
    if tag in s:
        print("(%s %s): already" % (tag, kind))
    elif s.count(old) != 1:
        print("!!! PATCH FAILED: (105) %s matches=%d" % (f, s.count(old)))
    else:
        open(f, "w").write(s.replace(old, new, 1))
        print("(%s %s): ok" % (tag, kind))
