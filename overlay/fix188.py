#!/usr/bin/env python3
# local (188): face detection never finds a face (camera apps get no face boxes).
#
# The camera advertises face detection, but Qualcomm's face module (libmmcamera2_imglib_modules.so)
# rejects every preview frame with "Can not process no memory". Two steps of the module disagree:
#  - module_faceproc_client_map_streams / config_streams pick a fixed stream layout that marks the
#    1920x1080 preview as "copy into internal buffers" (int_b 1);
#  - module_faceproc_client_map_buffers only allocates those buffers if scaling, stride or format
#    conversion is needed, or if the face engine answers "yes" to the internal-buffer query (0x208).
#    The software engine this phone uses (faceproc_comp in libmmcamera_imglib.so) does not know
#    that query and returns -4 ("rc -4", "No internal buffers required for fd-dsp"), so nothing
#    is allocated.
# handle_buf_divert then compares each frame (stride x scanlines) with the size of a buffer that
# was never allocated (0) and drops it: no frame is ever processed.
#
# Fix, in the query's error path of map_buffers (Ghidra addresses, image base 0x10000; file
# offset = address - 0x10000): set the "use internal buffers" flag (r5) to 1 instead of 0, and
# drop the debug-log-only branch that would clear it again. The buffers are then allocated with
# stride x scanlines, the size the frame check expects. r10 is still set as before (mov r10,r5
# runs before the patched bytes). Two instructions, same length. Idempotent.
import hashlib
import sys

TAG = "188"
PATH = "vendor/motorola/athene/proprietary/vendor/lib/libmmcamera2_imglib_modules.so"
OFF = 0x20670
OLD = bytes.fromhex(
    "0025"      # 30670 movs  r5, #0x0        use internal buffers = no
    "0d95"      # 30672 str   r5, [sp,#0x34]
    "7844"      # 30674 add   r0, pc
    "0068"      # 30676 ldr   r0, [r0]
    "0068"      # 30678 ldr   r0, [r0]        g_imgloglevel
    "00f00f00"  # 3067a and   r0, r0, #0xf
    "0228"      # 3067e cmp   r0, #0x2
    "22d8"      # 30680 bhi   0x306c8         debug log path, ends with movs r5,#0
    "2ae0"      # 30682 b     0x306da
)
NEW = bytes.fromhex(
    "0125"      # 30670 movs  r5, #0x1        use internal buffers = yes (allocate them)
    "0d95"      # 30672 str   r5, [sp,#0x34]  (overwritten by the buffer-type query later)
    "7844"
    "0068"
    "0068"
    "00f00f00"
    "0228"
    "00bf"      # 30680 nop                   keep r5 = 1 when debug logging is on
    "2ae0"      # 30682 b     0x306da
)
assert len(OLD) == len(NEW) == 20

with open(PATH, "rb") as f:
    b = bytearray(f.read())
cur = bytes(b[OFF:OFF + len(OLD)])
if cur == NEW:
    print("fix188: already applied")
    sys.exit(0)
if cur != OLD:
    print("!!! PATCH FAILED: (%s) unexpected bytes at 0x%x: %s" % (TAG, OFF, cur.hex()))
    sys.exit(1)
b[OFF:OFF + len(OLD)] = NEW
with open(PATH, "wb") as f:
    f.write(b)
print("fix188: patched module_faceproc_client_map_buffers, sha256 %s" % hashlib.sha256(b).hexdigest())
