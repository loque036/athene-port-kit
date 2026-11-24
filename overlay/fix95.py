# local (95): Android 16 system.img overflows the 2.6 GB partition by ~13-21 MiB (measured 2026-11-17).
#  - Undo 94b: compressed APEXes freeze athene on 3.10 (fix 67; rebuild scripts export
#    OVERRIDE_PRODUCT_COMPRESSED_APEX=false anyway).
#  - BOARD_SYSTEMIMAGE_EXTFS_INODE_COUNT := 16384 (9.3k files; default ~158k inodes = ~40 MiB of inode tables).
#  - Drop Seedvault (23 MB backup app, no use without GApps/backup target).
# Measured margin with both: ~+44 MiB. Run from /src.
d = "device/motorola/athene/device.mk"
t = open(d).read()
blk = "\n# local (94b): system.img no longer fits the 2.6 GB partition on Android 16 -> compressed APEXes\nPRODUCT_COMPRESSED_APEX := true\n"
if blk in t:
    open(d, "w").write(t.replace(blk, "\n"))
    print("(95 undo 94b): ok")
elif "PRODUCT_COMPRESSED_APEX := true" in t:
    print("!!! PATCH FAILED: (95) device.mk still has PRODUCT_COMPRESSED_APEX := true")
else:
    print("(95 undo 94b): already")

b = "device/motorola/athene/BoardConfig.mk"
s = open(b).read()
if "# local (95)" in s:
    print("(95 inode count): already")
else:
    anchor = "BOARD_SYSTEMIMAGE_PARTITION_SIZE := 2600255488"
    i = s.find(anchor)
    if i < 0:
        print("!!! PATCH FAILED: (95) BoardConfig anchor")
    else:
        j = s.find("\n", i) + 1
        s = s[:j] + "BOARD_SYSTEMIMAGE_EXTFS_INODE_COUNT := 16384     # local (95): ~9.3k files, default inode tables cost ~40 MiB\n" + s[j:]
        open(b, "w").write(s)
        print("(95 inode count): ok")

c = "vendor/lineage/config/common_mobile_full.mk"
u = open(c).read()
old = "    Recorder \\\n    Seedvault \\\n    Twelve\n"
if "# local (95)" in u:
    print("(95 Seedvault): already")
elif u.count(old) == 1:
    u = u.replace(old, "    Recorder \\\n    Twelve\n") + "\n# local (95): Seedvault dropped for athene (system partition space)\n"
    open(c, "w").write(u)
    print("(95 Seedvault): ok")
else:
    print("!!! PATCH FAILED: (95) common_mobile_full.mk")
