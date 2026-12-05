# local (190): FM radio.
# 1. The FMRadio app's JNI (libfmjni) was built with its MediaTek backend: it opened /dev/fm,
#    which does not exist here ("Open /dev/fm failed", chip 0x0), so FM never powered up. Select
#    the Qualcomm backend (vendor/qcom/opensource/libfmjni, V4L2 on /dev/radio0) in BoardConfig,
#    without the FM firmware-download step: the Pronto chip (WCN3680) needs no fm_qsoc_patches,
#    only its FM channel opened (like other LineageOS devices with this chip).
# 2. In that mode the backend sets hw.fm.init=1 and waits. init.qcom.rc opens the chip's FM
#    channel (radio_iris_transport fmsmd_set) on vendor.hw.fm.init only: add the same triggers
#    for hw.fm.init, and label hw.fm.init as fm_prop (system_app, the FMRadio app's domain, may
#    set fm_prop).
# 3. Audio: the audio policy never made the FM tuner input available. At start it test-opens
#    each input mix port with one of the port's devices; "primary input" also listed Telephony Rx,
#    which the HAL refuses outside a call, so the whole port (FM Tuner with it) was dropped from
#    the available inputs ("getInputForAttr could not find device ... source: FM_TUNER").
#    Telephony Rx keeps its own voice_rx route.
# Run from /src, after fix184.py. Idempotent.
import os

TAG = "190"
D = "device/motorola/athene/"

def edit(path, old, new, mark):
    s = open(path).read()
    if mark in s:
        return
    if old not in s:
        raise SystemExit("!!! PATCH FAILED: (%s) not found in %s: %r" % (TAG, path, old[:60]))
    open(path, "w").write(s.replace(old, new, 1))

# 1. libfmjni backend
p = D + "BoardConfig.mk"
s = open(p).read()
if "soong_config_set,libfmjni,vendor,qcom" not in s:
    s += ("\n# local (190): FM radio: Qualcomm backend for the FMRadio app's JNI, no FM firmware step (Pronto)\n"
          "$(call soong_config_set,libfmjni,vendor,qcom)\n"
          "$(call soong_config_set_bool,libfmjni,no_fm_firmware,true)\n")
    open(p, "w").write(s)

# 2. init triggers + property label
edit(D + "rootdir/etc/init.qcom.rc",
     "on property:vendor.hw.fm.init=0\n    write /sys/module/radio_iris_transport/parameters/fmsmd_set 0\n",
     "on property:vendor.hw.fm.init=0\n    write /sys/module/radio_iris_transport/parameters/fmsmd_set 0\n"
     "\n# local (190): the FMRadio JNI (Qualcomm backend, no firmware step) uses hw.fm.init\n"
     "on property:hw.fm.init=1\n    write /sys/module/radio_iris_transport/parameters/fmsmd_set 1\n"
     "\non property:hw.fm.init=0\n    write /sys/module/radio_iris_transport/parameters/fmsmd_set 0\n",
     "on property:hw.fm.init=1")
pc = D + "sepolicy/athene-local4/property_contexts"
s = open(pc).read() if os.path.exists(pc) else ""
if "hw.fm.init" not in s:
    open(pc, "a").write("# local (190): FMRadio JNI init handshake\nhw.fm.init u:object_r:fm_prop:s0\n")

# 3. audio policy
edit(D + "configs/audio/audio_policy_configuration.xml",
     'sources="Wired Headset Mic,BT SCO Headset Mic,FM Tuner,Telephony Rx"/>',
     'sources="Wired Headset Mic,BT SCO Headset Mic,FM Tuner"/>',
     'sources="Wired Headset Mic,BT SCO Headset Mic,FM Tuner"/>')

print("(%s): FM backend, init triggers, property label and audio route patched" % TAG)
