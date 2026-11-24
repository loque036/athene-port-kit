# local (91): LineageOS 23 build/make dropped the binary.mk hack that turned old-style
# $(TARGET_OUT_INTERMEDIATES)/KERNEL_OBJ/usr includes/deps into generated_kernel_headers.
# Moto sensor HALs still use KERNEL_OBJ/usr -> "missing and no known rule to make it". Restore it. Run from /src.
p = "build/make/core/binary.mk"
s = open(p).read()
K = "$(TARGET_OUT_INTERMEDIATES)/KERNEL_OBJ/usr"
block = """
# local (91): replace old-style kernel header includes with generated_kernel_headers
ifneq (,$(findstring %(K)s/include,$(LOCAL_C_INCLUDES)))
  LOCAL_C_INCLUDES := $(patsubst %(K)s/include,,$(LOCAL_C_INCLUDES))
  LOCAL_HEADER_LIBRARIES += generated_kernel_headers
endif
ifneq (,$(findstring %(K)s/include,$(LOCAL_CFLAGS)))
  LOCAL_CFLAGS := $(patsubst -isystem %(K)s/include,,$(LOCAL_CFLAGS))
  LOCAL_HEADER_LIBRARIES += generated_kernel_headers
endif
ifneq (,$(findstring %(K)s,$(LOCAL_ADDITIONAL_DEPENDENCIES)))
  LOCAL_ADDITIONAL_DEPENDENCIES := $(patsubst %(K)s,,$(LOCAL_ADDITIONAL_DEPENDENCIES))
endif
ifneq (,$(findstring device_kernel_headers,$(LOCAL_HEADER_LIBRARIES)))
  LOCAL_HEADER_LIBRARIES := $(patsubst device_kernel_headers,generated_kernel_headers,$(LOCAL_HEADER_LIBRARIES))
endif
""" % {"K": K}
anchor = "\nmy_soong_problems :=\n"
if "# local (91)" in s:
    print("kernel headers (91) binary.mk: already")
elif anchor in s:
    s = s.replace(anchor, anchor + block, 1)
    open(p, "w").write(s)
    print("kernel headers (91) binary.mk: ok")
else:
    print("!!! PATCH FAILED: (91) binary.mk anchor")
