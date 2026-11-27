# local (161): deep Doze never starts. DeviceIdleController needs a wake-up motion sensor to
# confirm the phone is lying still; it looks for config_autoPowerModeAnyMotionSensor (0 = unset),
# then wrist tilt, then significant motion. The Moto G4 sensor hub has none of the last two, so
# mMotionSensor=null and the state stays ACTIVE (device test pwr.doze FAIL after 2-3 h unplugged;
# only light idle was reached). The hub does have a wake-up "Motion Detect" sensor
# (android.sensor.motion_detect, type 30, flags 0x5), which is what this setting is for.
# Run from /src.
import sys
sys.path.insert(0, "/jobs/overlay")
from fixlib24 import edit

P = "device/motorola/athene/overlay/frameworks/base/core/res/res/values/config.xml"
edit("161", P,
     '    <bool name="config_waitForMpctlOnBoot">true</bool>\n',
     '    <bool name="config_waitForMpctlOnBoot">true</bool>\n'
     '\n'
     '    <!-- local (161): Doze motion sensor = Motorola Motion Detect (type 30, wake-up); the\n'
     '         sensor hub has no significant motion sensor, so deep Doze never started. -->\n'
     '    <integer name="config_autoPowerModeAnyMotionSensor">30</integer>\n',
     mark="local (161)")
