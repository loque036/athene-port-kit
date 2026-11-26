# local (157): SELinux step 1: give vendor services their own domain.
# Six services run in the init domain because their binaries are plain vendor_file (no
# file_contexts entry). SELinux is still permissive, but with enforcing init refuses to start a
# service that has no domain, so these would all be missing. Label the four that match an
# existing HAL domain (checked with ps -Z and ls -Z on run 18):
#   drm@1.2-service.widevine  (legacy qcom policy only labels @1.0) -> hal_drm_widevine
#   sensors@1.0-service_moto                                         -> hal_sensors_default
#   biometrics.fingerprint@2.1-service_32                            -> hal_fingerprint_default
#   motorola.hardware.power@1.0-service (Motorola power extension)   -> hal_power_default
# Still in init (need their own domains, next step): com.motorola.hardware.display.panel@1.0-service
# and /system/bin/perfservice. Denials from the new domains are collected on the next boot
# while permissive; only then is enforcing tried.
# Run from /src.
fc = "device/motorola/athene/sepolicy/legacy/file_contexts"
lines = [
    r"/(vendor|system/vendor)/bin/hw/android\.hardware\.drm@1\.2-service\.widevine    u:object_r:hal_drm_widevine_exec:s0",
    r"/(vendor|system/vendor)/bin/hw/android\.hardware\.sensors@1\.0-service_moto    u:object_r:hal_sensors_default_exec:s0",
    r"/(vendor|system/vendor)/bin/hw/android\.hardware\.biometrics\.fingerprint@2\.1-service_32    u:object_r:hal_fingerprint_default_exec:s0",
    r"/(vendor|system/vendor)/bin/hw/motorola\.hardware\.power@1\.0-service    u:object_r:hal_power_default_exec:s0",
]
s = open(fc).read()
if "# local (157)" in s:
    print("(157): already")
else:
    open(fc, "w").write(s + ("" if s.endswith("\n") else "\n") + "# local (157)\n" + "\n".join(lines) + "\n")
    print("(157): ok")
