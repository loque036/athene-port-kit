# local (211): streamed `adb install` failed again under SELinux enforcing:
#   Error: failed to write; splice failed: EINVAL (Invalid argument)
#   avc: denied { getopt } for scontext=u:r:system_server:s0 tcontext=u:r:shell:s0
#        tclass=unix_stream_socket
# Fix 179 (tested while SELinux was still permissive) asks the input socket for its domain with
# getsockopt(SO_DOMAIN) and only then avoids splice(2), which 3.10 cannot do from an AF_UNIX
# socket. Enforcing policy does not let system_server getopt on the shell's socket, so the check
# said "not AF_UNIX" and the copy spliced again. When the domain cannot be read, take the
# userspace copy (always correct, only slower for TCP sockets).
# Run from /src. Needs fix 179.
p = "frameworks/base/core/java/android/os/FileUtils.java"
s = open(p).read()
old = """                    == android.system.OsConstants.AF_UNIX;
        } catch (ErrnoException e) {
            return false;
        }
    }
"""
new = """                    == android.system.OsConstants.AF_UNIX;
        } catch (ErrnoException e) {
            // local (211): SELinux may deny getopt on another domain's socket (system_server on
            // adbd's shell socket); assume AF_UNIX so the copy does not splice.
            return true;
        }
    }
"""
if "local (211)" in s:
    print("(211): already")
elif s.count(old) != 1:
    print("!!! PATCH FAILED: (211) %s" % p)
else:
    open(p, "w").write(s.replace(old, new))
    print("(211): FileUtils.copy: unknown socket domain -> userspace copy")
