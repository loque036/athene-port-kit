# local (124): real XT1622 system partition is 2560 MiB (blockdev + fastboot getvar, 2026-11-22).
# Also undoes fix 117 (optional apps), which was only needed because of the wrong size. Run from /src.
import subprocess, difflib, glob
from fixlib24 import edit
edit("124a", "device/motorola/athene/BoardConfig.mk",
     "BOARD_SYSTEMIMAGE_PARTITION_SIZE := 2600255488    # 2539312 * 1024 mmcblk0p47",
     "BOARD_SYSTEMIMAGE_PARTITION_SIZE := 2684354560    # local (124): 2621440 * 1024 mmcblk0p47")
names = set("Aperture Twelve Etar Backgrounds Updater Jelly Recorder EasterEgg Camelot PhotoTable BasicDreams AvatarPicker".split())
bs = chr(92)
n = 0
for repo, sub in (("vendor/lineage", "config"), ("build/make", "target/product")):
    for path in sorted(glob.glob("%s/%s/*.mk" % (repo, sub))):
        rel = path[len(repo) + 1:]
        r = subprocess.run(["git", "-c", "safe.directory=*", "-C", repo, "show", "HEAD:" + rel],
                           capture_output=True, text=True)
        if r.returncode:
            continue
        a = r.stdout.split("\n")
        b = open(path).read().split("\n")
        changed = False
        for op, a1, a2, b1, b2 in difflib.SequenceMatcher(None, a, b, False).get_opcodes():
            if op != "replace" or a2 - a1 != b2 - b1:
                continue
            for i in range(a2 - a1):
                if a[a1 + i].strip().rstrip(bs).strip() in names and b[b1 + i].strip() in ("", bs):
                    b[b1 + i] = a[a1 + i]
                    changed = True
                    n += 1
        if changed:
            open(path, "w").write("\n".join(b))
print("(124b): restored %d app lines" % n)

# (124c) Recorder/Twelve share a hunk with fix 95's Seedvault removal, so put them back by anchor
p = "vendor/lineage/config/common_mobile_full.mk"
i, nl = "    ", chr(10)
s = open(p).read()
old = i + "Profiles " + bs + nl + i + bs + nl + i + nl
new = i + "Profiles " + bs + nl + i + "Recorder " + bs + nl + i + "Twelve" + nl
if new in s:
    print("(124c): already")
elif s.count(old) != 1:
    print("!!! PATCH FAILED: (124c) anchor")
else:
    open(p, "w").write(s.replace(old, new))
    print("(124c): ok")
