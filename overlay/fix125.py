# local (125): BPF ringbuf maps need kernel 5.8+; on 3.10 they are never created and the
# aborting BpfRingbuf constructor killed system_server. Skip the feature if the map is absent.
# Run from /src.
from fixlib24 import edit
d = "packages/modules/Connectivity/service/native/libs/libeventpolling/"
edit("125a", d + "LocalNetEventHandler.cpp",
     "        []() -> LocalNetEventRingbuf * {\n        auto rb",
     "        []() -> LocalNetEventRingbuf * {\n"
     "        if (access(LOCAL_NET_NOTE_OP_RINGBUF_PATH, F_OK) != 0) { // local (125)\n"
     "            ALOGW(\"no local net ringbuf (old kernel), feature disabled\");\n"
     "            return nullptr;\n"
     "        }\n"
     "        auto rb")
edit("125b", d + "LocalNetEventHandler.cpp",
     "    std::vector<uint32_t> uids_pids;\n    base::Result<int> ret =",
     "    std::vector<uint32_t> uids_pids;\n"
     "    if (!GetRingbuf()) return uids_pids; // local (125)\n"
     "    base::Result<int> ret =")
edit("125c", d + "LocalNetEventHandler.cpp",
     "#include <memory>\n",
     "#include <memory>\n#include <unistd.h> // local (125)\n")
edit("125d", d + "include/libeventpolling/LocalNetEventHandler.h",
     "        return GetRingbuf()->GetDuplicateFd();\n",
     "        auto *rb = GetRingbuf(); // local (125)\n"
     "        if (!rb) return android::base::unique_fd();\n"
     "        return rb->GetDuplicateFd();\n")
edit("125e", d + "LoopbackEventHandler.cpp",
     "        []() -> bpf::RingbufEventPoller<LoopbackAccessEvent> * {\n        auto rb",
     "        []() -> bpf::RingbufEventPoller<LoopbackAccessEvent> * {\n"
     "        if (access(LOOPBACK_ACCESS_RINGBUF_NETD_PATH, F_OK) != 0) { // local (125)\n"
     "            ALOGW(\"no loopback ringbuf (old kernel), feature disabled\");\n"
     "            return nullptr;\n"
     "        }\n"
     "        auto rb")
edit("125f", d + "LoopbackEventHandler.cpp",
     "#include <memory>\n",
     "#include <memory>\n#include <unistd.h> // local (125)\n")
