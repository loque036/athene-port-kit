import re
def ed(p, old, new, n=1):
    s = open(p).read()
    if new in s: print("already", p); return
    assert s.count(old) == n, (p, s.count(old))
    open(p, "w").write(s.replace(old, new)); print("edited", p)
C = "packages/modules/Connectivity/"
fail = """            ALOGE("--- DO NOT EXPECT SYSTEM TO BOOT SUCCESSFULLY ---");
            sleep(20);
            return 2;"""
ed(C+"bpf/loader/NetBpfLoad.cpp", fail, """            ALOGE("--- DO NOT EXPECT SYSTEM TO BOOT SUCCESSFULLY ---");
            // local (athene, 3.10 eBPF backport): continue with the remaining locations
            continue;""")
for rc in ("netbpfload.33rc", "netbpfload.35rc", "netbpfload.rc"):
    p = C+"bpf/loader/"+rc; s = open(p).read()
    s2 = re.sub(r"^(\s*)(reboot_on_failure .*)$", r"\1# local (athene): disabled for the 3.10 eBPF backport\n\1# \2", s, flags=re.M)
    if s2 != s: open(p, "w").write(s2); print("edited", p)
ed(C+"bpf/netd/NetdUpdatable.cpp", """ret.msg();
        abort();""", """ret.msg();
        // local (athene, 3.10 eBPF backport): keep netd up without BPF programs
        return 0;""")
ed(C+"service/jni/com_android_server_connectivity_ClatCoordinator.cpp", "    if (fatal) abort();",
   "    // local (athene, 3.10 bpffs has no per-directory genfscon labels): report only, do not abort system_server\n    if (fatal) ALOGE(\"clat bpf permission/label mismatch (ignored)\");")
ed("system/bpf/loader/Loader.cpp", """            ALOGE("--- DO NOT EXPECT SYSTEM TO BOOT SUCCESSFULLY ---");
            sleep(20);
            exit(121);""", """            ALOGE("--- DO NOT EXPECT SYSTEM TO BOOT SUCCESSFULLY ---");
            // local (athene, 3.10 eBPF backport): continue with the remaining locations
            continue;""")
