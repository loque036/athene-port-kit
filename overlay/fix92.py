# local (92): Lineage 23 generated_kernel_includes cmd dropped "mkdir -p $(genDir)"; the 3.10 kernel
# Makefile refuses O= dirs that don't exist ("output directory ... does not exist"). Put it back. Run from /src.
p = "vendor/lineage/build/soong/Android.bp"
s = open(p).read()
old = '"    $(PATH_OVERRIDE_SOONG) $(KERNEL_MAKE_CMD) $(KERNEL_MAKE_FLAGS) -C $(TARGET_KERNEL_SOURCE) O=$(KERNEL_BUILD_OUT_PREFIX)$(genDir) ARCH=$(KERNEL_ARCH) $(KERNEL_CROSS_COMPILE) headers_install; " +'
new = '"    mkdir -p $(KERNEL_BUILD_OUT_PREFIX)$(genDir); " + // local (92)\n         ' + old
if "// local (92)" in s:
    print("kernel headers mkdir (92): already")
elif s.count(old) == 1:
    open(p, "w").write(s.replace(old, new))
    print("kernel headers mkdir (92): ok")
else:
    print("!!! PATCH FAILED: (92) Android.bp, matches=%d" % s.count(old))
