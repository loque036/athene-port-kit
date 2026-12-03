#!/usr/bin/env python3
# local (178): camera daemon crash in autofocus when a camera opens (use after free).
#
# af_port_handle_set_parm_event (libmmcamera2_stats_modules.so) allocates an 8.9 KB AF thread
# message, queues it with q3a_af_thread_en_q_msg and only THEN reads msg->type (offset 4) to
# decide whether it must free the message itself (synchronous messages, type 1). An async
# message is freed by the AF thread, which can happen before that read. On Android 7 the freed
# block stayed mapped, so the stale read was harmless; Android 17's allocator unmaps a freed
# block of this size, and the read faults at <page>+4 (SIGSEGV, CAM_MctServ, seen on 12-02 and
# 12-03 when an app opened the back camera right after another session).
#
# Fix: read msg->type into r5 (callee-saved, dead after this point: the function only pops it)
# BEFORE queueing, and compare r5 afterwards. Same 22 bytes, reordered; the bl is re-encoded
# for its new address (+2). Nothing branches into the patched range. Idempotent.
import hashlib
import sys

TAG = "178"
PATH = "vendor/motorola/athene/proprietary/vendor/lib/libmmcamera2_stats_modules.so"
OFF = 0x3999A
OLD = bytes.fromhex(
    "47f27870"  # 3999a movw   r0, #0x7778
    "2146"      # 3999e mov    r1, r4
    "c0f20100"  # 399a0 movt   r0, #0x1
    "59f80000"  # 399a4 ldr.w  r0, [r9, r0]
    "10f0d2fa"  # 399a8 bl     q3a_af_thread_en_q_msg (veneer 0x49f50)
    "6068"      # 399ac ldr    r0, [r4, #0x4]      <- msg may already be freed
    "0128"      # 399ae cmp    r0, #0x1
)
NEW = bytes.fromhex(
    "6568"      # 3999a ldr    r5, [r4, #0x4]      msg->type, before queueing
    "47f27870"  # 3999c movw   r0, #0x7778
    "c0f20100"  # 399a0 movt   r0, #0x1
    "2146"      # 399a4 mov    r1, r4
    "59f80000"  # 399a6 ldr.w  r0, [r9, r0]
    "10f0d1fa"  # 399aa bl     q3a_af_thread_en_q_msg (veneer 0x49f50)
    "012d"      # 399ae cmp    r5, #0x1
)
assert len(OLD) == len(NEW) == 22

with open(PATH, "rb") as f:
    b = bytearray(f.read())
cur = bytes(b[OFF:OFF + len(OLD)])
if cur == NEW:
    print("fix178: already applied")
    sys.exit(0)
if cur != OLD:
    print("!!! PATCH FAILED: (%s) unexpected bytes at 0x%x: %s" % (TAG, OFF, cur.hex()))
    sys.exit(1)
b[OFF:OFF + len(OLD)] = NEW
with open(PATH, "wb") as f:
    f.write(b)
print("fix178: patched af_port_handle_set_parm_event, sha256 %s" % hashlib.sha256(b).hexdigest())
