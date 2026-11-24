# local (118): LOS 24 target_files SYSTEM = 2485 MiB > 2479 MiB (run 6, 2026-11-21): the
# full_recovery_image copy (vendor/etc/recovery.img 16 MiB + install-recovery.sh) no longer fits.
# Skip embedding recovery in /system (recovery is flashed via fastboot; no auto-restore needed).
# Patching releasetools avoids a soong re-analysis. Run from /src.
p = "build/make/tools/releasetools/common.py"
t = open(p).read()
mark = "# local (118)"
anchor = '  full_recovery_image = info_dict.get("full_recovery_image") == "true"\n  board_uses_vendorimage'
if mark in t:
    print("(118): already")
elif anchor not in t:
    print("!!! PATCH FAILED: (118) MakeRecoveryPatch anchor")
else:
    t = t.replace(anchor, '  full_recovery_image = info_dict.get("full_recovery_image") == "true"\n'
        '  if full_recovery_image:  ' + mark + ': athene /system has no room for a recovery copy\n'
        '    return\n  board_uses_vendorimage', 1)
    open(p, "w").write(t)
    print("(118): ok")

# (118b) non-A/B OTA writer asserts the recovery copy exists -> relax
p = "build/make/tools/releasetools/non_ab_ota.py"
t = open(p).read()
a = "  assert HasRecoveryPatch(input_zip, info_dict=OPTIONS.info_dict)\n"
if "# local (118b)" in t:
    print("(118b): already")
elif a not in t:
    print("!!! PATCH FAILED: (118b) non_ab_ota assert anchor")
else:
    open(p, "w").write(t.replace(a, "  # local (118b): no recovery copy in /system on athene (fix 118)\n  # " + a.lstrip(), 1))
    print("(118b): ok")
