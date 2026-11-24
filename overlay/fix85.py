# local (85): drop nano_recovery (nano + ncurses + terminfo) so the 22.2 recovery fits p29
p = "vendor/lineage/config/common.mk"
lines = open(p).read().split("\n")
out = []
i = 0
while i < len(lines):
    if lines[i].strip() == "PRODUCT_PACKAGES += \\" and i + 1 < len(lines) and lines[i + 1].strip() == "nano_recovery":
        out.append("# local (85) dropped: PRODUCT_PACKAGES += nano_recovery")
        i += 2
        continue
    out.append(lines[i])
    i += 1
s = "\n".join(out)
open(p, "w").write(s)
bad = any(l.strip() == "nano_recovery" for l in out)
print("nano_recovery (85):", "!!! PATCH FAILED: (85)" if bad else "ok")
