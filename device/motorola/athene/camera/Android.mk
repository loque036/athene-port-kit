LOCAL_PATH := $(call my-dir)
CAMERA81 := $(TARGET_OUT)/camera81

# The camera HAL of Android 4.4: passes every call to camera_server
include $(CLEAR_VARS)
LOCAL_MODULE := camera.msm8916
LOCAL_MODULE_TAGS := optional
LOCAL_MODULE_PATH := $(TARGET_OUT_SHARED_LIBRARIES)/hw
LOCAL_SRC_FILES := camera_hal.c
LOCAL_C_INCLUDES := hardware/qcom/display-caf-new/libgralloc
LOCAL_SHARED_LIBRARIES := libcutils liblog
include $(BUILD_SHARED_LIBRARY)

# Starts the programs below in the Android 8.1 tree
include $(CLEAR_VARS)
LOCAL_MODULE := camera_start
LOCAL_MODULE_TAGS := optional
LOCAL_SRC_FILES := camera_start.c
LOCAL_SHARED_LIBRARIES := liblog
LOCAL_POST_INSTALL_CMD := mkdir -p $(addprefix $(CAMERA81)/,dev proc sys data system/bin) && \
    ln -sfn system/vendor $(CAMERA81)/vendor
include $(BUILD_EXECUTABLE)

include $(CLEAR_VARS)
LOCAL_MODULE := log_bridge
LOCAL_MODULE_TAGS := optional
LOCAL_SRC_FILES := log_bridge.c
LOCAL_SHARED_LIBRARIES := libcutils
include $(BUILD_EXECUTABLE)

# These two run in the Android 8.1 tree, with its libraries
include $(CLEAR_VARS)
LOCAL_MODULE := camera_server
LOCAL_MODULE_TAGS := optional
LOCAL_MODULE_PATH := $(TARGET_OUT)/vendor/bin/camera81
LOCAL_SRC_FILES := camera_server.c
LOCAL_CFLAGS := -Wno-multichar
LOCAL_SYSTEM_SHARED_LIBRARIES := libc
LOCAL_SHARED_LIBRARIES := liblog libdl
include $(BUILD_EXECUTABLE)

include $(CLEAR_VARS)
LOCAL_MODULE := libnohidl
LOCAL_MODULE_TAGS := optional
LOCAL_MODULE_PATH := $(CAMERA81)/system/lib
LOCAL_SRC_FILES := nohidl.c
LOCAL_SYSTEM_SHARED_LIBRARIES := libc
LOCAL_ALLOW_UNDEFINED_SYMBOLS := true
include $(BUILD_SHARED_LIBRARY)
