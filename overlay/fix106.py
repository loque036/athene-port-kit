# local (106): A16 BpfMapRO's constructor aborts when the pinned map does not exist ("mMapFd is not valid"), so
# libmeminfo's isValid() checks after it never run. On athene (3.10, no BPF programs) the gpuMem tracepoint
# program/map are never loaded -> system_server aborts in ReadProcessGpuUsageKb via
# AppProfiler.reportMemUsage ~20 s after start (tombstone fix 105, 2026-11-19). Check the pin exists first (same
# idea as LOS 20 fix 35 for gpuservice). Run from /src.
NL = chr(10)
p = "system/memory/libmeminfo/sysmeminfo.cpp"
s = open(p).read()
old = "    auto map = bpf::BpfMapRO<uint64_t, uint64_t>(kBpfGpuMemTotalMap);" + NL
new = ("    // local (106): BpfMapRO aborts on a missing pin (no BPF programs on the 3.10 kernel)" + NL +
       "    if (access(kBpfGpuMemTotalMap, F_OK)) return false;" + NL + old)
if "local (106)" in s:
    print("(local (106)): already")
elif s.count(old) != 2:
    print("!!! PATCH FAILED: (106) %s matches=%d (want 2)" % (p, s.count(old)))
else:
    open(p, "w").write(s.replace(old, new))
    print("(local (106)): ok")
