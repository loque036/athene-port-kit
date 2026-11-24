# local (131): legacy HIDL constructor maps.
# Old prebuilt interface libs (vendor.qti.hardware.alarm@1.0, *_vendor.so for motorola panel/power,
# qteeconnector) register their Bn/Bs constructors into the exported globals
# android::hardware::details::gBnConstructorMap / gBsConstructorMap (pre-R ABI). Current libhidlbase
# keeps private maps behind getBnConstructorMap()/getBsConstructorMap(); our shim (fix 71) supplied
# the globals as SEPARATE objects -> registerAsService: "getBnConstructorMap returned null" -> abort.
# Fix: libhidlbase places its maps exactly at the legacy symbol names (constructed first, priority
# 101), and the shim stops defining its own copies. DoNotDestruct<T> keeps T at offset 0, so the
# legacy object layout matches.
# Run from /src.
import sys; sys.path.insert(0, "/jobs/overlay")
from fixlib24 import edit

edit("131a", "system/libhidl/transport/Static.cpp",
     "BnConstructorMap& getBnConstructorMap() {\n"
     "    static BnConstructorMap& map = *new BnConstructorMap();\n"
     "    return map;\n"
     "}\n"
     "\n"
     "BsConstructorMap& getBsConstructorMap() {\n"
     "    static BsConstructorMap& map = *new BsConstructorMap();\n"
     "    return map;\n"
     "}\n",
     "// local (131): storage exported under the legacy (pre-R) symbol names, so prebuilt interface\n"
     "// libs that register into gBnConstructorMap/gBsConstructorMap share the maps used here.\n"
     "alignas(BnConstructorMap) char gLegacyBnConstructorMapStorage[sizeof(BnConstructorMap)]\n"
     "        __asm__(\"_ZN7android8hardware7details17gBnConstructorMapE\")\n"
     "        __attribute__((visibility(\"default\"), used));\n"
     "alignas(BsConstructorMap) char gLegacyBsConstructorMapStorage[sizeof(BsConstructorMap)]\n"
     "        __asm__(\"_ZN7android8hardware7details17gBsConstructorMapE\")\n"
     "        __attribute__((visibility(\"default\"), used));\n"
     "\n"
     "BnConstructorMap& getBnConstructorMap() {\n"
     "    static BnConstructorMap& map = *new (gLegacyBnConstructorMapStorage) BnConstructorMap();\n"
     "    return map;\n"
     "}\n"
     "\n"
     "BsConstructorMap& getBsConstructorMap() {\n"
     "    static BsConstructorMap& map = *new (gLegacyBsConstructorMapStorage) BsConstructorMap();\n"
     "    return map;\n"
     "}\n"
     "\n"
     "// local (131): construct both maps before any other initializer (ours or a dependent lib's)\n"
     "__attribute__((constructor(101))) static void initLegacyConstructorMaps() {\n"
     "    getBnConstructorMap();\n"
     "    getBsConstructorMap();\n"
     "}\n",
     mark="local (131)")

edit("131b", "system/libhidl/transport/Static.cpp",
     "#include <utils/Mutex.h>\n",
     "#include <utils/Mutex.h>\n#include <new>  // local (131b): placement new\n",
     mark="local (131b)")

edit("131c", "device/motorola/athene/shims/hidlbase/gBnsConstructorMap.cpp",
     "DoNotDestruct<BnConstructorMap> gBnConstructorMap{};\n"
     "DoNotDestruct<BsConstructorMap> gBsConstructorMap{};\n",
     "// local (131c): the legacy maps now live in libhidlbase itself (shared with getBnConstructorMap)\n",
     mark="local (131c)")
