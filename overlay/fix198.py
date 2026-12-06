# local (198): with fix 197 the protobuf dependency resolves, but the dlopen of the Qualcomm RIL still
# fails: "cannot locate symbol strndup16to8 referenced by libril-qc-qmi-1.so". libcutils dropped
# the strdup16to8 family years ago. A full symbol check of libril-qc-qmi-1 and everything it links
# against the run 38 vendor image and the phone's LLNDK libraries found no other missing symbol.
# Fix: LineageOS's libcutils_shim (hardware/lineage/compat, has strndup16to8) is installed on vendor
# and shimmed into libril-qc-qmi-1 with TARGET_LD_SHIM_LIBS (as the IMS and camera shims are).
# Run from /src. Idempotent.

TAG = "198"
D = "device/motorola/athene/"

def fail(msg):
    raise SystemExit("!!! PATCH FAILED: (%s) %s" % (TAG, msg))

BS = chr(92)  # backslash (line continuation in the makefile)
p = D + "BoardConfig.mk"
s = open(p).read()
line = "    /vendor/lib64/libril-qc-qmi-1.so|libcutils_shim.so " + BS + "\n"
anchor = "TARGET_LD_SHIM_LIBS := " + BS + "\n"
if line not in s:
    if anchor not in s:
        fail("TARGET_LD_SHIM_LIBS block changed")
    open(p, "w").write(s.replace(anchor, anchor + line, 1))

p = D + "device.mk"
s = open(p).read()
if "libcutils_shim.vendor" not in s:
    open(p, "a").write("\n# local (198): strndup16to8 for libril-qc-qmi-1 (TARGET_LD_SHIM_LIBS)\n"
                       "PRODUCT_PACKAGES += libcutils_shim.vendor\n")
print("(%s): libcutils_shim shimmed into libril-qc-qmi-1" % TAG)
