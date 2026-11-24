# local (103): A16 netbpfload made its minimum kernel version checks fatal (S/T 4.9 -> exit 3, U 4.14 -> 4,
# V 4.19 -> 5, 25Q2 5.4 -> 6). athene runs 3.10 with the bpf-port backport -> bpfloader exited 3 before loading
# anything, /sys/fs/bpf stayed empty, system_server died in NetworkStatsService "Cannot open netd configuration
# map" (dmesg fix 102 boot, 2026-11-19). A15 only warned. Turn them into warnings. Run from /src.
p = "packages/modules/Connectivity/bpf/loader/NetBpfLoad.cpp"
s = open(p).read()
if "local (103)" in s:
    print("(local (103)): already")
else:
    bad = 0
    for msg, rc in (("Android S & T require kernel 4.9.", 3), ("Android U requires kernel 4.14.", 4),
                    ("Android V requires kernel 4.19.", 5), ("Android 25Q2 requires kernel 5.4.", 6)):
        old = '        ALOGE("%s");\n        return %d;\n' % (msg, rc)
        if s.count(old) != 1:
            print("!!! PATCH FAILED: (103) %r matches=%d" % (msg, s.count(old))); bad += 1; continue
        s = s.replace(old, '        ALOGW("%s");  // local (103): 3.10 bpf backport, not fatal\n' % msg)
    if not bad:
        open(p, "w").write(s)
        print("(local (103)): ok")

# b) next stop on device: exit 24 (no /proc/sys/net/core/bpf_jit_enable: 3.10 has no BPF JIT). Same for
#    bpf_jit_kallsyms (25) and the "no progs/maps yet" probes (32/33: BPF_*_GET_NEXT_ID needs 4.13+, not in the
#    3.10 backport). Warn and continue.
s = open(p).read()
if "local (103b)" in s:
    print("(local (103b)): already")
else:
    reps = [
        ('        if (!writeFile("/proc/sys/net/core/bpf_jit_enable", "1\\n")) return 24;\n',
         '        if (!writeFile("/proc/sys/net/core/bpf_jit_enable", "1\\n"))\n'
         '            ALOGW("no BPF JIT (3.10), continuing");  // local (103b)\n'),
        ('        if (!writeFile("/proc/sys/net/core/bpf_jit_kallsyms", "1\\n")) return 25;\n',
         '        if (!writeFile("/proc/sys/net/core/bpf_jit_kallsyms", "1\\n"))\n'
         '            ALOGW("no BPF JIT kallsyms (3.10), continuing");  // local (103b)\n'),
        ('            ALOGE("bpfGetNextProgId(zero) returned %u (errno %d)", progId, errno);\n            return 32;\n',
         '            ALOGW("bpfGetNextProgId(zero) returned %u (errno %d)", progId, errno);  // local (103b)\n'),
        ('            ALOGE("bpfGetNextMapId(zero) returned %u (errno %d)", mapId, errno);\n            return 33;\n',
         '            ALOGW("bpfGetNextMapId(zero) returned %u (errno %d)", mapId, errno);  // local (103b)\n'),
    ]
    bad = [o for o, n in reps if s.count(o) != 1]
    for o in bad:
        print("!!! PATCH FAILED: (103b) %r matches=%d" % (o[:60], s.count(o)))
    if not bad:
        for o, n in reps:
            s = s.replace(o, n)
        open(p, "w").write(s)
        print("(local (103b)): ok")

# c) after 103b the loader ran to "success" but skipped EVERY map ("requires kernel version 0x30a006c >= 0x4090000"),
#    so netd_shared stayed empty and system_server still died in BpfNetMaps (A16 opens configuration_map
#    unconditionally on T+). The 3.10 bpf-port backport has plain hash/array maps (+ renameat2 shim for pinning,
#    LOS 21 fix 69): create maps whose minimum is 4.9 anyway. Programs keep the real kernel version (still skipped,
#    as on 21/22), 5.x-only maps (ringbuf, sk_storage) stay skipped.
s = open(p).read()
NL = chr(10); Q = chr(34)
old = "        if (kernelVer < md[i].min_kver) {" + NL + "            ALOGD(" + Q + "skipping map %s which requires kernel version"
new = ("        // local (103c): 3.10 bpf backport, maps needing 4.9 are created anyway" + NL +
       "        if (kernelVer < md[i].min_kver && !(kernelVer < 0x4090000 && md[i].min_kver <= 0x4090000)) {" + NL +
       "            ALOGD(" + Q + "skipping map %s which requires kernel version")
if "local (103c)" in s:
    print("(local (103c)): already")
elif s.count(old) != 1:
    print("!!! PATCH FAILED: (103c) matches=%d" % s.count(old))
else:
    open(p, "w").write(s.replace(old, new, 1))
    print("(local (103c)): ok")

# d) one map type the 3.10 backport lacks would fail the whole object (netd.o -> no configuration_map again):
#    skip a map whose BPF_MAP_CREATE fails instead (logged by the ALOGE above).
s = open(p).read()
old = "        if (!fd.ok()) return -saved_errno;" + NL
new = ("        if (!fd.ok()) {  // local (103d): skip unsupported map on the 3.10 backport" + NL +
       "            mapFds.push_back(unique_fd());" + NL +
       "            continue;" + NL +
       "        }" + NL)
if "local (103d)" in s:
    print("(local (103d)): already")
elif s.count(old) != 1:
    print("!!! PATCH FAILED: (103d) matches=%d" % s.count(old))
else:
    open(p, "w").write(s.replace(old, new, 1))
    print("(local (103d)): ok")

# e) local_net_access_map is LPM_TRIE, skipped below 4.14 -> system_server "Cannot open local_net_access map"
#    (logcat fix 103d, 2026-11-19). Like the existing DEVMAP->ARRAY trick: create a HASH instead (same userspace
#    API; the programs using it are skipped on 3.10 anyway). Substituted maps drop BPF_F_NO_PREALLOC.
s = open(p).read()
reps = [
    ("    if (type == BPF_MAP_TYPE_LPM_TRIE && !isAtLeastKernelVersion(4, 14)) {" + NL +
     "        // On Linux Kernels older than 4.14 this map type doesn't exist - autoskip." + NL +
     "        return false;" + NL,
     "    if (type == BPF_MAP_TYPE_LPM_TRIE && !isAtLeastKernelVersion(4, 14)) {" + NL +
     "        // local (103e): approximated by HASH in sanitizeMapType on the 3.10 backport" + NL +
     "        return true;" + NL),
    ("static enum bpf_map_type sanitizeMapType(enum bpf_map_type type) {" + NL,
     "static enum bpf_map_type sanitizeMapType(enum bpf_map_type type) {" + NL +
     "    // local (103e): no LPM_TRIE before 4.14, HASH has the same userspace API" + NL +
     "    if (type == BPF_MAP_TYPE_LPM_TRIE && !isAtLeastKernelVersion(4, 14)) return BPF_MAP_TYPE_HASH;" + NL),
    ("              .map_flags = sanitizeMapFlags(md[i].map_flags)," + NL,
     "              .map_flags = sanitizeMapFlags(md[i].map_flags) &" + NL +
     "                           ((type != md[i].type) ? ~(unsigned)BPF_F_NO_PREALLOC : ~0u),  // local (103e)" + NL),
]
if "local (103e)" in s:
    print("(local (103e)): already")
else:
    bad = [o for o, n in reps if s.count(o) != 1]
    for o in bad:
        print("!!! PATCH FAILED: (103e) %r matches=%d" % (o[:60], s.count(o)))
    if not bad:
        for o, n in reps:
            s = s.replace(o, n, 1)
        open(p, "w").write(s)
        print("(local (103e)): ok")
