# local (147): posix_spawn(POSIX_SPAWN_CLOEXEC_DEFAULT) on kernels without close_range().
# Wi-Fi hotspot switched itself off right after starting (found 2026-11-24): netd starts dnsmasq
# with posix_spawn(... POSIX_SPAWN_CLOEXEC_DEFAULT), and bionic implements that flag only with
# close_range(3, ~0U, CLOSE_RANGE_CLOEXEC) (Linux 5.11). The 3.10 kernel has no close_range
# (kernel log: "binder:616_3: syscall 436"), so the child did _exit(127) before dnsmasq ran,
# netd got "Failed to send update command to dnsmasq (Broken pipe)", setting the DNS
# forwarders failed and Tethering stopped the hotspot. Every other user of this flag broke too.
# Fall back to marking fds close-on-exec one by one with fcntl() (plain syscalls only, so it is
# safe in the vfork child), up to RLIMIT_NOFILE.
# Run from /src.
p = "bionic/libc/bionic/spawn.cpp"
s = open(p).read()
old = """    if (close_range(3, ~0U, CLOSE_RANGE_CLOEXEC)) _exit(127);
"""
new = """    if (close_range(3, ~0U, CLOSE_RANGE_CLOEXEC)) {
      // local (147): close_range() needs Linux 5.11; old kernels (athene 3.10) return ENOSYS.
      // Fall back to fcntl() on every possible fd (syscalls only: we may be in a vfork child).
      if (errno != ENOSYS && errno != EINVAL) _exit(127);
      struct rlimit rl;
      int max_fd = (getrlimit(RLIMIT_NOFILE, &rl) == 0 && rl.rlim_cur != RLIM_INFINITY &&
                    rl.rlim_cur < 65536) ? static_cast<int>(rl.rlim_cur) : 65536;
      for (int fd = 3; fd < max_fd; ++fd) {
        int fd_flags = fcntl(fd, F_GETFD);
        if (fd_flags != -1 && (fd_flags & FD_CLOEXEC) == 0 &&
            fcntl(fd, F_SETFD, fd_flags | FD_CLOEXEC) == -1) {
          _exit(127);
        }
      }
    }
"""
if "local (147)" in s:
    print("(147): already")
elif s.count(old) != 1:
    print("!!! PATCH FAILED: (147) %s" % p)
else:
    open(p, "w").write(s.replace(old, new))
    print("(147): ok")
