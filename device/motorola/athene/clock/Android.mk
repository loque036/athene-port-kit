LOCAL_PATH := $(call my-dir)
include $(CLEAR_VARS)
LOCAL_MODULE := clock_keeper
LOCAL_MODULE_TAGS := optional
LOCAL_SRC_FILES := clock_keeper.c
LOCAL_SHARED_LIBRARIES := liblog libcutils
include $(BUILD_EXECUTABLE)
