# local (206): SELinux denials of the radio stack left on run 44 (enforcing):
#   rild { set } vendor.ril.radio.ctbk_val / sar_sensor_distance / lte.bc.config / baseband.* (vendor_default_prop)
#   rild { read } net_radio_prop (about 90 per boot)
#   rild { find } android.frameworks.sensorservice.ISensorManager/default (fwk_sensor_service): SAR backoff
#   qtelephony { add } AtCmdFwd (atfwd_service); radio { search } /persist (persist_file)
# vendor.ril.* gets the Qualcomm vendor_radio_prop label, which rild (hal_telephony_server) may set.
# Run from /src. Needs sepolicy/athene-local4 (fix 195 onwards).
import os, shutil
D = "device/motorola/athene/sepolicy/athene-local4"
shutil.copy("/jobs/overlay/fix206/athene_radio2.te", D + "/athene_radio2.te")
p = D + "/property_contexts"
s = open(p).read() if os.path.exists(p) else ""
line = "vendor.ril.                u:object_r:vendor_radio_prop:s0\n"
if "local (206)" in s:
    print("(206): already")
else:
    if s and not s.endswith("\n"):
        s += "\n"
    s += "# local (206): rild's own settings (SAR, baseband config version)\n" + line
    open(p, "w").write(s)
    print("(206): vendor.ril.* labeled, rild net props + sensor service, qtelephony AtCmdFwd")
