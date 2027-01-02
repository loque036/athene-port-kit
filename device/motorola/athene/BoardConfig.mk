LOCAL_PATH := device/motorola/athene

# Platform: MSM8952 (Snapdragon 617), run as 32-bit. Android 4.4 does not know it; msm8916 is
# the platform name CM 11 uses for the MSM8939, which has the same GPU and display pipes
TARGET_BOARD_PLATFORM := msm8916
TARGET_BOARD_PLATFORM_GPU := qcom-adreno405
TARGET_BOOTLOADER_BOARD_NAME := MSM8952
TARGET_NO_BOOTLOADER := true
TARGET_NO_RADIOIMAGE := true

TARGET_ARCH := arm
TARGET_ARCH_VARIANT := armv7-a-neon
TARGET_CPU_ABI := armeabi-v7a
TARGET_CPU_ABI2 := armeabi
TARGET_CPU_SMP := true
TARGET_CPU_VARIANT := cortex-a7

# Kernel: built apart (athene-cm11-kernel.sh). Same layout as Motorola's own
# 32-bit boot image (Android 6.0.1).
TARGET_PREBUILT_KERNEL := $(LOCAL_PATH)/prebuilt/zImage
BOARD_KERNEL_CMDLINE := console=ttyHSL0,115200,n8 androidboot.console=ttyHSL0 androidboot.hardware=qcom msm_rtb.filter=0x237 ehci-hcd.park=3 androidboot.bootdevice=7824900.sdhci lpm_levels.sleep_disabled=1 vmalloc=300M
BOARD_KERNEL_BASE := 0x80000000
BOARD_KERNEL_PAGESIZE := 2048
BOARD_MKBOOTIMG_ARGS := --ramdisk_offset 0x01000000 --tags_offset 0x00000100 --dt $(LOCAL_PATH)/prebuilt/dt.img

# Partitions
TARGET_USERIMAGES_USE_EXT4 := true
BOARD_FLASH_BLOCK_SIZE := 131072
BOARD_BOOTIMAGE_PARTITION_SIZE := 16777216
BOARD_RECOVERYIMAGE_PARTITION_SIZE := 16879616
BOARD_SYSTEMIMAGE_PARTITION_SIZE := 2684354560
BOARD_USERDATAIMAGE_PARTITION_SIZE := 27258650624
BOARD_CACHEIMAGE_PARTITION_SIZE := 260014080
BOARD_CACHEIMAGE_FILE_SYSTEM_TYPE := ext4

# Graphics: Adreno 405, set up as on the YU Yureka (CM 11). The kernel headers for the display
# HAL come from our kernel (athene-cm11-build.sh)
BOARD_USES_QCOM_HARDWARE := true
TARGET_USES_QCOM_BSP := true
TARGET_QCOM_DISPLAY_VARIANT := caf-new
TARGET_HAVE_NEW_GRALLOC := true
TARGET_USES_C2D_COMPOSITION := true
TARGET_USES_ION := true
USE_OPENGL_RENDERER := true
NUM_FRAMEBUFFER_SURFACE_BUFFERS := 3
BOARD_EGL_CFG := $(LOCAL_PATH)/configs/egl.cfg

# Sound: the CAF driver, the only one in CM 11 that knows the msm8916 platform
BOARD_USES_ALSA_AUDIO := true
TARGET_QCOM_AUDIO_VARIANT := caf
# the modem carries calls in the "VoiceMMode1" session
AUDIO_FEATURE_VOICEMMODE1 := true
# the phone app of CM 11 does not tell the driver which session a call uses, so the
# driver has to start the call itself
AUDIO_FEATURE_DISABLED_MULTI_VOICE_SESSIONS := true

# Bluetooth: WCN36xx over shared memory; BOARD_BLUETOOTH_QCOM_PRONTO_INIT is ours (patches/hardware_qcom_bt)
BOARD_HAVE_BLUETOOTH := true
BOARD_HAVE_BLUETOOTH_QCOM := true
QCOM_BT_USE_SMD_TTY := true
BOARD_BLUETOOTH_QCOM_PRONTO_INIT := true

# FM radio
TARGET_QCOM_NO_FM_FIRMWARE := true
USE_CAMERA_STUB := true

TARGET_RECOVERY_FSTAB := $(LOCAL_PATH)/rootdir/fstab.qcom

# Wi-Fi: WCN36xx "prima" driver, built into the kernel. Writing "sta" or "ap" to its fwpath
# parameter starts it
BOARD_HAS_QCOM_WLAN := true
BOARD_HAS_QCOM_WLAN_SDK := true
BOARD_WLAN_DEVICE := qcwcn
WPA_SUPPLICANT_VERSION := VER_0_8_X
BOARD_WPA_SUPPLICANT_DRIVER := NL80211
BOARD_WPA_SUPPLICANT_PRIVATE_LIB := lib_driver_cmd_qcwcn
BOARD_HOSTAPD_DRIVER := NL80211
BOARD_HOSTAPD_PRIVATE_LIB := lib_driver_cmd_qcwcn
TARGET_USES_WCNSS_CTRL := true
WIFI_DRIVER_FW_PATH_STA := "sta"
WIFI_DRIVER_FW_PATH_AP := "ap"

# The original CyanogenMod 11 boot animation (Cid) instead of the LineageOS one
TARGET_BOOTANIMATION := device/motorola/athene/bootanimation/bootanimation.zip

# SELinux: the rules of Android 4.4, with the names of the devices of this phone
# The modem offers its services on the message router only
BOARD_RIL_QMI_ROUTER := true
# The radio library expects the long form of the requests for SIM files
COMMON_GLOBAL_CFLAGS += -DRIL_SUPPORTS_SEEK

BOARD_SEPOLICY_DIRS += device/motorola/athene/sepolicy
BOARD_SEPOLICY_UNION += file_contexts gpu.te vold.te
