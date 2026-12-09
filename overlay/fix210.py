# local (210): mm-pp-daemon runs again since fix 207; on run 49 (enforcing) it was denied
#   avc: denied { read } for comm="mm-pp-daemon" name="ion" scontext=u:r:mm-pp-daemon:s0
#        tcontext=u:object_r:ion_device:s0 tclass=chr_file
# It allocates its display buffers through /dev/ion; allow that.
# (Its default_prop reads are for ro.qcom.ad.* / ro.qcom.svi.*, which are unset on athene and
# read as empty either way, so they stay denied.)
# Run from /src. Needs sepolicy/athene-local4 (fix 195 onwards).
import os, shutil
D = "device/motorola/athene/sepolicy/athene-local4"
dst = D + "/athene_ppd.te"
if os.path.exists(dst) and open(dst).read() == open("/jobs/overlay/fix210/athene_ppd.te").read():
    print("(210): already")
else:
    shutil.copy("/jobs/overlay/fix210/athene_ppd.te", dst)
    print("(210): mm-pp-daemon may use ion")
