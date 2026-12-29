# The sensors of the Moto G4 behind its STML0 hub: accelerometer, gyroscope, light, proximity, steps
# and gestures. Motorola's HAL (Apache 2.0) from the LineageOS tree, changed for Android 4.4
LOCAL_PATH := $(call my-dir)
include $(CLEAR_VARS)
LOCAL_MODULE := sensors.$(TARGET_BOARD_PLATFORM)
LOCAL_MODULE_TAGS := optional
LOCAL_MODULE_PATH := $(TARGET_OUT_SHARED_LIBRARIES)/hw
# SensorsPollContext.cpp must stay last: its static object uses the one in HubSensors.cpp
LOCAL_SRC_FILES := \
    SensorBase.cpp \
    SensorHal.cpp \
    SensorList.cpp \
    Quaternion.cpp \
    GyroIntegration.cpp \
    GameRotationVector.cpp \
    LinearAccelGravity.cpp \
    HubSensors.cpp \
    SensorsPollContext.cpp
LOCAL_CFLAGS := -DLOG_TAG=\"MotoSensors\" -D__STDC_LIMIT_MACROS -D__STDC_FORMAT_MACROS \
    -D_ENABLE_BMI160 -D_ENABLE_GYROSCOPE -D_ENABLE_CHOPCHOP -D_ENABLE_LIFT -D_ENABLE_PEDO
LOCAL_CPPFLAGS := -std=gnu++11
LOCAL_C_INCLUDES := $(TARGET_OUT_INTERMEDIATES)/KERNEL_OBJ/usr/include
LOCAL_ADDITIONAL_DEPENDENCIES := $(TARGET_OUT_INTERMEDIATES)/KERNEL_OBJ/usr
LOCAL_SHARED_LIBRARIES := liblog libcutils libutils
LOCAL_PRELINK_MODULE := false
include $(BUILD_SHARED_LIBRARY)
