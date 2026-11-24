# local (127): display props. Run from /src.
#  - 3 framebuffer slots: with 2, SurfaceFlinger's client target was reused one frame early on the
#    command-mode panel path (HWC1 via adapter) -> stepped tearing in gesture animations (recents/back).
#    Verified on device 2026-11-24: tearing gone with 3.
#  - background blur (Adreno 405 handles it; user confirmed it works).
import sys; sys.path.insert(0, "/jobs/overlay")
from fixlib24 import edit
BS = chr(92)  # backslash, spelled out to survive shell quoting
edit("127", "device/motorola/athene/vendor_prop.mk",
     "PRODUCT_PROPERTY_OVERRIDES += " + BS + "\n\tdebug.sf.hw=1 " + BS + "\n",
     "PRODUCT_PROPERTY_OVERRIDES += " + BS + "\n"
     "\tro.surface_flinger.max_frame_buffer_acquired_buffers=3 " + BS + "\n"
     "\tro.surface_flinger.supports_background_blur=1 " + BS + "\n"
     "\tdebug.sf.hw=1 " + BS + "\n",
     mark="max_frame_buffer_acquired_buffers=3")
