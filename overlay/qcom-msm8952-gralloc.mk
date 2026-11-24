# local: msm8952 HW_2D gralloc bit (as in 19.1)
ifeq ($(TARGET_BOARD_PLATFORM),msm8952)
    TARGET_ADDITIONAL_GRALLOC_10_USAGE_BITS += | (1 << 10)
endif
