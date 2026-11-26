# local (156): build /system for the resized partition (3392 MB) and refuse to install on the
# stock layout. /system (2560 MB) was 100 % full on run 18 (fix 151 had to drop apps).
# tools/repartition/athene-system-resize-*.zip takes 832 MB from oem (unused by LineageOS) and
# cache, without touching userdata: system p47 = sectors 819200..7766015 = 3556769792 bytes.
# The image is now that big, so the zip checks the real partition size first (in 512-byte
# sectors from sysfs: no 64-bit shell arithmetic needed in recovery) and aborts with a hint
# instead of writing past the end of a stock-size partition.
# Run from /src.
import sys
sys.path.insert(0, "/jobs/overlay")
from fixlib24 import edit

# The line from fix 124 stays (so fix 124 still finds it); this later := wins.
L124 = "BOARD_SYSTEMIMAGE_PARTITION_SIZE := 2684354560    # local (124): 2621440 * 1024 mmcblk0p47\n"
edit("156a", "device/motorola/athene/BoardConfig.mk", L124,
     L124 + "BOARD_SYSTEMIMAGE_PARTITION_SIZE := 3556769792    # local (156): resized p47, 6946816 sectors\n",
     mark="# local (156)")

p = "device/motorola/athene/releasetools/releasetools.py"
s = open(p).read()
if "local (156)" in s:
    print("(156b): already")
else:
    s += '''

# local (156): this build needs the resized system partition (athene-system-resize zip).
SYSTEM_SECTORS = 6946816  # 3556769792 bytes / 512

def FullOTA_Assertions(info):
  info.script.AppendExtra(
      'ifelse(run_program("/sbin/sh", "-c", "d=$(readlink -f /dev/block/by-name/system); '
      '[ $(cat /sys/class/block/${d##*/}/size) -ge %d ]") == "0", '
      'ui_print("System partition: resized, OK"), '
      'abort("E3004: This build needs the resized system partition (3392 MB). '
      'Flash athene-system-resize-<date>.zip first, then this zip."));' % SYSTEM_SECTORS)
'''
    open(p, "w").write(s)
    print("(156b): ok")
