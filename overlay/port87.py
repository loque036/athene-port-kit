# local (87): port the 22.2 no-eBPF / fsgen patches to lineage-23.2 sources. Run from /src (or /build/athene).
import re, sys
def edit(p, old, new, count=1):
    s = open(p).read()
    if new in s: print("already:", p); return
    if s.count(old) < 1: print("!!! PORT FAILED:", p, repr(old[:60])); return
    s = s.replace(old, new, count); open(p, "w").write(s); print("edited:", p)
C = "packages/modules/Connectivity/"
for rc in ["netbpfload.31rc", "netbpfload.33rc", "netbpfload.35rc", "netbpfload.rc"]:
    p = C + "bpf/loader/" + rc
    lines = open(p).read().split("\n"); out = []; n = 0
    for l in lines:
        if l.strip().startswith("reboot_on_failure"):
            ind = l[:len(l) - len(l.lstrip())]
            out.append(ind + "# local (athene): disabled for the 3.10 kernel (no usable eBPF)")
            out.append(ind + "# " + l.strip()); n += 1
        else: out.append(l)
    open(p, "w").write("\n".join(out)); print(rc, "reboot_on_failure commented:", n)
edit(C + "bpf/netd/NetdUpdatable.cpp",
     "<< ret.msg();\n        abort();",
     "<< ret.msg();\n        // local (athene, 3.10 kernel): keep netd up without BPF programs\n        return 0;")
edit(C + "service/jni/com_android_server_connectivity_ClatCoordinator.cpp",
     "    if (fatal) abort();",
     "    // local (athene, 3.10 bpffs has no per-directory genfscon labels): report only, do not abort system_server\n    if (fatal) ALOGE(\"clat bpf permission/label mismatch (ignored)\");")
edit("packages/modules/DnsResolver/DnsProxyListener.cpp",
     "<< \": ADnsHelper_init failed \" << strerror(-ret);\n        abort();",
     "<< \": ADnsHelper_init failed \" << strerror(-ret);\n        // local (athene, 3.10 kernel): no BPF maps -> run without the uid blocking check\n        return nullptr;")
E = "build/soong/etc/prebuilt_etc.go"
edit(E, "\tctx.RegisterModuleType(\"prebuilt_lib\", PrebuiltLibFactory)\n",
     "\tctx.RegisterModuleType(\"prebuilt_lib\", PrebuiltLibFactory)\n\t// local (athene 74/87)\n\tctx.RegisterModuleType(\"prebuilt_copyfiles_lib64\", PrebuiltCopyFilesLib64Factory)\n")
edit(E, "// prebuilt_gpu is for a prebuilt artifact in <partition>/gpu directory.",
     "// local (athene 74/87): PRODUCT_COPY_FILES blobs under lib64/ converted by fsgen. The renderscript\n"
     "// factory is MultilibBoth and maps lib/ to lib64/, so lib/ and lib64/ copies of one blob collided.\n"
     "func PrebuiltCopyFilesLib64Factory() android.Module {\n\tmodule := &PrebuiltEtc{}\n\tmodule.socInstallDirBase = \"lib64\"\n"
     "\tInitPrebuiltEtcModule(module, \"lib64\")\n\tandroid.InitAndroidArchModule(module, android.DeviceSupported, android.MultilibFirst)\n"
     "\tandroid.InitDefaultableModule(module)\n\treturn module\n}\n\n// prebuilt_gpu is for a prebuilt artifact in <partition>/gpu directory.")
edit("build/soong/fsgen/prebuilt_etc_modules_gen.go",
     "\t\t\"lib64\":               etc.PrebuiltRenderScriptBitcodeFactory,",
     "\t\t\"lib64\":               etc.PrebuiltCopyFilesLib64Factory, // local (athene 74/87)")
