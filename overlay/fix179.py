# local (179): streamed `adb install` (and anything else that copies from a Unix socket with
# FileUtils.copy) failed with "splice failed: EINVAL".
# FileUtils.copy() hands socket copies to copyInternalSpliceSocket(), which splices
# socket -> pipe -> file. Splicing FROM an AF_UNIX stream socket needs unix_stream_splice_read,
# added in Linux 4.2; on athene's 3.10 kernel the first splice(2) returns EINVAL, and unlike the
# sendfile path there is no fallback, so the install session write aborts.
# Fix: when the input is an AF_UNIX socket, use the userspace copy (TCP sockets still splice).
# Run from /src.
import sys
sys.path.insert(0, "/jobs/overlay")
from fixlib24 import edit

P = "frameworks/base/core/java/android/os/FileUtils.java"
edit("179", P,
     "                final StructStat st_out = Os.fstat(out);\n"
     "                if (S_ISREG(st_in.st_mode) && S_ISREG(st_out.st_mode)) {\n",
     "                final StructStat st_out = Os.fstat(out);\n"
     "                // local (179): kernels before 4.2 cannot splice(2) from an AF_UNIX stream\n"
     "                // socket (EINVAL), e.g. the socket of a streamed `adb install`.\n"
     "                if (S_ISSOCK(st_in.st_mode) && isUnixSocket(in)) {\n"
     "                    return copyInternalUserspace(in, out, count, signal, executor, listener);\n"
     "                }\n"
     "                if (S_ISREG(st_in.st_mode) && S_ISREG(st_out.st_mode)) {\n",
     mark="local (179): kernels before 4.2")
edit("179", P,
     "    /**\n"
     "     * Requires one of input or output to be a pipe.\n",
     "    // local (179): true if fd is an AF_UNIX socket (see copy()).\n"
     "    private static boolean isUnixSocket(FileDescriptor fd) {\n"
     "        try {\n"
     "            return Os.getsockoptInt(fd, android.system.OsConstants.SOL_SOCKET,\n"
     "                    android.system.OsConstants.SO_DOMAIN) == android.system.OsConstants.AF_UNIX;\n"
     "        } catch (ErrnoException e) {\n"
     "            return false;\n"
     "        }\n"
     "    }\n"
     "\n"
     "    /**\n"
     "     * Requires one of input or output to be a pipe.\n",
     mark="private static boolean isUnixSocket(")
# Trees patched by the first version of this fix use OsConstants.SO_DOMAIN, which does not compile
# (hidden from the framework); switch them to the literal.
edit("179", P,
     "            return Os.getsockoptInt(fd, android.system.OsConstants.SOL_SOCKET,\n"
     "                    android.system.OsConstants.SO_DOMAIN) == android.system.OsConstants.AF_UNIX;\n",
     "            // SO_DOMAIN (39 on Linux) is not in the framework's OsConstants API surface.\n"
     "            return Os.getsockoptInt(fd, android.system.OsConstants.SOL_SOCKET, 39 /* SO_DOMAIN */)\n"
     "                    == android.system.OsConstants.AF_UNIX;\n",
     mark="39 /* SO_DOMAIN */")
