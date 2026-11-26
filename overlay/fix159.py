# local (159): /product on its own partition, the unused oem partition (p45, 656 MB).
# /system (2560 MB) was 100 % full on run 18; /system/product held 473 MB of it. Resizing the GPT
# does not work (fix 156, withdrawn: the Motorola bootloader writes the stock table back on every
# boot), but the bootloader leaves partition contents alone. oem holds the stock ROM's carrier
# customisation (carrier apps, boot animation, carrier props); LineageOS never mounts it, and stock
# firmware rewrites it when flashed. On run 18 it had no filesystem at all.
# - BoardConfig: build product.img (ext4, exactly p45: 1343488 sectors = 687865856 bytes).
# - Ramdisk fstab: mount it at /product in first stage (product sepolicy and init rc live there).
# - recovery.fstab: /product -> oem, so the flashable zip writes product.img to p45.
# Also undoes the withdrawn fix 156 in trees where it was applied.
# Run from /src.
import os, re, shutil, sys
sys.path.insert(0, "/jobs/overlay")
from fixlib24 import edit

D = "device/motorola/athene/"

# --- undo 156 (only present in trees that ran it) ---
p = D + "BoardConfig.mk"
s = open(p).read()
l156 = "BOARD_SYSTEMIMAGE_PARTITION_SIZE := 3556769792    # local (156): resized p47, 6946816 sectors\n"
if l156 in s:
    open(p, "w").write(s.replace(l156, ""))
    print("(159): undid 156 in BoardConfig.mk")
p = D + "releasetools/releasetools.py"
s = open(p).read()
i = s.find("\n\n# local (156):")
if i >= 0:
    open(p, "w").write(s[:i] + "\n")
    print("(159): undid 156 in releasetools.py")

# --- product partition ---
L124 = "BOARD_SYSTEMIMAGE_PARTITION_SIZE := 2684354560    # local (124): 2621440 * 1024 mmcblk0p47\n"
edit("159a", D + "BoardConfig.mk", L124,
     L124 +
     "# local (159): /product on the oem partition (mmcblk0p45, 1343488 sectors)\n"
     "TARGET_COPY_OUT_PRODUCT := product\n"
     "BOARD_PRODUCTIMAGE_FILE_SYSTEM_TYPE := ext4\n"
     "BOARD_PRODUCTIMAGE_PARTITION_SIZE := 687865856\n",
     mark="# local (159)")

def add_after_system(tag, path, line):
    s = open(path).read()
    if "by-name/oem" in s:
        print("(%s): already" % tag)
        return
    m = re.search(r"^/dev/block/(bootdevice/)?by-name/system\s[^\n]*\n", s, re.M)
    if not m:
        print("(%s): PATCH FAILED" % tag)
        sys.exit(1)
    open(path, "w").write(s[:m.end()] + line + s[m.end():])
    print("(%s): ok" % tag)

add_after_system("159b", D + "rootdir/etc/fstab.qcom",
    "/dev/block/by-name/oem                       /product             ext4    ro,barrier=1"
    "                                                       wait,first_stage_mount\n")
add_after_system("159c", D + "rootdir/etc/recovery.fstab",
    "/dev/block/bootdevice/by-name/oem            /product                  ext4    ro,barrier=1"
    "                                                       wait\n")

# An out/ from before 159 has system/product as a real directory. The build removes the stale
# files but leaves empty folders, and then refuses to replace them with the /product symlink
# ("Non-symlink .../system/product detected"). Everything in it is old build output that is no
# longer installed there (product now goes to out/.../product), so remove the whole folder.
op = "out/target/product/athene/system/product"
if os.path.isdir(op) and not os.path.islink(op):
    shutil.rmtree(op)
    print("(159d): removed stale %s" % op)

# Same for the root of the system image: an out/ from before 159 has root/product as a symlink to
# /system/product. The build's `mkdir -p` for the /product mount point keeps the old symlink, and
# first stage init then fails with "Failed to mount /product: File exists" and reboots to
# fastboot (run 19, first boot). Replace it with the empty mount point folder.
rp = "out/target/product/athene/root/product"
if os.path.islink(rp):
    os.remove(rp)
    os.mkdir(rp, 0o755)
    print("(159e): replaced stale symlink %s with a folder" % rp)
