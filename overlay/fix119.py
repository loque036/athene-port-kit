# local (119): Android 17 BPF on 3.10 (run 8 first boot hung in wait_for_prop bpf.progs_loaded). Run from /src.
from fixlib24 import edit
C = "packages/modules/Connectivity/"
N = C + "bpf/loader/NetBpfLoad.cpp"
for need, sdk in (("5.10", "25Q4"), ("5.15", "26Q4")):
    msg = '"Android %s requires kernel %s.");' % (sdk, need)
    edit("119a " + sdk, N, "        ALOGE(" + msg + "\n        return 7;\n",
         "        ALOGW(" + msg + "  // local (119a): not fatal\n")
edit("119b", N, "static bool loadObject(const char* const progPath, const bool useLibbpf = true) {",
     "static bool loadObject(const char* const progPath, const bool useLibbpf = false) {  // local (119b): fix 103 lives in the non-libbpf path")
edit("119c", N, "                  errno, strerror(errno));\n            return 39;\n",
     "                  errno, strerror(errno));  // local (119c): statistics only, not fatal\n")
edit("119d", C + "bpf/loader/netbpfload.rc", "    wait_for_prop bpf.progs_loaded 1\n",
     "    # local (119d): a loader failure must not hang boot\n    setprop bpf.progs_loaded 1\n")
edit("119e", "system/bpf/loader/bpfloader.rs", "        critical: true,\n",
     "        critical: false, // local (119e): no ringbuf on 3.10\n")
edit("119f", C + "service/src/com/android/server/connectivity/LocalNetEventListener.java",
     "        if (mMetricsEnabled || mNoteOpsEnabled) {\n            mLooper.getQueue()",
     "        if (mRingbufFd != null && (mMetricsEnabled || mNoteOpsEnabled)) { // local (119f)\n            mLooper.getQueue()")
