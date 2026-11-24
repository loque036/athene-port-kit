# Patch scripts rewrite unchanged files; restore their mtimes so soong does not re-analyse every build.
# usage: keep-mtimes.py save|restore <list> <state.json>. Run from /src.
import sys, os, json, hashlib
mode, lst, state = sys.argv[1:4]
sha = lambda p: hashlib.sha256(open(p, "rb").read()).hexdigest()
if mode == "save":
    d = {}
    for p in open(lst).read().splitlines():
        if os.path.isfile(p) and not os.path.islink(p):
            st = os.stat(p)
            d[p] = [sha(p), st.st_atime_ns, st.st_mtime_ns]
    json.dump(d, open(state, "w"))
    print("keep-mtimes: saved %d" % len(d))
else:
    n = 0
    for p, (h, a, m) in json.load(open(state)).items():
        if os.path.isfile(p) and os.stat(p).st_mtime_ns != m and sha(p) == h:
            os.utime(p, ns=(a, m))
            n += 1
    print("keep-mtimes: restored %d unchanged files" % n)
