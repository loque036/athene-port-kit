ifeq ($(TARGET_DEVICE),athene)
include $(call all-makefiles-under,$(call my-dir))

# Android 4.4 skips a driver named libGLES_android.so outside the emulator, but it opens
# libGLES.so first: point that name at the software renderer. Goes away with the GPU driver.
ATHENE_SOFT_GLES := $(TARGET_OUT_SHARED_LIBRARIES)/egl/libGLES.so
$(ATHENE_SOFT_GLES): $(TARGET_OUT_SHARED_LIBRARIES)/egl/libGLES_android.so
	$(hide) mkdir -p $(dir $@)
	$(hide) ln -sf libGLES_android.so $@

ALL_DEFAULT_INSTALLED_MODULES += $(ATHENE_SOFT_GLES)
endif
