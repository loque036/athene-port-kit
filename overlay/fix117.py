# local (117): LOS 24 system.img tree 2520 MiB > 2479 MiB partition (run 5, 2026-11-21).
# Drop optional apps (~52 MiB): camera (broken anyway), music, calendar, wallpapers app,
# OTA updater (unofficial build), browser, recorder, PDF viewer, dreams, easter egg, avatar picker.
# Names are blanked in place so make line continuations stay intact. Run from /src.
import re, glob
names = ["Aperture","Twelve","Etar","Backgrounds","Updater","Jelly","Recorder",
         "EasterEgg","Camelot","PhotoTable","BasicDreams","AvatarPicker"]
files = glob.glob("vendor/lineage/config/*.mk") + glob.glob("build/make/target/product/*.mk")
hit = set()
for f in files:
    t = open(f).read()
    n = t
    for nm in names:
        pat = re.compile(r"^([ \t]+)" + nm + r"([ \t]*\x5c?)[ \t]*$", re.M)
        if pat.search(n):
            hit.add(nm)
            n = pat.sub(lambda m: m.group(1) + m.group(2).strip(), n)
    if n != t:
        open(f, "w").write(n)
        print("(117): " + f)
for nm in names:
    if nm in hit:
        continue
    if any(re.search(r"^[ \t]+" + nm + r"[ \t]*\x5c?[ \t]*$", open(f).read(), re.M) for f in files):
        print("!!! PATCH FAILED: (117) " + nm)
print("(117): removed this run: " + " ".join(sorted(hit)) if hit else "(117): already")
