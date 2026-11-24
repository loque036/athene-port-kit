# (76) run from /src: replace the PRODUCT_COPY_FILES block that copies prebuilts/vndk/v29 protobuf libs
p = "device/motorola/athene/device.mk"
L = open(p).read().split("\n")
if any("local (76)" in l for l in L):
    print("fix76: already"); raise SystemExit
idx = [i for i, l in enumerate(L) if "prebuilts/vndk/v29/" in l and "libprotobuf-cpp" in l]
if not idx or not L[idx[0] - 1].strip().startswith("PRODUCT_COPY_FILES") or idx != list(range(idx[0], idx[-1] + 1)) or L[idx[-1]].rstrip().endswith("\\"):
    print("!!! PATCH FAILED: (76)", idx); raise SystemExit
new = ["# local (76): prebuilts/vndk/v29 is gone; hardware/lineage/compat provides these",
       "PRODUCT_PACKAGES += \\", "    libprotobuf-cpp-lite-v29 \\", "    libprotobuf-cpp-full-v29"]
L[idx[0] - 1: idx[-1] + 1] = new
open(p, "w").write("\n".join(L)); print("fix76: edited")
