# local (100): A16 forces PRODUCT_FULL_TREBLE and linkerconfig dropped the 'legacy' configuration (single default
# namespace, as used by 22.2 on athene: no VNDK, vendor blobs linking system libs). With the isolated vendor
# namespace hwcomposer.msm8952 cannot load libmedia.so, mm-pp-daemon libpowermanager.so, and Motorola HIDL services
# abort (getBnConstructorMap null: two libhidlbase copies) -> no HWC -> surfaceflinger restart loop
# (logcat after fix 99, 2026-11-18). Restores contents/configuration/legacy.cc + legacy.h from 22.2 (A15) and always
# selects it outside recovery. BuildLegacySection still exists in A16. Run from /src.
import os, shutil
N = "system/linkerconfig"
SRC = "/jobs/overlay/linkerconfig-legacy"
for rel in ("contents/configuration/legacy.cc", "contents/include/linkerconfig/legacy.h"):
    dst = os.path.join(N, rel)
    if not os.path.exists(dst):
        shutil.copy(os.path.join(SRC, os.path.basename(rel)), dst)
        print("(100): restored " + rel)

p = os.path.join(N, "main.cc")
s = open(p).read()
if "local (100)" in s:
    print("(100 linkerconfig legacy): already")
else:
    inc_old = '#include "linkerconfig/baseconfig.h"\n'
    sel_old = ("  // Use base configuration in default\n"
               "  return android::linkerconfig::contents::CreateBaseConfiguration(ctx);\n")
    bad = [o for o in (inc_old, sel_old) if s.count(o) != 1]
    for o in bad:
        print("!!! PATCH FAILED: (100) main.cc anchor matches=%d: %r" % (s.count(o), o[:40]))
    if not bad:
        s = s.replace(inc_old, inc_old + '#include "linkerconfig/legacy.h"  // local (100)\n')
        s = s.replace(sel_old,
                      "  // local (100): athene (no VNDK, 3.10 vendor blobs) keeps the A15 legacy single-namespace config\n"
                      "  return android::linkerconfig::contents::CreateLegacyConfiguration(ctx);\n")
        open(p, "w").write(s)
        print("(100 linkerconfig legacy): ok")
