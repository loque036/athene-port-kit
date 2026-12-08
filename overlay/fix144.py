# local (144): bitmaps sent through a Parcel (widgets, notifications, media art) failed on 3.10:
#   java.lang.RuntimeException: Could not copy bitmap to parcel blob.
#     at android.graphics.Bitmap.nativeWriteToParcel ... RemoteViews ... updateAppWidgetIds
# Seen as the music app (Twelve) crashing while Bluetooth headphones were connected (it updates
# its widget with the album art). hwui's writeBlob() puts the pixels in a memfd and seals it with
# F_SEAL_FUTURE_WRITE, a seal added in Linux 5.1. The athene kernel has memfd_create (backport)
# but only the original seals, so fcntl(F_ADD_SEALS) fails with EINVAL.
# The code comment says that here, with no writable mappings, F_SEAL_FUTURE_WRITE and F_SEAL_WRITE
# are functionally equivalent, so retry with F_SEAL_WRITE when the kernel rejects the new seal.
# Run from /src.
p = "frameworks/base/libs/hwui/jni/Bitmap.cpp"
s = open(p).read()
old = """                    | (immutable ? F_SEAL_FUTURE_WRITE : 0))) {
            return STATUS_UNKNOWN_ERROR;
        }
"""
new = """                    | (immutable ? F_SEAL_FUTURE_WRITE : 0))) {
            // local (144): kernels before 5.1 (athene 3.10) do not know F_SEAL_FUTURE_WRITE and
            // return EINVAL. With no writable mappings F_SEAL_WRITE is equivalent (see above).
            if (errno != EINVAL || fcntl(fd, F_ADD_SEALS, F_SEAL_GROW | F_SEAL_SHRINK
                    | (immutable ? F_SEAL_WRITE : 0))) {
                return STATUS_UNKNOWN_ERROR;
            }
        }
"""
if "local (144)" in s or "local (144, 203)" in s:
    print("(144): already")
elif s.count(old) != 1:
    print("!!! PATCH FAILED: (144) %s" % p)
else:
    if "#include <errno.h>" not in s:
        s = s.replace("#include <fcntl.h>\n", "#include <errno.h>\n#include <fcntl.h>\n", 1)
    open(p, "w").write(s.replace(old, new))
    print("(144): ok")
