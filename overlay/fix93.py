# local (93): four LineageOS 23 / Android 16 build breaks, run from /src.
#  a) device/lineage/sepolicy/qcom/sepolicy.mk now applies the vendor_ M4DEFS renames to every non-legacy-um
#     device; 22.2 skipped msm8952. hal_gnss_qti -> vendor_hal_gnss_qti breaks sepolicy-legacy's
#     hal_gnss_qti_exec ("unknown type vendor_hal_gnss_qti_exec"). Skip the renames for msm8952 again.
#  b) hardware/libhardware dropped hardware/display_defs.h; msm8952 display HALs still include it.
#     Restore the 22.2 copy (saved as /jobs/overlay/display_defs.h).
#  c) clang now compiles C as C23, where "int (*acdb_init_t)()" means no args -> audio HAL platform.c
#     "too many arguments". Build the audio HAL C sources as gnu17.
#  d) Android 16 framework matrices no longer list memtrack@1.0 HIDL -> check_vintf INCOMPATIBLE.
#     Drop the HIDL memtrack service + manifest entry (framework 16 only talks to AIDL memtrack, optional).
import os, shutil

def done(tag, state):
    print("(93%s): %s" % (tag, state))

# a
p = "device/lineage/sepolicy/qcom/sepolicy.mk"
s = open(p).read()
old = "ifeq (,$(filter device/qcom/sepolicy-legacy-um/legacy/vendor/common"
new = "ifeq (,$(filter msm8952,$(TARGET_BOARD_PLATFORM))$(filter device/qcom/sepolicy-legacy-um/legacy/vendor/common"
if "$(filter msm8952,$(TARGET_BOARD_PLATFORM))$(filter" in s:
    done("a sepolicy.mk", "already")
elif s.count(old) == 1:
    s = s.replace(old, new) + "\n# local (93a): msm8952 (athene, sepolicy-legacy) skips the vendor_ M4DEFS renames, as in 22.2\n"
    open(p, "w").write(s)
    done("a sepolicy.mk", "ok")
else:
    print("!!! PATCH FAILED: (93a) sepolicy.mk")

# b
inc = "hardware/libhardware/include_all/hardware/display_defs.h"
lnk = "hardware/libhardware/include/hardware/display_defs.h"
if os.path.exists(inc):
    done("b display_defs.h", "already")
else:
    shutil.copy("/jobs/overlay/display_defs.h", inc)
    done("b display_defs.h", "ok")
if os.path.isdir(os.path.dirname(lnk)) and not os.path.lexists(lnk):
    os.symlink("../../include_all/hardware/display_defs.h", lnk)

# c
p = "hardware/qcom-caf/msm8952/audio/hal/Android.mk"
s = open(p).read()
anchor = "LOCAL_CFLAGS += -Wno-deprecated-non-prototype # local (51)\n"
if "# local (93c)" in s:
    done("c audio Android.mk", "already")
elif s.count(anchor) == 1:
    open(p, "w").write(s.replace(anchor, anchor + "LOCAL_CONLYFLAGS += -std=gnu17 # local (93c)\n"))
    done("c audio Android.mk", "ok")
else:
    print("!!! PATCH FAILED: (93c) audio Android.mk")

# d
p = "device/motorola/athene/hidl.mk"
s = open(p).read()
old = "# Memtrack HAL\nPRODUCT_PACKAGES += \\\n    android.hardware.memtrack@1.0-impl \\\n    android.hardware.memtrack@1.0-service\n"
if "# local (93d)" in s:
    done("d hidl.mk", "already")
elif s.count(old) == 1:
    open(p, "w").write(s.replace(old, "# local (93d): HIDL memtrack@1.0 dropped (not in Android 16 framework matrices)\n"))
    done("d hidl.mk", "ok")
else:
    print("!!! PATCH FAILED: (93d) hidl.mk")
import re
f = "device/motorola/athene/configs/hidl/manifest.xml"
s = open(f).read()
rx = re.compile(r'\n[ \t]*<hal format="hidl">\s*<name>android\.hardware\.memtrack</name>.*?</hal>', re.S)
s2 = rx.sub("", s, count=1)
if s2 != s:
    open(f, "w").write(s2)
    done("d manifest.xml", "ok")
elif "android.hardware.memtrack" in s:
    print("!!! PATCH FAILED: (93d) manifest.xml")
else:
    done("d manifest.xml", "already")
