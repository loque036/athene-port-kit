# local (187): the kernel loads firmware (WCNSS = Wi-Fi/Bluetooth/FM, ADSP) straight from the modem
# partition instead of asking ueventd for every blob. On the 3.10 kernel the ueventd path sometimes
# loses a blob ("couldn't open firmware loading fd for wcnss.b04"); the loader then waits 60 s,
# ueventd handles no other device events meanwhile, and the boot ends with Wi-Fi off, Bluetooth
# crash-looping and 0 cameras. Adds firmware_class.path=/vendor/firmware_mnt/image to the kernel
# command line (BoardConfig.mk). The kernel domain may already read firmware_file (sepolicy-legacy).
# If a blob is not found there, the kernel still falls back to ueventd. Run from /src.
TAG = "187"
P = "device/motorola/athene/BoardConfig.mk"
LINE = "BOARD_KERNEL_CMDLINE += firmware_class.path=/vendor/firmware_mnt/image\n"
ANCHOR = "BOARD_KERNEL_CMDLINE += loop.max_part=7\n"
s = open(P).read()
if LINE in s:
    print("(%s): already applied" % TAG)
    raise SystemExit(0)
if ANCHOR not in s:
    raise SystemExit("!!! PATCH FAILED: (%s) anchor not found in %s" % (TAG, P))
s = s.replace(ANCHOR, ANCHOR + "# local (187): kernel loads firmware directly (ueventd firmware race)\n" + LINE, 1)
open(P, "w").write(s)
print("(%s): firmware_class.path added" % TAG)
