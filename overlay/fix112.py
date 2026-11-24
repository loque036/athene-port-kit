#!/usr/bin/env python3
# local (112): Android 17 dropped framework compatibility matrices 5 and 6. athene's vendor manifest is
# target-level 5 (R) -> checkvintf "Cannot find framework matrix at FCM version 5" (and the device would run
# without a matching FCM). Restore 23.2's compatibility_matrix.5.xml (no kernel_configs: there are no r/ kernel
# configs any more, and the 3.10 kernel is never checked). Idempotent. Run from /src.
import shutil, sys
NL = chr(10)
D = "hardware/interfaces/compatibility_matrices/"
shutil.copyfile("/jobs/overlay/fix112-compatibility_matrix.5.xml", D + "compatibility_matrix.5.xml")
bp = D + "Android.bp"
s = open(bp).read()
if "local (112)" in s:
    print("fix112: already"); sys.exit(0)
mod = NL.join([
    "// local (112): FCM level 5 for athene (vendor manifest target-level 5), restored from LOS 23.2",
    "vintf_compatibility_matrix {",
    "    name: \"framework_compatibility_matrix.5.xml\",",
    "    stem: \"compatibility_matrix.5.xml\",",
    "    srcs: [",
    "        \"compatibility_matrix.5.xml\",",
    "    ],",
    "}", ""])
# add to every SYSTEM_MATRIX_DEPS_* list, before the .7 entry
old = "    \"framework_compatibility_matrix.7.xml\"," + NL
n = s.count(old)
if n < 1:
    sys.exit("fix112: no framework_compatibility_matrix.7.xml list entries")
s = s.replace(old, "    \"framework_compatibility_matrix.5.xml\",  // local (112)" + NL + old)
s = s.rstrip(NL) + NL + NL + mod
open(bp, "w").write(s); print("fix112: patched (%d dep lists)" % n)
