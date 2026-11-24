#!/usr/bin/env python3
# One-shot: port the 23.2 nobpf / refbase / f2fs patches to the lineage-24.0 tree (run from /src), then
# patches are regenerated from git diff by the caller.
import re, sys
NL = chr(10)
bad = []
def sub(path, old, new, tag, count=1):
    s = open(path).read()
    if tag in s: print("already", path, tag); return
    n = s.count(old)
    if n != count: bad.append("%s %s matches=%d" % (path, tag, n)); return
    open(path, "w").write(s.replace(old, new)); print("ok", path, tag)

# netd
sub("system/netd/server/Controllers.cpp",
    "        // a mainline update breaking things." + NL + "        exit(2);",
    "        // a mainline update breaking things." + NL + "        // local (athene, 3.10 eBPF backport): the xt_bpf programs are not loaded yet -> keep netd up" + NL + "        // without bandwidth accounting instead of crash-looping the system.",
    "local (athene, 3.10 eBPF backport)")
sub("system/netd/server/main.cpp",
    "        ALOGE(\"libnetd_updatable_init failed\");" + NL + "        exit(1);",
    "        ALOGE(\"libnetd_updatable_init failed\");" + NL + "        // local (athene, 3.10 kernel): continue without eBPF instead of crash looping netd + zygote" + NL + "        gLog.error(\"continuing without libnetd_updatable (legacy kernel)\");",
    "local (athene, 3.10 kernel)")
# Connectivity rc files
for rc in ["netbpfload.31rc", "netbpfload.33rc", "netbpfload.35rc", "netbpfload.rc"]:
    p = "packages/modules/Connectivity/bpf/loader/" + rc
    s = open(p).read()
    if "local (athene): disabled" in s: print("already", p); continue
    s2, n = re.subn(r"(?m)^    reboot_on_failure (reboot,[a-z-]+)$", "    # local (athene): disabled for the 3.10 kernel (no usable eBPF)" + NL + r"    # reboot_on_failure \1", s)
    if n != 1: bad.append("%s reboot_on_failure matches=%d" % (p, n)); continue
    open(p, "w").write(s2); print("ok", p)
sub("packages/modules/Connectivity/bpf/netd/NetdUpdatable.cpp",
    "        LOG(ERROR) << __func__ << \": Failed: \" << ret.error().message();" + NL + "        abort();",
    "        LOG(ERROR) << __func__ << \": Failed: \" << ret.error().message();" + NL + "        // local (athene, 3.10 kernel): keep netd up without BPF programs" + NL + "        return 0;",
    "local (athene, 3.10 kernel)")
sub("packages/modules/Connectivity/service/jni/com_android_server_connectivity_ClatCoordinator.cpp",
    "    if (fatal) abort();",
    "    // local (athene, 3.10 bpffs has no per-directory genfscon labels): report only, do not abort system_server" + NL + "    if (fatal) ALOGE(\"clat bpf permission/label mismatch (ignored)\");",
    "local (athene, 3.10 bpffs")
# DnsResolver
sub("packages/modules/DnsResolver/DnsProxyListener.cpp",
    "    if (ADnsHelper_init()) abort();",
    "    // local (athene, 3.10 kernel): no BPF maps -> run without the uid blocking check (lookups then fail = not blocked)" + NL + "    if (ADnsHelper_init()) LOG(ERROR) << \"ADnsHelper_init failed (ignored, legacy kernel)\";",
    "local (athene, 3.10 kernel)")
if bad:
    print("FAILED:" + NL + NL.join(bad)); sys.exit(1)
