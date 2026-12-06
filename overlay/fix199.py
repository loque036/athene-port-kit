# local (199): fix 198 installed libcutils_shim and listed it in TARGET_LD_SHIM_LIBS, but run 39 still
# failed on strndup16to8: TARGET_LD_SHIM_LIBS is not implemented in LineageOS 24 (no linker or build
# support left in the tree), so that list does nothing (also for the old IMS and camera entries).
# Fix: add libcutils_shim.so as a NEEDED library of libril-qc-qmi-1.so with patchelf, the way
# current LineageOS device trees apply shims (blob_fixup).
# Run from /src. Idempotent.
import os
import subprocess

TAG = "199"
PE = "prebuilts/extract-tools/linux-x86/bin/patchelf-0_18"
LIB = "vendor/motorola/athene/proprietary/vendor/lib64/libril-qc-qmi-1.so"
SHIM = "libcutils_shim.so"

needed = subprocess.run([PE, "--print-needed", LIB], capture_output=True, text=True,
                        check=True).stdout.split()
if SHIM not in needed:
    if not os.path.exists(LIB + ".orig"):
        subprocess.run(["cp", "-p", LIB, LIB + ".orig"], check=True)
    subprocess.run([PE, "--add-needed", SHIM, LIB], check=True)
needed = subprocess.run([PE, "--print-needed", LIB], capture_output=True, text=True,
                        check=True).stdout.split()
if SHIM not in needed:
    raise SystemExit("!!! PATCH FAILED: (%s) shim not in NEEDED" % TAG)
print("(%s): libril-qc-qmi-1 needs libcutils_shim" % TAG)
