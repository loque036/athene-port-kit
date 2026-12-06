# local (196): rild never loaded the Qualcomm RIL ("RIL_Init starting sleep loop", no IRadio
# registered, so the IRadio 1.4 shim from fix 195 and com.android.phone waited forever and the
# phone process was killed every ~10 s as an ANR).
# AOSP rild is built with PRODUCT_COMPATIBLE_PROPERTY and reads vendor.rild.libpath /
# vendor.rild.libargs; the device still set the old rild.libpath / rild.libargs names.
# Fix: set vendor.rild.libpath (labeled vendor_rild_libpath_prop, rild may read it). libargs is
# dropped: "-d /dev/smd0" only matters to the reference RIL, and the "[SPACE]" placeholder was
# never expanded anyway.
# Run from /src. Idempotent.

TAG = "196"
p = "device/motorola/athene/vendor_prop.mk"

def fail(msg):
    raise SystemExit("!!! PATCH FAILED: (%s) %s" % (TAG, msg))

BS = chr(92)  # backslash (line continuation in the makefile)
s = open(p).read()
old = ("\trild.libpath=/vendor/lib64/libril-qc-qmi-1.so " + BS + "\n"
       "\trild.libargs=-d[SPACE]/dev/smd0 " + BS + "\n")
new = "\tvendor.rild.libpath=/vendor/lib64/libril-qc-qmi-1.so " + BS + "\n"
if old in s:
    s = s.replace(old, new, 1)
    open(p, "w").write(s)
elif new not in s:
    fail("vendor_prop.mk rild lines changed")
print("(%s): vendor.rild.libpath set, rild loads libril-qc-qmi-1" % TAG)
