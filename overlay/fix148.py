# local (148): Bluetooth audio (A2DP) through the AOSP Bluetooth Audio HAL.
# On A17 the Bluetooth stack streams A2DP only through the Bluetooth Audio HAL
# (android.hardware.bluetooth.audio, IBluetoothAudioProviderFactory). athene had only the legacy
# "a2dp" audio module (audio.a2dp.default, removed from AOSP long ago) and Qualcomm's
# vendor.qti bluetooth_audio pieces, which the A17 stack does not use:
#   bt_stack: BluetoothAudio HAL is not enabled
#   APM: failed to make available A2DP device
# so headphones paired and connected but all audio stayed on the speaker.
# Fix: software A2DP the AOSP way, as on other HIDL audio HAL devices:
#   - android.hardware.bluetooth.audio-impl: the AIDL provider; the HIDL audio service
#     (android.hardware.audio.service) loads it by name and registers it (+ its VINTF fragment)
#   - audio.bluetooth.default: the "bluetooth" audio module the policy routes A2DP to
#   - audio policy: bluetooth_audio_policy_configuration.xml (format 1.0, like our main file)
#     instead of the a2dp one
# A2DP offload stays off: ro.bluetooth.a2dp_offload.supported defaults to false.
# Run from /src.
import sys

failed = False


def patch(p, old, new, tag):
    global failed
    s = open(p).read()
    if tag in s:
        print("(148): already %s" % p)
        return
    if s.count(old) != 1:
        print("!!! PATCH FAILED: (148) %s" % p)
        failed = True
        return
    open(p, "w").write(s.replace(old, new))
    print("(148): ok %s" % p)


patch("device/motorola/athene/device.mk",
      "    frameworks/av/services/audiopolicy/config/a2dp_audio_policy_configuration.xml:"
      "$(TARGET_COPY_OUT_VENDOR)/etc/a2dp_audio_policy_configuration.xml \\\n",
      "    frameworks/av/services/audiopolicy/config/bluetooth_audio_policy_configuration.xml:"
      "$(TARGET_COPY_OUT_VENDOR)/etc/bluetooth_audio_policy_configuration.xml \\\n",
      "bluetooth_audio_policy_configuration.xml")

patch("device/motorola/athene/device.mk",
      "# local (136): Bluetooth profiles",
      "# local (148): Bluetooth Audio HAL (software A2DP) and the bluetooth audio module\n"
      "PRODUCT_PACKAGES += \\\n"
      "    android.hardware.bluetooth.audio-impl \\\n"
      "    audio.bluetooth.default\n\n"
      "# local (136): Bluetooth profiles",
      "local (148)")

patch("device/motorola/athene/configs/audio/audio_policy_configuration.xml",
      '        <!-- A2dp Audio HAL -->\n'
      '        <xi:include href="/vendor/etc/a2dp_audio_policy_configuration.xml"/>\n',
      '        <!-- Bluetooth Audio HAL (local 148: replaces the legacy a2dp module) -->\n'
      '        <xi:include href="/vendor/etc/bluetooth_audio_policy_configuration.xml"/>\n',
      "local 148")

if failed:
    sys.exit(1)
