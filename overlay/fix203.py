# local (203): the launcher (Trebuchet) crashed in the recent-apps screen:
#   W HWUI: mmap failed, error 1 (Operation not permitted)
#   java.lang.RuntimeException: Could not allocate bitmap data.
#     at android.graphics.Bitmap.nativeCreateFromParcel ... TaskIconCache.getIcon
# Seen with browser tabs in recents (their task icon is a bitmap that system_server sends to the
# launcher). Caused by fix 144: on kernels without F_SEAL_FUTURE_WRITE it seals an immutable
# bitmap's memfd with F_SEAL_WRITE instead. Before Linux 6.7, F_SEAL_WRITE also refuses read-only
# MAP_SHARED mappings (VM_MAYWRITE is still set), so the receiver's mmap(PROT_READ) fails with
# EPERM. Fix: on that fallback, seal only the size; for an immutable bitmap, move the pixels to
# an ashmem region made read-only with ashmem_set_prot_region (libcutils uses /dev/ashmem on this
# kernel, which allows read-only shared mappings). If ashmem fails, keep the size-sealed memfd.
# Needs fix 144 applied first. Run from /src.
p = "frameworks/base/libs/hwui/jni/Bitmap.cpp"
s = open(p).read()
old = """            // local (144): kernels before 5.1 (athene 3.10) do not know F_SEAL_FUTURE_WRITE and
            // return EINVAL. With no writable mappings F_SEAL_WRITE is equivalent (see above).
            if (errno != EINVAL || fcntl(fd, F_ADD_SEALS, F_SEAL_GROW | F_SEAL_SHRINK
                    | (immutable ? F_SEAL_WRITE : 0))) {
                return STATUS_UNKNOWN_ERROR;
            }
        }
"""
new = """            // local (144, 203): kernels before 5.1 (athene 3.10) do not know F_SEAL_FUTURE_WRITE
            // and return EINVAL. F_SEAL_WRITE is no replacement: before Linux 6.7 it also refuses
            // read-only shared mappings, so the receiver's mmap failed with EPERM (203). Seal only
            // the size, and put an immutable bitmap in a read-only ashmem region instead.
            if (errno != EINVAL || fcntl(fd, F_ADD_SEALS, F_SEAL_GROW | F_SEAL_SHRINK)) {
                return STATUS_UNKNOWN_ERROR;
            }
            if (immutable) {
                base::unique_fd afd(ashmem_create_region(ashmemId.c_str(), size));
                if (afd.get() >= 0) {
                    void* addr = mmap(nullptr, size, PROT_READ | PROT_WRITE, MAP_SHARED,
                                      afd.get(), 0);
                    if (addr != MAP_FAILED) {
                        memcpy(addr, data, size);
                        munmap(addr, size);
                        if (ashmem_set_prot_region(afd.get(), PROT_READ) == 0) {
                            fd = std::move(afd);
                        }
                    }
                }
            }
        }
"""
if "local (144, 203)" in s:
    print("(203): already")
elif s.count(old) != 1:
    print("!!! PATCH FAILED: (203) %s" % p)
else:
    s = s.replace(old, new)
    if "#include <cutils/ashmem.h>" not in s:
        s = s.replace("#include <com_android_graphics_hwui_flags.h>\n",
                      "#include <com_android_graphics_hwui_flags.h>\n#include <cutils/ashmem.h>\n", 1)
    open(p, "w").write(s)
    print("(203): bitmap parcel blobs: size seal only, immutable ones in read-only ashmem")
