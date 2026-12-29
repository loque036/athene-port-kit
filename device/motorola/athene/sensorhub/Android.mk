LOCAL_PATH := $(call my-dir)
include $(CLEAR_VARS)
LOCAL_MODULE := sensorhub_start
LOCAL_MODULE_TAGS := optional
LOCAL_SRC_FILES := sensorhub_start.c
LOCAL_SHARED_LIBRARIES := liblog
LOCAL_CFLAGS := -Wall -Werror
include $(BUILD_EXECUTABLE)
