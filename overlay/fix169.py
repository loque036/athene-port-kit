# local (169): video playback. Every video stayed black at 0:00: the hardware decoder's output
# buffers could not be allocated ("ION_IOC_ALLOC failed ... No such device", heap 0x100000).
# The msm8952 gralloc maps usage bit 0x00400000 (GRALLOC_USAGE_PRIVATE_CAMERA_HEAP) to the ION
# camera heap (id 20). Since Android 8 that bit is BufferUsage::VIDEO_DECODER, which every
# decoder output buffer carries, and this kernel has no camera heap. The camera heap selection
# is dropped; these buffers come from the system heap (the default) like other buffers.
# Run from /src.
import sys
sys.path.insert(0, "/jobs/overlay")
from fixlib24 import edit

TAG = "169"
edit(TAG, "hardware/qcom-caf/msm8952/display/libgralloc/alloc_controller.cpp",
     "    if(usage & GRALLOC_USAGE_PRIVATE_CAMERA_HEAP)\n"
     "        ionHeapId |= ION_HEAP(ION_CAMERA_HEAP_ID);\n",
     "    // local (169): no ION camera heap on this kernel, and this bit is now\n"
     "    // BufferUsage::VIDEO_DECODER: leave such buffers on the default heap.\n")
