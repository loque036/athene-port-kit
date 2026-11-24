#!/usr/bin/env python3
"""Remove whole-line package names (from a list file) from makefile variable lists.
usage: drop-packages.py LISTFILE MAKEFILE..."""
import sys

BS = chr(92)  # backslash
names = set(open(sys.argv[1]).read().split())
for mk in sys.argv[2:]:
    out = []
    for line in open(mk).read().split("\n"):
        t = line.strip()
        cont = t.endswith(BS)
        name = t[:-1].strip() if cont else t
        if name in names and " " not in name:
            # dropped the last item of a list: remove the dangling continuation on the previous line
            if not cont and out and out[-1].rstrip().endswith(BS):
                out[-1] = out[-1].rstrip()[:-1].rstrip()
            continue
        out.append(line)
    open(mk, "w").write("\n".join(out))
