# local (133): no GL driver preload in zygote.
# The 2016 Adreno blob (libGLESv2_adreno.so) is not built with -ffixed-x18 and uses x18 as a
# scratch register. Zygote preloads it on its main thread, so every forked app starts with x18
# pointing into Adreno code. Code built with shadow call stack (SCS) then faults on its first
# "str x30, [x18], #8": com.android.bluetooth died with SIGSEGV SEGV_ACCERR (write) in
# libbluetooth_jni.so __init_cpu_features -> __system_property_get while being dlopen'ed.
# With ro.zygote.disable_gl_preload=true each app loads the GL driver itself, on its own threads.
# Cost: slightly slower first frame of each app. Verified on device 2026-11-24 (BT turns on).
# Run from /src.
p = "device/motorola/athene/device.mk"
s = open(p).read()
add = ("\n# local (133): old Adreno blob clobbers x18 -> breaks SCS code in zygote children (BT)\n"
       "PRODUCT_SYSTEM_PROPERTIES += ro.zygote.disable_gl_preload=true\n")
if "local (133)" in s:
    print("(133): already")
else:
    open(p, "w").write(s + add)
    print("(133): ok")
