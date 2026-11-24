# local (104): A16 aconfig flag storage lives at the hard-coded /metadata/aconfig. athene has no /metadata
# (the "metadata" partition holds the FDE key: TARGET_USES_METADATA_AS_FDE_KEY, must not be mounted/formatted),
# so aconfigd had nowhere to write, every flag package read "not found" -> featureFlag-gated permissions (RANGING)
# were dropped -> system_server "Missing permission definition ... app op 151" (logcat fix 103e, 2026-11-19).
# A15 fell back to the old flag storage. Fix: /metadata root dir (BOARD_ROOT_EXTRA_FOLDERS, NOT
# BOARD_USES_METADATA_PARTITION: that adds "erase metadata" to wipe OTAs) + tmpfs mounted first thing in early-init;
# aconfigd re-creates the boot storage from /system every boot. Run from /src.
NL = chr(10)

def patch(path, old, new, tag):
    s = open(path).read()
    if tag in s:
        print("(%s): already" % tag); return
    if s.count(old) != 1:
        print("!!! PATCH FAILED: (%s) %s, matches=%d" % (tag, path, s.count(old))); return
    open(path, "w").write(s.replace(old, new, 1))
    print("(%s): ok" % tag)

patch("device/motorola/athene/BoardConfig.mk",
      "BOARD_ROOT_EXTRA_FOLDERS := persist" + NL,
      "# local (104a): /metadata mount point for the aconfig tmpfs (no metadata partition use)" + NL +
      "BOARD_ROOT_EXTRA_FOLDERS := persist metadata" + NL,
      "local (104a)")
if "on early-init\n    # Disable sysrq from keyboard" in open("system/core/rootdir/init.rc").read(): patch("system/core/rootdir/init.rc",
      "on early-init" + NL + "    # Disable sysrq from keyboard" + NL,
      "on early-init" + NL +
      "    # local (104b): athene has no /metadata partition (metadata = FDE key); tmpfs for aconfig storage" + NL +
      "    mount tmpfs tmpfs /metadata nosuid nodev noexec mode=0755,uid=0,gid=0" + NL +
      "    # Disable sysrq from keyboard" + NL,
      "local (104b)")
# local (104b, 24.0+): the "# Disable sysrq" comment is gone from init.rc -> anchor on the bare "on early-init" line
_s = open("system/core/rootdir/init.rc").read()
if "local (104b)" not in _s and _s.count("\non early-init\n") == 1:
    _s = _s.replace("\non early-init\n", "\non early-init\n"
        "    # local (104b): athene has no /metadata partition (metadata = FDE key); tmpfs for aconfig storage\n"
        "    mount tmpfs tmpfs /metadata nosuid nodev noexec mode=0755,uid=0,gid=0\n", 1)
    open("system/core/rootdir/init.rc", "w").write(_s)
    print("(local (104b) 24.0 anchor): ok")
