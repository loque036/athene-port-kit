#!/usr/bin/env python3
"""(43) Drop PRODUCT_COPY_FILES blob lines whose destination (after ':') ends with one of the paths in LISTFILE.
usage: drop-blobs.py LISTFILE MAKEFILE...   Idempotent."""
import sys

BS = chr(92)
want = [l.strip() for l in open(sys.argv[1]) if l.strip() and not l.startswith("#")]
for mk in sys.argv[2:]:
    out, n = [], 0
    for line in open(mk).read().split("\n"):
        t = line.strip().rstrip(BS).strip()
        dst = t.split(":", 1)[1] if ":" in t else ""
        if dst and any(dst.endswith("/" + w) for w in want):
            n += 1
            if not line.rstrip().endswith(BS) and out and out[-1].rstrip().endswith(BS):
                out[-1] = out[-1].rstrip()[:-1].rstrip()
            continue
        out.append(line)
    open(mk, "w").write("\n".join(out))
    print("drop-blobs: %s: %d removed" % (mk, n))
