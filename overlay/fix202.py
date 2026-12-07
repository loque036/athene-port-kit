# local (202): SIM 2 never powered on (RADIO_POWER error 1, RADIO_NOT_AVAILABLE), telephony then sent
# ALLOW_DATA to phone 1 about 250 times a second (44,737 in the first 3 minutes of run 42): the phone
# was laggy, mobile data unreliable.
# Cause: every rild forks during the Qualcomm RIL init and the child finishes the init too, so there
# are two full qcril instances per slot, both registering IRadio and talking to the modem (this is also
# the "second registration" that fix 200 works around). The fork is in Motorola's libmotext_inf
# (saveRilEnv): fork, then execv("/vendor/bin/qmi_motext_hook"); if execv fails the child does not
# exit, it returns into the RIL init. execv failed because rild may execute vendor_file but not
# execute_no_trans (domain-less exec).
# Fix: label qmi_motext_hook with its own type and let rild run it in its own domain
# (execute_no_trans on that one file only).
# Run from /src. Idempotent.
import os
import shutil

TAG = "202"
D = "device/motorola/athene/sepolicy/athene-local4/"
LINE = ("/(vendor|system/vendor)/bin/qmi_motext_hook"
        "    u:object_r:qmi_motext_hook_exec:s0\n")

shutil.copy("/jobs/overlay/fix202/athene_motext.te", D + "athene_motext.te")
fc = D + "file_contexts"
s = open(fc).read() if os.path.exists(fc) else ""
if "qmi_motext_hook" not in s:
    if s and not s.endswith("\n"):
        s += "\n"
    s += "# local (202): run by libmotext_inf (Qualcomm RIL) in rild's domain\n" + LINE
    open(fc, "w").write(s)
print("(%s): qmi_motext_hook labeled, rild may exec it" % TAG)
