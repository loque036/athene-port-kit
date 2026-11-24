# local (97): Android 16 bionic arc4random requires MADV_WIPEONFORK (Linux 4.14+). On the 3.10 kernel
# madvise() returns EINVAL -> async_safe_fatal -> abort(); PID 1 ignores SIGABRT so abort() ends in
# _exit(127) -> "Kernel panic - Attempted to kill init! exitcode=0x00007f00" at 3.3 s (ramoops 2026-11-18).
# Fallback: OpenBSD's classic getpid()-based fork detection when WIPEONFORK is unsupported. Run from /src.
p = "bionic/libc/upstream-openbsd/android/include/arc4random.h"
s = open(p).read()
if "local (97)" in s:
    print("(97 arc4random): already")
else:
    ok = True
    inc_old = "#include <sys/prctl.h>\n"
    inc_new = "#include <sys/prctl.h>\n#include <errno.h>   // local (97)\n#include <string.h>\n#include <unistd.h>\n"
    fd_old = ("static inline void _rs_forkdetect(void) {\n"
              "  // Not needed thanks to the MADV_WIPEONFORK below.\n"
              "}\n")
    fd_new = ("// local (97): kernels < 4.14 have no MADV_WIPEONFORK -> fall back to OpenBSD's pid check.\n"
              "static int _rs_wipeonfork_unsupported;\n\n"
              "static inline void _rs_forkdetect(void) {\n"
              "  // Not needed thanks to the MADV_WIPEONFORK below (when the kernel supports it).\n"
              "  static pid_t _rs_pid = 0;\n"
              "  if (!_rs_wipeonfork_unsupported) return;\n"
              "  pid_t pid = getpid();\n"
              "  if (_rs_pid == 0 || _rs_pid != pid) {\n"
              "    _rs_pid = pid;\n"
              "    if (rs) memset(rs, 0, sizeof(*rs));\n"
              "  }\n"
              "}\n")
    mf_old = ("  if (madvise(p, size, MADV_WIPEONFORK) == -1) {\n"
              "    async_safe_fatal(\"arc4random data MADV_WIPEONFORK failed: %m\");\n"
              "  }\n")
    mf_new = ("  if (madvise(p, size, MADV_WIPEONFORK) == -1) {\n"
              "    if (errno != EINVAL) async_safe_fatal(\"arc4random data MADV_WIPEONFORK failed: %m\");\n"
              "    _rs_wipeonfork_unsupported = 1;  // local (97)\n"
              "  }\n")
    for o in (inc_old, fd_old, mf_old):
        if s.count(o) != 1:
            print("!!! PATCH FAILED: (97) arc4random.h anchor matches=%d: %r" % (s.count(o), o[:40]))
            ok = False
    if ok:
        s = s.replace(inc_old, inc_new).replace(fd_old, fd_new).replace(mf_old, mf_new)
        open(p, "w").write(s)
        print("(97 arc4random): ok")
