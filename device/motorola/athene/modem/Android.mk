# Starts the modem (GPS runs inside it) and serves its settings and files
LOCAL_PATH := $(call my-dir)
include $(CLEAR_VARS)
LOCAL_MODULE := modem_start
LOCAL_MODULE_TAGS := optional
LOCAL_SRC_FILES := modem_start.c modem_files.c
LOCAL_CFLAGS := -Wall -Wextra
LOCAL_C_INCLUDES := $(TARGET_OUT_INTERMEDIATES)/KERNEL_OBJ/usr/include
LOCAL_SHARED_LIBRARIES := liblog libcutils
include $(BUILD_EXECUTABLE)

include $(CLEAR_VARS)
LOCAL_MODULE := qmi_list
LOCAL_MODULE_TAGS := optional
LOCAL_SRC_FILES := qmi_list.c
LOCAL_C_INCLUDES := $(TARGET_OUT_INTERMEDIATES)/KERNEL_OBJ/usr/include
include $(BUILD_EXECUTABLE)
