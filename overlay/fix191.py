# local (191): FM radio power-up (follow-up to 190) and SELinux denials left on run 31.
#  - 190 added "on property:hw.fm.init" triggers to init.qcom.rc, but init refuses triggers on
#    properties that are not vendor properties in /vendor init files ("ParseTriggers() failed:
#    unexported property trigger found: hw.fm.init"), so the chip's FM channel never opened and
#    power-up failed (iris_radio: "Error while enabling RECV FM -19", JNI "Set FM on control
#    failed"). Remove those triggers and install a system_ext init file that forwards hw.fm.init
#    to vendor.hw.fm.init; the existing vendor.hw.fm.init triggers write fmsmd_set.
#  - policy: vendor_init reads the ADSP firmware (boot_adsp write loads it in its context);
#    poweroffalarm_app reads zygote_config_prop.
# Run from /src, after fix190.py. Idempotent.
import shutil

TAG = "191"
D = "device/motorola/athene/"

# init file, installed to /system_ext/etc/init
shutil.copy("/jobs/overlay/fix191/init.athene.fm.rc", D + "rootdir/etc/init.athene.fm.rc")
p = D + "device.mk"
s = open(p).read()
line = ("PRODUCT_COPY_FILES += device/motorola/athene/rootdir/etc/init.athene.fm.rc:"
        "$(TARGET_COPY_OUT_SYSTEM_EXT)/etc/init/init.athene.fm.rc")
if line not in s:
    open(p, "a").write("\n# local (191): FM radio handshake (hw.fm.init -> vendor.hw.fm.init)\n" + line + "\n")

# drop the refused vendor triggers from 190 (trees patched by the first version of fix190.py)
p = D + "rootdir/etc/init.qcom.rc"
s = open(p).read()
old = ("\n# local (190): the FMRadio JNI (Qualcomm backend, no firmware step) uses hw.fm.init\n"
       "on property:hw.fm.init=1\n    write /sys/module/radio_iris_transport/parameters/fmsmd_set 1\n"
       "\non property:hw.fm.init=0\n    write /sys/module/radio_iris_transport/parameters/fmsmd_set 0\n")
if old in s:
    s = s.replace(old, "", 1)
    open(p, "w").write(s)
elif "property:hw.fm.init" in s:
    raise SystemExit("!!! PATCH FAILED: (%s) init.qcom.rc hw.fm.init block changed" % TAG)

shutil.copy("/jobs/overlay/fix191/athene_r31.te", D + "sepolicy/athene-local4/athene_r31.te")
print("(%s): FM handshake moved to system_ext, run 31 denials" % TAG)
