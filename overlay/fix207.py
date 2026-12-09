# local (207): bring back mm-pp-daemon (Qualcomm display post-processing: factory color
# calibration, content-adaptive backlight), disabled by fix 143 because it could not link:
#   cannot locate symbol "_ZN7android13IPowerManager11asInterfaceERKNS_2spINS_7IBinderEEE"
#   referenced by "/system/vendor/lib/libmm-qdcm-diag.so"
# That is the only unresolved symbol in the daemon's whole library chain. A vendor shim
# (libqdcmdiag_shim, overlay/fix207/) provides it and replaces libmm-qdcm-diag's NEEDED
# libpowermanager.so (not available to vendor code anymore); init starts the daemon again.
# Run from /src. Idempotent. Needs fix 143 applied first.
import os, shutil, subprocess

TAG = "207"
PE = "prebuilts/extract-tools/linux-x86/bin/patchelf-0_18"
LIB = "vendor/motorola/athene/proprietary/vendor/lib/libmm-qdcm-diag.so"
SHIM = "libqdcmdiag_shim.so"
SRC = "device/motorola/athene/libshims-local/qdcmdiag"

# 1. shim module
os.makedirs(SRC, exist_ok=True)
for f in ("Android.bp", "ipowermanager.cpp"):
    shutil.copy("/jobs/overlay/fix207/" + f, os.path.join(SRC, f))
mk = "device/motorola/athene/device.mk"
s = open(mk).read()
if "libqdcmdiag_shim" not in s:
    s += "\n# local (207): IPowerManager shim for libmm-qdcm-diag (mm-pp-daemon)\nPRODUCT_PACKAGES += libqdcmdiag_shim\n"
    open(mk, "w").write(s)

# 2. relink the blob: libpowermanager.so -> shim
needed = subprocess.run([PE, "--print-needed", LIB], capture_output=True, text=True,
                        check=True).stdout.split()
if "libpowermanager.so" in needed:
    if not os.path.exists(LIB + ".orig"):
        subprocess.run(["cp", "-p", LIB, LIB + ".orig"], check=True)
    subprocess.run([PE, "--replace-needed", "libpowermanager.so", SHIM, LIB], check=True)
needed = subprocess.run([PE, "--print-needed", LIB], capture_output=True, text=True,
                        check=True).stdout.split()
if SHIM not in needed or "libpowermanager.so" in needed:
    raise SystemExit("!!! PATCH FAILED: (%s) NEEDED %s" % (TAG, needed))

# 3. init: start vendor.ppd again with the hwcomposer (undo fix 143)
p = "device/motorola/athene/rootdir/etc/init.qcom.rc"
s = open(p).read()
old = """# local (143): mm-pp-daemon cannot link on A17 (IPowerManager symbol), do not start it
on property:init.svc.vendor.hwcomposer-2-1=running
    stop vendor.ppd
"""
new = """# local (143, 207): mm-pp-daemon links again with libqdcmdiag_shim
on property:init.svc.vendor.hwcomposer-2-1=running
    start vendor.ppd
"""
# A stale fix 143 that did not know the "(143, 207)" marker could run again after this and
# put its stop block back under our comment (run 48): repair that.
combo = new.split("\n")[0] + "\n" + old
if combo in s:
    open(p, "w").write(s.replace(combo, new))
elif "local (143, 207)" in s:
    pass
elif s.count(old) != 1:
    raise SystemExit("!!! PATCH FAILED: (%s) %s" % (TAG, p))
else:
    open(p, "w").write(s.replace(old, new))
s = open(p).read()
if new not in s:
    raise SystemExit("!!! PATCH FAILED: (%s) vendor.ppd start trigger not in %s" % (TAG, p))
print("(%s): mm-pp-daemon shimmed (libqdcmdiag_shim) and started again" % TAG)
