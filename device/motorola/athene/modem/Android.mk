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

# Lets the radio service send messages to the modem
include $(CLEAR_VARS)
LOCAL_MODULE := modem_access
LOCAL_MODULE_TAGS := optional
LOCAL_SRC_FILES := modem_access.c
LOCAL_CFLAGS := -Wall -Wextra
LOCAL_C_INCLUDES := $(TARGET_OUT_INTERMEDIATES)/KERNEL_OBJ/usr/include
LOCAL_SHARED_LIBRARIES := liblog libcutils
include $(BUILD_EXECUTABLE)

# Tells the modem to use the SIM card
include $(CLEAR_VARS)
LOCAL_MODULE := sim_start
LOCAL_MODULE_TAGS := optional
LOCAL_SRC_FILES := sim_start.c
LOCAL_CFLAGS := -Wall -Wextra
LOCAL_C_INCLUDES := $(TARGET_OUT_INTERMEDIATES)/KERNEL_OBJ/usr/include
LOCAL_SHARED_LIBRARIES := liblog libcutils
include $(BUILD_EXECUTABLE)
