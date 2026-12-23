#!/bin/bash
PV=19.1; [[ -f .repo/.is-20.0 ]] && PV=20.0; [[ -f .repo/.is-21.0 ]] && PV=21.0; [[ -f .repo/.is-22.2 ]] && PV=22.2 ; [[ -f .repo/.is-23.2 ]] && PV=23.2 ; [[ -f .repo/.is-24.0 ]] && PV=24.0
# Local fixes on top of Moto-G4-Plus-CAF lineage-18.1/19.1 (idempotent). Run from /src.
set -e
# recovery.img was 17410048 > 17408000: 18.1+ ignores LZMA_RAMDISK_TARGETS, ramdisk was gzip.
# -> XZ-compress ramdisks, and enable XZ initramfs support in the kernel.
B=device/motorola/athene/BoardConfig.mk
grep -q "^# local: xz ramdisk" $B || cat >> $B <<'M'

# local: xz ramdisk (recovery.img size limit), see /build/jobs/athene-local.sh
BOARD_RAMDISK_USE_XZ := true
TARGET_KERNEL_ADDITIONAL_CONFIG := athene_local.config
M
KC=kernel/motorola/athene/arch/arm64/configs
{ printf 'CONFIG_RD_XZ=y\nCONFIG_XZ_DEC=y\n'; cat /jobs/overlay/athene_bpf.config; [[ -f /jobs/overlay/athene_debug.config ]] && cat /jobs/overlay/athene_debug.config; true; } > $KC/athene_local.config
# 20.0 (29): LineageOS 20 kernel.mk dropped TARGET_KERNEL_ADDITIONAL_CONFIG and the 3.10 kernel has no
# "make foo.config" fragment target -> append the fragment to athene_defconfig itself (later lines win)
if [[ $PV != 19.1 ]]; then
  sed -i '/^# local: athene_local.config/,$d' $KC/athene_defconfig
  { echo "# local: athene_local.config"; cat $KC/athene_local.config; } >> $KC/athene_defconfig
fi

# 19.1+: guard file for the msm8952 HALs (18.1 manifest had it as a linkfile of hardware/qcom-caf/common)
if [[ -d hardware/qcom-caf/msm8952 ]]; then ln -sfn ../common/os_pickup.mk hardware/qcom-caf/msm8952/Android.mk; fi

# 19.1+: libbfqio (needed by msm8952 hwcomposer) was removed from vendor/lineage; copy of the 18.1 one
mkdir -p vendor/athene-local && cp -a /jobs/overlay/vendor/athene-local/. vendor/athene-local/

# 19.1+: 18.1 legacy sepolicy uses types removed in Android 12 (see system/sepolicy compat 30.0)
SL=device/qcom/sepolicy-legacy
if [[ -d $SL ]]; then
  sed -i 's/\bsystem_radio_prop\b/usb_control_prop/g' $SL/common/init_shell.te
  sed -i 's/\bffs_prop\b/ffs_control_prop/g' $SL/common/recovery.te
fi

if [[ -d $SL ]]; then
  # A12 removed sysfs_disk_stat -> plain sysfs
  sed -i 's/u:object_r:sysfs_disk_stat:s0/u:object_r:sysfs:s0/' $SL/legacy-common/file_contexts
  # A12: types used in seapp_contexts type= need app_data_file_type
  sed -i -E '/app_data_file_type/! s/^(type [a-z0-9_]+_app_data_file, file_type, data_file_type);/\1, app_data_file_type;/' $SL/common/file.te
fi

if [[ -d $SL ]]; then
  # A12 platform labels /data/misc/radio itself (radio_core_data_file) -> drop the legacy duplicate
  sed -i '\#^/data/misc/radio(/\.\*)?[[:space:]]#d' $SL/common/file_contexts
fi

# 19.1+: kernel.mk defaults to clang; the 3.10 kernel only builds with GCC 4.9 (as in 18.1)
B=device/motorola/athene/BoardConfig.mk
grep -q "^TARGET_KERNEL_CLANG_COMPILE := false" $B || printf '\n# local: 3.10 kernel needs GCC\nTARGET_KERNEL_CLANG_COMPILE := false\n' >> $B

# 19.1+: generated_kernel_includes runs `make O=<genDir> headers_install`; the 3.10 kernel Makefile
# refuses a non-existent O= dir (newer kernels mkdir it) -> create it first
LB=vendor/lineage/build/soong/Android.bp
grep -q 'mkdir -p $(KERNEL_BUILD_OUT_PREFIX)$(genDir) &&' $LB || \
  sed -i 's#cmd: "$(PATH_OVERRIDE_SOONG) $(KERNEL_MAKE_CMD) $(KERNEL_MAKE_FLAGS) -C $(TARGET_KERNEL_SOURCE) O=$(KERNEL_BUILD_OUT_PREFIX)$(genDir)#cmd: "mkdir -p $(KERNEL_BUILD_OUT_PREFIX)$(genDir) \&\& $(PATH_OVERRIDE_SOONG) $(KERNEL_MAKE_CMD) $(KERNEL_MAKE_FLAGS) -C $(TARGET_KERNEL_SOURCE) O=$(KERNEL_BUILD_OUT_PREFIX)$(genDir)#' $LB

# 19.1+: moto sensors HAL includes <android-base/macros.h> without depending on libbase headers
SM=device/motorola/athene/hardware-moto-sensors/Android.mk
grep -q "libbase_headers" $SM || sed -i 's/^\(\s*\)LOCAL_SHARED_LIBRARIES += liblog libcutils libz libdl libutils$/&\n\1LOCAL_HEADER_LIBRARIES += libbase_headers/' $SM
# 19.1 (8): prebuilt vendor apks/jars fail manifest_check uses-library verification -> relax it
D=device/motorola/athene/device.mk
grep -q "^PRODUCT_BROKEN_VERIFY_USES_LIBRARIES" $D || printf '\n# local: prebuilt blobs lack uses-library info\nPRODUCT_BROKEN_VERIFY_USES_LIBRARIES := true\n' >> $D
# 19.1 (9): duplicate sysprops (ro.secure, ro.adb.secure, persist.radio.videopause.mode) -> legacy behaviour
B=device/motorola/athene/BoardConfig.mk
grep -q "^BUILD_BROKEN_DUP_SYSPROP" $B || printf '\n# local: dup sysprops in tree\nBUILD_BROKEN_DUP_SYSPROP := true\n' >> $B
# 19.1 (10): Doze uses R.string.switch_bar_on/off, removed from SettingsLib in 12 -> define locally
DZ=device/motorola/athene/doze/res/values/strings_local.xml
[ -f $DZ ] || printf '<?xml version="1.0" encoding="utf-8"?>\n<resources>\n    <string name="switch_bar_on">On</string>\n    <string name="switch_bar_off">Off</string>\n</resources>\n' > $DZ
# 19.1 (11): libhdmi includes binder -> needs android-base headers
HM=hardware/qcom-caf/msm8952/display/libhdmi/Android.mk
if [[ -f $HM ]]; then grep -q "libbase_headers" $HM || sed -i 's/^\(LOCAL_HEADER_LIBRARIES *:= display_headers generated_kernel_headers\)$/\1 libbase_headers/' $HM; fi
# 19.1 (12): prebuilt framework jars have no manifest; manifest_check feeds the .jar to aapt -> "not well-formed" -> skip check for jar prebuilts
VM=vendor/motorola/athene/Android.mk
grep -q "LOCAL_ENFORCE_USES_LIBRARIES := false" $VM || sed -i 's/^LOCAL_MODULE_CLASS := JAVA_LIBRARIES$/&\nLOCAL_ENFORCE_USES_LIBRARIES := false/' $VM
# 19.1 (14): 3.10 kernel has no bpf() syscall -> bpfloader fails -> init reboots "bpfloader-failed".
# bpfloader skips on ENOSYS; netd continues without eBPF traffic control (framework uses xt_qtaguid).
for pr in system/bpf:system_bpf-nobpf system/netd:system_netd-nobpf packages/modules/Connectivity:packages_modules_Connectivity-nobpf; do
  R=${pr%%:*}; F=/jobs/patches/$PV/${pr##*:}.patch
  if [[ -f $F ]] && ! git -C $R apply --check -R $F 2>/dev/null; then git -C $R apply $F || echo "!!! PATCH FAILED: $F"; fi
done
# 19.1 (15): A12 audio.service only tries audio HAL 4.0-7.0; tree ships 2.0 -> "Could not register Audio Core API",
# audioserver/AudioService hang -> system_server watchdog loop. Move audio + effect HAL to 6.0.
H=device/motorola/athene/hidl.mk
sed -i -e 's/android.hardware.audio@2.0-impl/android.hardware.audio@6.0-impl/' \
       -e 's/android.hardware.audio@2.0-service/android.hardware.audio.service/' \
       -e 's/android.hardware.audio.effect@2.0-impl/android.hardware.audio.effect@6.0-impl/' \
       -e '/android.hardware.audio.effect@2.0-service/d' $H
MF=device/motorola/athene/configs/hidl/manifest.xml
sed -i -e '/<name>android.hardware.audio<\/name>/,/<\/hal>/ s#<version>2.0</version>#<version>6.0</version>#' \
       -e '/<name>android.hardware.audio.effect<\/name>/,/<\/hal>/ s#<version>2.0</version>#<version>6.0</version>#' $MF
# 19.1 (16): SurfaceFlinger SkiaGL RenderEngine aborts on old Adreno 405 blobs ("Unable to generate SkImage") -> GLES
D=device/motorola/athene/device.mk
grep -q "debug.renderengine.backend" $D || printf '\n# local: A12 skiagl RenderEngine broken on legacy Adreno blobs\nPRODUCT_SYSTEM_PROPERTIES += debug.renderengine.backend=threaded\n' >> $D
# 19.1 (17): debug boot logger (logcat -> /data/bootlog.txt), userdebug only; off by default since 180 (persist.athene.bootlog=1)
grep -q "athene_bootlog" $D || printf '\n# local: debug boot logger\nPRODUCT_PACKAGES_DEBUG += athene_bootlog\n' >> $D
# 19.1 (18): bake the PC adb public key in (debuggable builds only) so adb works while the ROM boot-loops
grep -q "^PRODUCT_ADB_KEYS" device/motorola/athene/device.mk || printf "\n# local: PC adb key (debug)\nPRODUCT_ADB_KEYS := vendor/athene-local/bootlog/pc_adbkey.pub\n" >> device/motorola/athene/device.mk
# 19.1 (19): adbd "offline" forever on 3.10: A12 adbd uses non-blocking FunctionFS I/O -> force legacy blocking mode
grep -q "nonblocking_ffs" device/motorola/athene/device.mk || printf "\n# local: legacy kernel ffs\nPRODUCT_SYSTEM_PROPERTIES += persist.adb.nonblocking_ffs=0 ro.adb.nonblocking_ffs=0\n" >> device/motorola/athene/device.mk
# 19.1 (20)+(22) / 20.0 (23): kernel = athene main + acroreiser backports (f_fs AIO, binder secctx + deps,
# and the whole 2023-08 eBPF/cgroup2/kernfs/cpuset/memcg series), built in /build/kwork branch bpf-port and
# shipped as a git bundle. Older per-series patch dirs kernel-ffs-aio/ and kernel-binder/ are contained in it.
K=kernel/motorola/athene
KB=/jobs/patches/kernel-bpf.bundle
KT=$(git -C $K bundle list-heads $KB | awk '/bpf-port/{print $1}')
if [[ $(git -C $K rev-parse HEAD) != "$KT" ]]; then
  git -C $K fetch -q $KB bpf-port && git -C $K checkout -q --detach "$KT"
fi
# 19.1 (21): 3.10 has no cgroup2 -> per-app process groups (/sys/fs/cgroup/uid_X/pid_Y) fail, init hangs killing services on reboot.
# Fallback: mount cgroup v1 cpuacct at the cgroup2 path.
for pr in system/core:system_core-cgroupv1; do
  R=${pr%%:*}; F=/jobs/patches/$PV/${pr##*:}.patch
  if [[ -f $F ]] && ! git -C $R apply --check -R $F 2>/dev/null; then git -C $R apply $F || echo "!!! PATCH FAILED: $F"; fi
done
# 20.0 (24): BOARD_PLAT_{PUBLIC,PRIVATE}_SEPOLICY_DIR are obsolete in 13 -> SYSTEM_EXT_*_SEPOLICY_DIRS
sed -i -e "s/^BOARD_PLAT_PUBLIC_SEPOLICY_DIR +=/SYSTEM_EXT_PUBLIC_SEPOLICY_DIRS +=/" -e "s/^BOARD_PLAT_PRIVATE_SEPOLICY_DIR +=/SYSTEM_EXT_PRIVATE_SEPOLICY_DIRS +=/" device/qcom/sepolicy-legacy/sepolicy.mk
# 20.0 (25): hardware/lineage/compat now ships android.hidl.base@1.0 / manager@1.0 stubs -> drop the device copies
[[ $PV != 19.1 ]] && rm -f device/motorola/athene/libhidl/Android.mk
# 20.0 (26): LineageOS 20 dropped msm8952 from QCOM_BOARD_PLATFORMS -> the msm8952 media/audio/display HALs
# (OMX, stagefrighthw, ...) silently build nothing and lineage enforce-packages-exist fails. Restore 19.1 behaviour.
QB=vendor/lineage/build/core/vendor/qcom_boards.mk
# 21.0: board lists moved to hardware/qcom-caf/common
[[ -f $QB ]] || QB=hardware/qcom-caf/common/qcom_boards.mk
grep -q "QCOM_BOARD_PLATFORMS += msm8952" $QB || echo "QCOM_BOARD_PLATFORMS += msm8952" >> $QB
QC=vendor/lineage/config/BoardConfigQcom.mk
[[ -f $QC ]] || QC=hardware/qcom-caf/common/BoardConfigQcom.mk
grep -q "^TARGET_ADDITIONAL_GRALLOC_10_USAGE_BITS ?= 0$" $QC || echo "!!! PATCH FAILED: gralloc marker in $QC"
grep -q "local: msm8952 HW_2D" $QC || sed -i "/^TARGET_ADDITIONAL_GRALLOC_10_USAGE_BITS ?= 0$/r /jobs/overlay/qcom-msm8952-gralloc.mk" $QC
# 20.0 (27): LineageOS 20 enforces that every PRODUCT_PACKAGES entry exists. 35 entries in the 2016-era trees
# never existed (blobs copied via PRODUCT_COPY_FILES, dead QC packages, GNSS service disabled by design...)
# -> drop those names from the device/vendor makefile package lists (list: /jobs/overlay/missing-20.txt)
if [[ $PV != 19.1 ]]; then
  python3 /jobs/overlay/drop-packages.py /jobs/overlay/missing-20.txt device/motorola/athene/*.mk vendor/motorola/athene/athene-vendor.mk
fi
# 20.0 (28): device/lineage/sepolicy/qcom renames hal_perf_default etc. to vendor_* unless the platform is in its legacy
# list; msm8952 legacy sepolicy uses the old names -> add msm8952 to that list
LQ=device/lineage/sepolicy/qcom/sepolicy.mk
grep -q "filter msm8952 msm8937" $LQ || sed -i "s/filter msm8937 msm8953 msm8996/filter msm8952 msm8937 msm8953 msm8996/" $LQ
# 20.0 (30): clang-r450784d -Wenum-enum-conversion is an error in the 2016 msm8952 copybit HAL -> silence it
CB=hardware/qcom-caf/msm8952/display/libcopybit/Android.mk
grep -q "Wno-enum-enum-conversion" $CB || sed -i 's/^\(LOCAL_CFLAGS *:= $(common_flags) -DLOG_TAG=\\"qdcopybit\\"\)$/\1 -Wno-enum-enum-conversion/' $CB
grep -q "Wno-enum-enum-conversion" $CB || echo "!!! PATCH FAILED: copybit cflags"
# 20.0 (31): MotoActions/MotoSettings include the old SettingsLib/common.mk, which adds legacy-preference-v14
# next to SettingsLib -> duplicate androidx.startup provider, manifest merger fails. Neither app uses SettingsLib.
if [[ $PV != 19.1 ]]; then
  for A in MotoActions MotoSettings; do
    sed -i '/^include frameworks\/base\/packages\/SettingsLib\/common.mk$/d' device/motorola/athene/$A/Android.mk
    grep -q "SettingsLib/common.mk" device/motorola/athene/$A/Android.mk && echo "!!! PATCH FAILED: $A SettingsLib"
  done
fi
# 20.0 (32): Android 12+ manifest merger requires explicit android:exported on components with intent-filters
if [[ $PV != 19.1 ]]; then
  python3 /jobs/overlay/add-exported.py device/motorola/athene/MotoActions/AndroidManifest.xml device/motorola/athene/MotoSettings/AndroidManifest.xml
fi
# 20.0 (33): Android 13 removed FDE; libfs_mgr rejects "encryptable=<path>" (only "encryptable=userdata" for
# adoptable storage is allowed) -> whole fstab fails to parse -> first stage init aborts -> reboot to bootloader.
# /data on athene is unencrypted anyway, so drop the flag from the /data lines.
if [[ $PV != 19.1 ]]; then
  for F in device/motorola/athene/rootdir/etc/fstab.qcom device/motorola/athene/rootdir/etc/recovery.fstab; do
    sed -i 's#,encryptable=/dev/block/bootdevice/by-name/metadata##' $F
    grep -q "encryptable=/dev/" $F && echo "!!! PATCH FAILED: FDE flag in $F"
  done
fi
# 20.0 (35) gpuservice BpfMap abort, (37) audio HAL threadpool assert; (36) netd uses the loop above
for pr in frameworks/native:frameworks_native-gpuwork-nobpf hardware/interfaces:hardware_interfaces-audio-threadpool build/make:build_make-linktype-relax system/core:system_core-refbase-legacy system/fs/fs_mgr:system_fs_fs_mgr-f2fs-legacy packages/modules/DnsResolver:packages_modules_DnsResolver-nobpf build/soong:build_soong-fsgen-libdirs; do
  R=${pr%%:*}; F=/jobs/patches/$PV/${pr##*:}.patch
  if [[ -f $F ]] && ! git -C $R apply --check -R $F 2>/dev/null; then git -C $R apply $F || echo "!!! PATCH FAILED: $F"; fi
done
# 21.0 (39): A14 removed BOARD_BUILD_SYSTEM_ROOT_IMAGE -> boot via first-stage ramdisk (see overlay/no-sar.py)
if [[ ${PV%%.*} -ge 21 ]]; then python3 /jobs/overlay/no-sar.py; fi
# 21.0 (40): A14 forces LOCAL_SDK_VERSION=system_current on vendor apps -> clashes with LOCAL_PRIVATE_PLATFORM_APIS.
# athene has no vendor partition anyway -> install MotoActions as a system app
if [[ ${PV%%.*} -ge 21 ]]; then sed -i "/^LOCAL_VENDOR_MODULE := true$/d" device/motorola/athene/MotoActions/Android.mk device/motorola/athene/MotoSettings/Android.mk; fi
# 21.0 (41): A14 always enforces VNDK link types; the 2016 msm8952 display/media HALs mix vendor+platform libs
# (worked at runtime on 20.0, non-Treble legacy linker) -> opt-in to warnings via build/make patch + board flag
if [[ ${PV%%.*} -ge 21 ]]; then
  grep -q "^BOARD_LOCAL_RELAXED_LINK_TYPES" device/motorola/athene/BoardConfig.mk || printf '\n# local (41)\nBOARD_LOCAL_RELAXED_LINK_TYPES := true\n' >> device/motorola/athene/BoardConfig.mk
fi
# 21.0 (42): A14 dropped HIDL health/usb/wifi/clearkey defaults + soft flac -> AIDL replacements (overlay/aidl-hals.py)
if [[ ${PV%%.*} -ge 21 ]]; then python3 /jobs/overlay/aidl-hals.py; fi
# 21.0 (43): blob interface libs that LOS 21 also builds from source -> duplicate install rules; keep the built ones
if [[ ${PV%%.*} -ge 21 ]]; then python3 /jobs/overlay/drop-blobs.py /jobs/overlay/dup-blobs-21.txt vendor/motorola/athene/athene-vendor.mk; fi
# 21.0 (44): legacy vndk-sp copy list: libbacktrace no longer has a device shared-lib output in A14
if [[ ${PV%%.*} -ge 21 ]]; then python3 /jobs/overlay/drop-packages.py /jobs/overlay/missing-vndksp-21.txt device/motorola/athene/vndk/vndk-sp-libs.mk; fi
# 21.0 (45): A14 libui/libhardware no longer re-export EGL/libhardware headers -> add gl_headers to the msm8952 display HAL modules
if [[ ${PV%%.*} -ge 21 ]]; then
  for f in $(grep -rl "display_headers" hardware/qcom-caf/msm8952/display --include=Android.mk); do
    grep -q gl_headers "$f" || sed -i 's/\(LOCAL_HEADER_LIBRARIES *:= *display_headers\)/\1 gl_headers/' "$f"
    grep -q libhardware_headers "$f" || sed -i 's/\(LOCAL_HEADER_LIBRARIES *:= *display_headers\)/\1 libhardware_headers/' "$f"   # (45b) hardware/gralloc.h
    grep -q libbinder_headers "$f" || sed -i 's/\(LOCAL_HEADER_LIBRARIES *:= *display_headers\)/\1 libutils_headers libbinder_headers/' "$f"   # (45c) utils/threads.h, binder/*.h
  done
  grep -q gl_headers hardware/qcom-caf/msm8952/display/libqdutils/Android.mk || echo "!!! PATCH FAILED: (45) gl_headers"
fi
# 21.0 (46): A14 removed <cutils/threads.h>; the GPS HAL only needs gettid() from bionic <unistd.h>
if [[ ${PV%%.*} -ge 21 ]]; then
  sed -i "s|#include <cutils/threads.h>|#include <unistd.h> /* local (46) */|" device/motorola/athene/gps/pla/android/loc_pla.h
  grep -q "cutils/threads.h" device/motorola/athene/gps/pla/android/loc_pla.h && echo "!!! PATCH FAILED: (46)"
  true
fi
# 21.0 (47): superseded by (58) (it changed the apex allowed_deps list)
# 21.0 (48): config.fs defines [AID_VENDOR_MOT_ESDFS] 3x; A14's fs_config_generator uses a strict configparser
if [[ ${PV%%.*} -ge 21 ]]; then
  python3 - device/motorola/athene/configs/config.fs <<'PYEOF'
import sys
p = sys.argv[1]; s = open(p).read()
b = "[AID_VENDOR_MOT_ESDFS]\nvalue: 5016\n\n"
i = s.find(b)
if i >= 0:
    s = s[:i + len(b)] + s[i + len(b):].replace(b, "")
    open(p, "w").write(s)
PYEOF
  [[ $(grep -c "^\[AID_VENDOR_MOT_ESDFS\]" device/motorola/athene/configs/config.fs) == 1 ]] || echo "!!! PATCH FAILED: (48)"
fi
# 21.0 (49): A14 system/sepolicy/public declares bt_device itself -> drop the legacy duplicate
if [[ ${PV%%.*} -ge 21 ]]; then
  sed -i '/^type bt_device, dev_type;/d' device/qcom/sepolicy-legacy/common/device.te
  grep -q "^type bt_device" device/qcom/sepolicy-legacy/common/device.te && echo "!!! PATCH FAILED: (49)"
  true
fi
# 21.0 (50): libhardware headers are no longer re-exported -> add libhardware_headers to the moto sensors HAL modules
if [[ ${PV%%.*} -ge 21 ]]; then
  F=device/motorola/athene/hardware-moto-sensors/Android.mk
  grep -q "local (50)" $F || sed -i 's/^\(\s*\)include \$(BUILD_\(SHARED_LIBRARY\|EXECUTABLE\))/\1LOCAL_HEADER_LIBRARIES += libhardware_headers # local (50)\n&/' $F
  grep -q "local (50)" $F || echo "!!! PATCH FAILED: (50)"
fi
# 21.0 (51): A14 clang errors on calling unprototyped function pointers (acdb_init) in the msm8952 audio HAL
if [[ ${PV%%.*} -ge 21 ]]; then
  F=hardware/qcom-caf/msm8952/audio/hal/Android.mk
  grep -q "local (51)" $F || sed -i '0,/^include \$(BUILD_SHARED_LIBRARY)/s//LOCAL_CFLAGS += -Wno-deprecated-non-prototype # local (51)\n&/' $F
  grep -q "local (51)" $F || echo "!!! PATCH FAILED: (51)"
fi
# 21.0 (52): A14 String8 dropped .string() -> .c_str() in the msm8952 hwcomposer
if [[ ${PV%%.*} -ge 21 ]]; then
  for f in hwc_dump_layers.cpp hwc.cpp hwc_mdpcomp.cpp; do
    sed -i -E 's/\b(hwcModuleCompTypeLog|hwcVisRegsScrLog|aBuf|sDump)\.string\(\)/\1.c_str()/g' hardware/qcom-caf/msm8952/display/libhwcomposer/$f
  done
  grep -rq "\.string()" hardware/qcom-caf/msm8952/display/libhwcomposer && echo "!!! PATCH FAILED: (52)"
  true
fi
# 21.0 (53): utils/Log.h is no longer reachable through liblog for vendor modules -> libutils_headers for mm-core
if [[ ${PV%%.*} -ge 21 ]]; then
  F=hardware/qcom-caf/msm8952/media/mm-core/Android.mk
  grep -q "local (53)" $F || sed -i 's/^include \$(BUILD_SHARED_LIBRARY)/LOCAL_HEADER_LIBRARIES += libutils_headers # local (53)\n&/' $F
  grep -q "local (53)" $F || echo "!!! PATCH FAILED: (53)"
fi
# 21.0 (55): ims-ext-common_system is a boot jar; A14's check_boot_jars wants every sub-package allow-listed
if [[ ${PV%%.*} -ge 21 ]]; then
  F=build/soong/scripts/check_boot_jars/package_allowed_list.txt
  for p in 'org\.codeaurora\.ims\.internal' 'org\.codeaurora\.ims\.utils'; do
    grep -qxF "$p" $F || printf '%s\n' "$p" >> $F
  done
  grep -qxF 'org\.codeaurora\.ims\.internal' $F || echo "!!! PATCH FAILED: (55)"
fi
# 21.0 (56): A14 libvintf rejects HIDL <hal> entries without <fqname>/<interface>; drop the unused broadcastradio@1.0 passthrough entry
if [[ ${PV%%.*} -ge 21 ]]; then
  python3 - device/motorola/athene/configs/hidl/manifest.xml <<'PYEOF'
import re, sys
p = sys.argv[1]; s = open(p).read()
n = re.sub(r'[ \t]*<hal format="hidl">\s*<name>android\.hardware\.broadcastradio</name>.*?</hal>\n', '', s, flags=re.S)
if n != s: open(p, "w").write(n)
PYEOF
  # (56b) renderscript@1.0 passthrough has no instance either -> give it IDevice/default
  python3 - device/motorola/athene/configs/hidl/manifest.xml <<'PYEOF'
import re, sys
p = sys.argv[1]; s = open(p).read()
def fix(m):
    h = m.group(0)
    if "<interface>" in h: return h
    return h.replace("</hal>", "    <interface>\n            <name>IDevice</name>\n            <instance>default</instance>\n        </interface>\n    </hal>")
n = re.sub(r'<hal format="hidl">\s*<name>android\.hardware\.renderscript</name>.*?</hal>', fix, s, flags=re.S)
if n != s: open(p, "w").write(n)
PYEOF
  grep -q "android.hardware.broadcastradio" device/motorola/athene/configs/hidl/manifest.xml && echo "!!! PATCH FAILED: (56)"
  true
fi
# 21.0 (57): A14 needs a shipping FCM level (no matrices < 5 left) -> target-level=5, plus a device framework
# matrix for the vendor HALs no AOSP/Lineage FCM lists (list from checkvintf --check-compat: /jobs/overlay/fcm-21.txt)
if [[ ${PV%%.*} -ge 21 ]]; then
  M=device/motorola/athene/configs/hidl/manifest.xml
  grep -q 'target-level=' $M || sed -i '0,/<manifest version="1.0" type="device">/s//<manifest version="1.0" type="device" target-level="5">/' $M
  python3 /jobs/overlay/gen-fcm.py /jobs/overlay/fcm-21.txt device/motorola/athene/configs/hidl/athene_framework_matrix.xml
  grep -q "athene_framework_matrix.xml" device/motorola/athene/BoardConfig.mk || printf '\n# local (57)\nDEVICE_FRAMEWORK_COMPATIBILITY_MATRIX_FILE += $(DEVICE_PATH)/configs/hidl/athene_framework_matrix.xml\n' >> device/motorola/athene/BoardConfig.mk
  grep -q 'target-level="5"' $M || echo "!!! PATCH FAILED: (57)"
fi
# 21.0 (59): no system-as-root any more -> recovery.fstab must mount system at /system (ota_from_target_files KeyError '/system')
if [[ ${PV%%.*} -ge 21 ]]; then
  F=device/motorola/athene/rootdir/etc/recovery.fstab
  sed -i -E 's#^(/dev/block/bootdevice/by-name/system\s+)/(\s+)#\1/system\2#' $F
  grep -qE "^/dev/block/bootdevice/by-name/system\s+/system\s" $F || echo "!!! PATCH FAILED: (59)"
fi
# 21.0 (60): A14 EGL loader has no egl-dir fallback -> ro.hardware.egl=adreno; Adreno 405 can't make the
# RGBA_FP16 textures SurfaceFlinger's shader-cache priming uses -> skip priming
if [[ ${PV%%.*} -ge 21 ]]; then
  grep -q "local (60)" device/motorola/athene/device.mk || cat >> device/motorola/athene/device.mk <<'MK'

# local (60): A14 graphics
PRODUCT_VENDOR_PROPERTIES += ro.hardware.egl=adreno
PRODUCT_SYSTEM_PROPERTIES += service.sf.prime_shader_cache=0
# local (64): fs_mgr formats /data as plain f2fs (3.10 driver)
PRODUCT_VENDOR_PROPERTIES += ro.fs_mgr.f2fs_legacy=true
MK
fi
# 21.0 (63): imsrcsd (IMS RCS blob) needs a HIDL symbol A14 removed -> crash loop; RCS isn't needed
if [[ ${PV%%.*} -ge 21 ]]; then
  F=device/motorola/athene/rootdir/etc/init.qcom.rc
  grep -q "local (63)" $F || sed -i 's|^service vendor.imsrcsservice /vendor/bin/imsrcsd$|&\n    disabled # local (63)|' $F
  grep -q "local (63)" $F || echo "!!! PATCH FAILED: (63)"
fi
# 21.0 (68): no serial console - nothing listens on ttyHSL0 and printk at 115200 baud stalls the system under log storms
if [[ ${PV%%.*} -ge 21 ]]; then
  sed -i -e "s/^BOARD_KERNEL_CMDLINE := console=ttyHSL0,115200,n8 /BOARD_KERNEL_CMDLINE := /" -e "/^BOARD_KERNEL_CMDLINE/s/ earlyprintk//" device/motorola/athene/BoardConfig.mk
  grep -q "console=ttyHSL0,115200" device/motorola/athene/BoardConfig.mk && echo "!!! PATCH FAILED: (68)"
  true
fi
# 21.0 (71): HIDL ABI shim (gBnConstructorMap) for the old interface blobs, see overlay/hidl-shim.py
if [[ ${PV%%.*} -ge 21 ]]; then python3 /jobs/overlay/hidl-shim.py; fi
# 21.0 (72): no dalvik heap profile was inherited -> ART default 16 MB growth limit, system_server OOMs
if [[ ${PV%%.*} -ge 21 ]]; then grep -q "phone-xhdpi-2048-dalvik-heap" device/motorola/athene/device.mk || printf "\n# local (72)\n\$(call inherit-product, frameworks/native/build/phone-xhdpi-2048-dalvik-heap.mk)\n" >> device/motorola/athene/device.mk; fi
# 22.2 (73): A15 surfaceflinger pulls //<qcom ns>/display:display_intf_headers and -DQCOM_UM_FAMILY when
# qtidisplay.headers_namespace is set; the 2016 msm8952 display HAL has neither -> do not set it for msm8952
if [[ ${PV%%.*} -ge 22 ]]; then
  F=hardware/qcom-caf/common/BoardConfigQcom.mk
  grep -q "local (73)" $F || sed -i 's|^    $(call soong_config_set,qtidisplay,headers_namespace,$(QCOM_SOONG_NAMESPACE)/display)$|    # local (73): legacy msm8952 display HAL has no display_intf_headers\n    ifneq ($(TARGET_BOARD_PLATFORM),msm8952)\n&\n    endif|' $F
  grep -q "local (73)" $F || echo "!!! PATCH FAILED: (73)"
fi
# 22.2 (75): hardware/qcom-caf/common no longer sets MSM_VIDC_TARGET_LIST (in 20/21 msm8952 was never in it either,
# so its OMX/c2d libs were never built - same-named modules from other SoC HALs satisfied PRODUCT_PACKAGES).
# 22.2 namespaces those -> missing libOmxVdec/Venc/VidcCommon/libc2dcolorconvert. Build the msm8952 media HAL.
if [[ ${PV%%.*} -ge 22 ]]; then
  B=device/motorola/athene/BoardConfig.mk
  grep -q "local (75)" $B || printf '\n# local (75): build the msm8952 OMX video HAL\nMSM_VIDC_TARGET_LIST := msm8952\n' >> $B
fi
# 22.2 (76): device.mk copies libprotobuf-cpp-{lite,full}-v29 from prebuilts/vndk/v29 (gone in 22.2); hardware/lineage/compat
# now has cc_prebuilt modules with the same install paths -> "overriding commands". Use the modules instead.
if [[ ${PV%%.*} -ge 22 ]]; then python3 /jobs/overlay/fix76.py; fi
# 22.2 (77): lineage_generator generated_kernel_includes runs in sbox, which clears $(genDir); kernel 3.10's Makefile
# refuses O=<dir> that does not exist (newer kernels mkdir it) -> create it first
if [[ ${PV%%.*} -ge 22 ]]; then
  F=vendor/lineage/build/soong/Android.bp
  grep -q 'cmd: "mkdir -p $(KERNEL_BUILD_OUT_PREFIX)$(genDir) && $(PATH_OVERRIDE_SOONG) $(KERNEL_MAKE_CMD)' $F || \
    sed -i 's|    cmd: "$(PATH_OVERRIDE_SOONG) $(KERNEL_MAKE_CMD) $(KERNEL_MAKE_FLAGS) -C $(TARGET_KERNEL_SOURCE) O=$(KERNEL_BUILD_OUT_PREFIX)$(genDir) |    cmd: "mkdir -p $(KERNEL_BUILD_OUT_PREFIX)$(genDir) \&\& $(PATH_OVERRIDE_SOONG) $(KERNEL_MAKE_CMD) $(KERNEL_MAKE_FLAGS) -C $(TARGET_KERNEL_SOURCE) O=$(KERNEL_BUILD_OUT_PREFIX)$(genDir) |' $F
  [[ ${PV%%.*} -ge 23 ]] || grep -q 'cmd: "mkdir -p $(KERNEL_BUILD_OUT_PREFIX)$(genDir) && ' $F || echo "!!! PATCH FAILED: (77)"
fi
# local (78): C++20 libc++ removed shared_ptr::unique()
F=device/motorola/athene/gps/utils/LocIpc.h
sed -i "s/mSocket\.unique()/(mSocket.use_count() == 1)/" $F
grep -q "mSocket.use_count() == 1" $F || echo "!!! PATCH FAILED: (78)"
# local (79): Doze -> Android.bp using org.lineageos.settings.resources
if [[ ${PV%%.*} -ge 22 ]]; then
  rm -f device/motorola/athene/doze/Android.mk
  cp /jobs/overlay/doze-22.bp device/motorola/athene/doze/Android.bp
  [[ -f device/motorola/athene/doze/Android.bp && ! -f device/motorola/athene/doze/Android.mk ]] || echo "!!! PATCH FAILED: (79)"
fi
# local (80): legacy vendor sepolicy has no vendor_hal_soter attribute (no soter HAL on athene)
if [[ ${PV%%.*} -ge 22 ]]; then
  F=device/lineage/sepolicy/qcom/private/platform_app.te
  sed -i "s/^hal_client_domain(platform_app[_0-9]*, vendor_hal_soter)/# local (80) &/" $F
  grep -q "^hal_client_domain(platform_app[_0-9]*, vendor_hal_soter)" $F && echo "!!! PATCH FAILED: (80)"
fi
# local (115): LOS 24 qcom vendor_init.te sets vendor_ssr_prop, a type only the newer qcom vendor sepolicy defines (legacy has none)
if [[ ${PV%%.*} -ge 24 ]]; then
  F=device/lineage/sepolicy/qcom/vendor/vendor_init.te
  [[ -f $F ]] && sed -i "s/^set_prop(vendor_init, vendor_ssr_prop)/# local (115) &/" $F
  [[ -f $F ]] && grep -q "^set_prop(vendor_init, vendor_ssr_prop)" $F && echo "!!! PATCH FAILED: (115)"
fi
# local (81): build prop override keys
if [[ ${PV%%.*} -ge 22 ]]; then python3 /jobs/overlay/fix81.py; fi
# local (82): host_init_verifier rejects the C-style comment header in perfservice.rc
F=vendor/motorola/athene/proprietary/etc/init/perfservice.rc
sed -i -E "1,6{s|^/\*|#|;s|^ \*/?|#|}" $F
head -1 $F | grep -q "^#" || echo "!!! PATCH FAILED: (82)"
# local (83): new clang -Werror on "using namespace std" before any std header in the msm8952 OMX audio encoders
for F in hardware/qcom-caf/msm8952/audio/mm-audio/aenc-{aac,amrnb,evrc,qcelp13}/qdsp6/Android.mk; do
  grep -q "local (83)" $F || sed -i "/^LOCAL_CFLAGS *:= /a LOCAL_CFLAGS += -Wno-error  # local (83)" $F
  grep -q "local (83)" $F || echo "!!! PATCH FAILED: (83) $F"
done
# local (84): A15 defaults AB_OTA_UPDATER to true when unset; athene is non-A/B
if [[ ${PV%%.*} -ge 22 ]]; then
  F=device/motorola/athene/BoardConfig.mk
  grep -q "local (84)" $F || printf "
# local (84): non-A/B device (A15 defaults AB_OTA_UPDATER to true)
AB_OTA_UPDATER := false
" >> $F
  grep -q "^AB_OTA_UPDATER := false" $F || echo "!!! PATCH FAILED: (84)"
fi
# local (85): real recovery partition (mmcblk0p29) is 32968 sectors = 16879616 B; shrink the 22.2 recovery to fit
if [[ ${PV%%.*} -ge 22 ]]; then
  F=device/motorola/athene/BoardConfig.mk
  sed -i -E "s/^BOARD_RECOVERYIMAGE_PARTITION_SIZE := 17408000(.*)/BOARD_RECOVERYIMAGE_PARTITION_SIZE := 16879616    # local (85): real p29 size, was 17408000/" $F
  grep -q "^TARGET_RECOVERY_DENSITY" $F || printf "
# local (85): smaller recovery text images so recovery fits p29
TARGET_RECOVERY_DENSITY := xhdpi
" >> $F
  python3 /jobs/overlay/fix85.py
  grep -q "^BOARD_RECOVERYIMAGE_PARTITION_SIZE := 16879616" $F && grep -q "^TARGET_RECOVERY_DENSITY := xhdpi" $F || echo "!!! PATCH FAILED: (85)"
fi
# local (86): A15 fsck.f2fs "repairs" (= corrupts) the 3.10-kernel f2fs /data (rewrites nat_bits, unlinks /data/system).
# No boot-time fsck on /data, and never auto-format it.
if [[ ${PV%%.*} -ge 22 ]]; then
  F=device/motorola/athene/rootdir/etc/fstab.qcom
  sed -i -E "/by-name\/userdata/s/latemount,wait,check,formattable,/latemount,wait,/" $F
  grep "by-name/userdata" $F | grep -qE "check|formattable" && echo "!!! PATCH FAILED: (86)"
fi
# local (89): A16 dropped HIDL vibrator 1.0 -> AIDL legacy wrapper (overlay/fix89.py)
if [[ ${PV%%.*} -ge 23 ]]; then python3 /jobs/overlay/fix89.py; fi
# local (90): Lineage 23 mkdir modules for firmware_mnt/dsp clash with device Android.mk rules (overlay/fix90.py)
if [[ ${PV%%.*} -ge 23 ]]; then python3 /jobs/overlay/fix90.py; fi
# local (91): restore binary.mk KERNEL_OBJ/usr -> generated_kernel_headers hack dropped in Lineage 23 (overlay/fix91.py)
if [[ ${PV%%.*} -ge 23 ]]; then python3 /jobs/overlay/fix91.py; fi
# local (92): Lineage 23 kernel headers genrule lost mkdir -p of O= dir, 3.10 Makefile needs it (overlay/fix92.py)
if [[ ${PV%%.*} -ge 23 ]]; then python3 /jobs/overlay/fix92.py; fi
# local (93): sepolicy M4DEFS skip for msm8952, display_defs.h restore, audio gnu17, drop HIDL memtrack (overlay/fix93.py)
if [[ ${PV%%.*} -ge 23 ]]; then python3 /jobs/overlay/fix93.py; fi
# local (94): sepolicy_test report-only on legacy qcom policy (94b compressed APEX withdrawn, see 95) (overlay/fix94.py)
if [[ ${PV%%.*} -ge 23 ]]; then python3 /jobs/overlay/fix94.py; fi
# local (95): system.img fit: undo 94b, inode count 16384, drop Seedvault (overlay/fix95.py)
if [[ ${PV%%.*} -ge 23 ]]; then python3 /jobs/overlay/fix95.py; fi
# local (96): restore separated QCDT dt.img in boot.img (mkbootimg --dt, Makefile, releasetools) (overlay/fix96.py)
if [[ ${PV%%.*} -ge 23 ]]; then python3 /jobs/overlay/fix96.py; fi
# local (97): bionic arc4random MADV_WIPEONFORK (4.14+) fallback, A16 init aborted with exit 127 on 3.10 (overlay/fix97.py)
if [[ ${PV%%.*} -ge 23 ]]; then python3 /jobs/overlay/fix97.py; fi
# local (98): libsepol drops NLMSG xperm rules for policy version <= 30 (3.10 kernel) (overlay/fix98.py)
if [[ ${PV%%.*} -ge 23 ]]; then python3 /jobs/overlay/fix98.py; fi
# local (99): libprocessgroup A15 behaviour on 3.10 (blkio optional, non-fatal setup, cpuset mount, no v2 isolation) (overlay/fix99.py)
if [[ ${PV%%.*} -ge 23 ]]; then python3 /jobs/overlay/fix99.py; fi
# local (100): linkerconfig legacy (single namespace) config restored from A15 (overlay/fix100.py)
# WITHDRAWN 2026-11-19: legacy config hangs boot (keystore2/keymaster-3-0 exit 1 loop, no adbd)
# if [[ ${PV%%.*} -ge 23 ]]; then python3 /jobs/overlay/fix100.py; fi
# local (101): hwcomposer.msm8952 without libmedia (isolated vendor namespace) (overlay/fix101.py)
if [[ ${PV%%.*} -ge 23 ]]; then python3 /jobs/overlay/fix101.py; fi
# local (102): libdisplayconfig as vendor module (isolated vendor namespace) (overlay/fix102.py)
if [[ ${PV%%.*} -ge 23 ]]; then python3 /jobs/overlay/fix102.py; fi
# local (103): netbpfload kernel version gates non-fatal on 3.10 (overlay/fix103.py)
if [[ ${PV%%.*} -ge 23 ]]; then python3 /jobs/overlay/fix103.py; fi
# local (104): /metadata tmpfs for A16 aconfig storage (no metadata partition) (overlay/fix104.py)
if [[ ${PV%%.*} -ge 23 ]]; then python3 /jobs/overlay/fix104.py; fi
# local (105): no virtual fingerprint/face HAL wait when its APEX is absent (overlay/fix105.py)
if [[ ${PV%%.*} -ge 23 ]]; then python3 /jobs/overlay/fix105.py; fi
# local (106): libmeminfo GPU mem map access() check before BpfMapRO (overlay/fix106.py)
if [[ ${PV%%.*} -ge 23 ]]; then python3 /jobs/overlay/fix106.py; fi
# local (107): libsqlite/libnetutils vendor variants (GNSS HAL, CNE) (overlay/fix107.py)
if [[ ${PV%%.*} -ge 23 ]]; then python3 /jobs/overlay/fix107.py; fi
# local (108): A16 vendor ns libs (.vendor variants, system linker provides + vendor linker.config.pb), tombstoned no-O_TMPFILE, drop NFC/compass
if [[ ${PV%%.*} -ge 23 ]]; then python3 /jobs/overlay/fix108.py; fi
# local (109): wire libinit_athene into init (model name, radio/multisim props)
if [[ ${PV%%.*} -ge 23 ]]; then python3 /jobs/overlay/fix109.py; fi
# local (110): USB HAL reports a fixed micro-USB port (else no data role -> USB modes greyed out)
if [[ ${PV%%.*} -ge 23 ]]; then python3 /jobs/overlay/fix110.py; fi
# local (111): A17 dropped HIDL light@2.0 -> LineageOS AIDL sysfs light HAL
if [[ ${PV%%.*} -ge 24 ]]; then python3 /jobs/overlay/fix111.py; fi
# local (112): restore FCM level 5 matrix (A17 dropped it; vendor manifest is level 5)
if [[ ${PV%%.*} -ge 24 ]]; then python3 /jobs/overlay/fix112.py; fi
# local (113): GCC-built 3.10 kernel + dt.img as prebuilts (LOS 24 kernel build is clang-only); clang host tools for headers
if [[ ${PV%%.*} -ge 24 ]]; then python3 /jobs/overlay/fix113.py; fi
# local (114): Doze help strings dropped from devicesettings resources
if [[ ${PV%%.*} -ge 24 ]]; then python3 /jobs/overlay/fix114.py; fi
# local (116): QTI power HAL display-config AIDL namespace
if [[ ${PV%%.*} -ge 24 ]]; then python3 /jobs/overlay/fix116.py; fi
# local (117): LOS 24 system.img overflow -> drop optional apps (overlay/fix117.py)
# (117 retired 2026-11-22: real partition is bigger, see 124)
# local (118): skip full recovery.img copy in /system (overlay/fix118.py)
if [[ ${PV%%.*} -ge 24 ]]; then python3 /jobs/overlay/fix118.py; fi
# local (119): A17 BPF loader on 3.10 (overlay/fix119.py)
if [[ ${PV%%.*} -ge 24 ]]; then PYTHONDONTWRITEBYTECODE=1 python3 /jobs/overlay/fix119.py; fi
# local (120): ueventd path (overlay/fix120.py)
if [[ ${PV%%.*} -ge 24 ]]; then PYTHONDONTWRITEBYTECODE=1 python3 /jobs/overlay/fix120.py; fi
# local (121): legacy gralloc (overlay/fix121.py)
if [[ ${PV%%.*} -ge 24 ]]; then PYTHONDONTWRITEBYTECODE=1 python3 /jobs/overlay/fix121.py; fi
# local (122): zygote /dev/ion (overlay/fix122.py)
if [[ ${PV%%.*} -ge 24 ]]; then PYTHONDONTWRITEBYTECODE=1 python3 /jobs/overlay/fix122.py; fi
# local (123): power HAL display-config lib (overlay/fix123.py)
if [[ ${PV%%.*} -ge 24 ]]; then PYTHONDONTWRITEBYTECODE=1 python3 /jobs/overlay/fix123.py; fi
# local (124): real system size, restore 117 apps (overlay/fix124.py)
if [[ ${PV%%.*} -ge 24 ]]; then PYTHONDONTWRITEBYTECODE=1 python3 /jobs/overlay/fix124.py; fi
# local (125): ringbuf maps absent on 3.10 (overlay/fix125.py)
if [[ ${PV%%.*} -ge 24 ]]; then PYTHONDONTWRITEBYTECODE=1 python3 /jobs/overlay/fix125.py; fi
# local (126): MotoSettings -> SettingsLib expressive UI (overlay/fix126.py)
if [[ ${PV%%.*} -ge 24 ]]; then PYTHONDONTWRITEBYTECODE=1 python3 /jobs/overlay/fix126.py; fi
# local (127): 3 FB slots (cmd-panel tearing) + blur (overlay/fix127.py)
if [[ ${PV%%.*} -ge 24 ]]; then PYTHONDONTWRITEBYTECODE=1 python3 /jobs/overlay/fix127.py; fi
# local (128): wifi chip mode 3 from start (overlay/fix128.py)
if [[ ${PV%%.*} -ge 24 ]]; then PYTHONDONTWRITEBYTECODE=1 python3 /jobs/overlay/fix128.py; fi
# local (129): AIDL wpa_supplicant service declaration (overlay/fix129.py)
if [[ ${PV%%.*} -ge 24 ]]; then PYTHONDONTWRITEBYTECODE=1 python3 /jobs/overlay/fix129.py; fi
# local (130): install BT HIDL 1.0 interface lib for the prebuilt BT HAL (overlay/fix130.py)
if [[ ${PV%%.*} -ge 24 ]]; then PYTHONDONTWRITEBYTECODE=1 python3 /jobs/overlay/fix130.py; fi
# local (131): legacy HIDL constructor maps shared with libhidlbase (overlay/fix131.py)
if [[ ${PV%%.*} -ge 24 ]]; then PYTHONDONTWRITEBYTECODE=1 python3 /jobs/overlay/fix131.py; fi
# local (132): Wi-Fi HAL writes fwpath=sta in chip mode 3 so built-in prima starts (overlay/fix132.py)
if [[ ${PV%%.*} -ge 24 ]]; then PYTHONDONTWRITEBYTECODE=1 python3 /jobs/overlay/fix132.py; fi
# local (133): ro.zygote.disable_gl_preload (Adreno blob clobbers x18 -> SCS crash in BT) (overlay/fix133.py)
if [[ ${PV%%.*} -ge 24 ]]; then PYTHONDONTWRITEBYTECODE=1 python3 /jobs/overlay/fix133.py; fi
# local (134): RT budget for cpu cgroups (RT_GROUP_SCHED kernel, BT needs SCHED_FIFO) (overlay/fix134.py)
if [[ ${PV%%.*} -ge 24 ]]; then PYTHONDONTWRITEBYTECODE=1 python3 /jobs/overlay/fix134.py; fi
# local (135): netlink IFA_FLAGS optional (3.10 kernel), Wi-Fi/USB get IP provisioning (overlay/fix135.py)
if [[ ${PV%%.*} -ge 24 ]]; then PYTHONDONTWRITEBYTECODE=1 python3 /jobs/overlay/fix135.py; fi
# local (136): Bluetooth profile sysprops (overlay/fix136.py)
if [[ ${PV%%.*} -ge 24 ]]; then PYTHONDONTWRITEBYTECODE=1 python3 /jobs/overlay/fix136.py; fi
# local (137): Bluetooth OPP share/enable activities shipped enabled (overlay/fix137.py)
if [[ ${PV%%.*} -ge 24 ]]; then PYTHONDONTWRITEBYTECODE=1 python3 /jobs/overlay/fix137.py; fi
# local (138): Widevine HAL links (protobuf v29) and is declared as @1.2 (overlay/fix138.py)
if [[ ${PV%%.*} -ge 24 ]]; then PYTHONDONTWRITEBYTECODE=1 python3 /jobs/overlay/fix138.py; fi
# local (139): system libhidltransport for Motorola camera libs (overlay/fix139.py)
if [[ ${PV%%.*} -ge 24 ]]; then PYTHONDONTWRITEBYTECODE=1 python3 /jobs/overlay/fix139.py; fi
# local (140): camera HAL: drop dead libcamerabgproc-jni NEEDED (overlay/fix140.py)
if [[ ${PV%%.*} -ge 24 ]]; then PYTHONDONTWRITEBYTECODE=1 python3 /jobs/overlay/fix140.py; fi
# local (141): drop drm@1.0-service (aborts, unused) (overlay/fix141.py)
if [[ ${PV%%.*} -ge 24 ]]; then PYTHONDONTWRITEBYTECODE=1 python3 /jobs/overlay/fix141.py; fi
# local (142): MotoActions ported to SettingsLib, gestures tile in Settings > System > Gestures (overlay/fix142.py)
if [[ ${PV%%.*} -ge 24 ]]; then PYTHONDONTWRITEBYTECODE=1 python3 /jobs/overlay/fix142.py; fi
# local (143): do not start mm-pp-daemon (cannot link on A17, crash loop) (overlay/fix143.py)
if [[ ${PV%%.*} -ge 24 ]]; then PYTHONDONTWRITEBYTECODE=1 python3 /jobs/overlay/fix143.py; fi
# local (144): hwui bitmap parcel blob: retry seal with F_SEAL_WRITE on pre-5.1 kernels (overlay/fix144.py)
if [[ ${PV%%.*} -ge 24 ]]; then PYTHONDONTWRITEBYTECODE=1 python3 /jobs/overlay/fix144.py; fi
# local (145): darker Pixel-like shade in dark mode, palette colors (overlay/fix145.py)
if [[ ${PV%%.*} -ge 24 ]]; then PYTHONDONTWRITEBYTECODE=1 python3 /jobs/overlay/fix145.py; fi
# local (147): bionic posix_spawn CLOEXEC_DEFAULT fallback without close_range (hotspot/dnsmasq) (overlay/fix147.py)
if [[ ${PV%%.*} -ge 24 ]]; then PYTHONDONTWRITEBYTECODE=1 python3 /jobs/overlay/fix147.py; fi
# local (148): Bluetooth Audio HAL + bluetooth audio module for A2DP (audio stayed on the speaker) (overlay/fix148.py)
if [[ ${PV%%.*} -ge 24 ]]; then PYTHONDONTWRITEBYTECODE=1 python3 /jobs/overlay/fix148.py; fi
# local (149): camera: libfastcvopt + libmmcamera_imglib also in /system/lib for the JustShoot libs (overlay/fix149.py)
if [[ ${PV%%.*} -ge 24 ]]; then PYTHONDONTWRITEBYTECODE=1 python3 /jobs/overlay/fix149.py; fi
# local (150): loc_launcher started as root like stock (drops to gps itself; as user gps it exited 255) (overlay/fix150.py)
if [[ ${PV%%.*} -ge 24 ]]; then PYTHONDONTWRITEBYTECODE=1 python3 /jobs/overlay/fix150.py; fi
# local (151): /system full (2560 MB): drop Updater (no OTA server for unofficial builds) and
# ImsServiceEntitlement (no IMS on athene) from the inherited product lists, ~12 MB (overlay/drop-151.txt)
if [[ ${PV%%.*} -ge 24 ]]; then python3 /jobs/overlay/drop-packages.py /jobs/overlay/drop-151.txt vendor/lineage/config/common.mk build/make/target/product/telephony_product.mk; fi
# local (153): camera services stop crash looping: no motcamera provider rc, libhwbinder NEEDED dropped,
# 32-bit system camera.device@1.0 (overlay/fix153.py)
if [[ ${PV%%.*} -ge 24 ]]; then PYTHONDONTWRITEBYTECODE=1 python3 /jobs/overlay/fix153.py; fi
# local (154): no compass on athene: unavailable-feature in a vendor permissions file (overlay/fix154.py)
if [[ ${PV%%.*} -ge 24 ]]; then PYTHONDONTWRITEBYTECODE=1 python3 /jobs/overlay/fix154.py; fi
# local (155): health HAL with Android battery current sign (qpnp-fg reports discharge positive) (overlay/fix155.py, overlay/fix155/)
if [[ ${PV%%.*} -ge 24 ]]; then PYTHONDONTWRITEBYTECODE=1 python3 /jobs/overlay/fix155.py; fi
# local (156): /system built for the resized partition (3392 MB) + install refuses a stock-size partition (overlay/fix156.py)
# WITHDRAWN 2026-11-26: the Motorola bootloader restores the stock GPT on every boot, so the resize does not last
# if [[ ${PV%%.*} -ge 24 ]]; then PYTHONDONTWRITEBYTECODE=1 python3 /jobs/overlay/fix156.py; fi
# local (157): SELinux step 1: four vendor services labeled into existing HAL domains (overlay/fix157.py)
if [[ ${PV%%.*} -ge 24 ]]; then PYTHONDONTWRITEBYTECODE=1 python3 /jobs/overlay/fix157.py; fi
# local (158): Blur effects switch in Moto Settings > Display (Settings.Global.DISABLE_WINDOW_BLURS) (overlay/fix158.py)
if [[ ${PV%%.*} -ge 24 ]]; then PYTHONDONTWRITEBYTECODE=1 python3 /jobs/overlay/fix158.py; fi
# local (159): /product on the unused oem partition (p45, 656 MB); also undoes withdrawn 156 (overlay/fix159.py)
if [[ ${PV%%.*} -ge 24 ]]; then PYTHONDONTWRITEBYTECODE=1 python3 /jobs/overlay/fix159.py; fi
# local (160): shade keeps its colors after screen off/on (ScrimState UNLOCKED after display blanking) (overlay/fix160.py)
if [[ ${PV%%.*} -ge 24 ]]; then PYTHONDONTWRITEBYTECODE=1 python3 /jobs/overlay/fix160.py; fi
# local (161): deep Doze: motion sensor = Motorola Motion Detect (type 30) (overlay/fix161.py)
if [[ ${PV%%.*} -ge 24 ]]; then PYTHONDONTWRITEBYTECODE=1 python3 /jobs/overlay/fix161.py; fi
# local (162): no fingerprint feature on the XT1622 (bootloader SKU) (overlay/fix162.py)
if [[ ${PV%%.*} -ge 24 ]]; then PYTHONDONTWRITEBYTECODE=1 python3 /jobs/overlay/fix162.py; fi
# local (163): hotspot MAC randomization off (prima beacons with its fixed address) (overlay/fix163.py)
if [[ ${PV%%.*} -ge 24 ]]; then PYTHONDONTWRITEBYTECODE=1 python3 /jobs/overlay/fix163.py; fi
# local (166): cameras work: vendor libshims_camera with old-ABI Fence + tolerant mutex destroy (renamed
# imports in camera.msm8952 and libmmcamera2_isp_modules), libshims_justshoot for libjustshoot,
# camera provider as hwbinder in VINTF (overlay/fix166.py, overlay/fix166/)
if [[ ${PV%%.*} -ge 24 ]]; then PYTHONDONTWRITEBYTECODE=1 python3 /jobs/overlay/fix166.py; fi
# local (167): video recording: libadsprpc NEEDED by the camera HAL (its pthread key destructor
# outlived the library); kernel FUSE copies direct-I/O writes from ion mappings (local-patches/0013)
if [[ ${PV%%.*} -ge 24 ]]; then PYTHONDONTWRITEBYTECODE=1 python3 /jobs/overlay/fix167.py; fi
# local (168): flashlight: camera.athene HAL wrapper adds set_torch_mode (qpnp torch_0 + switch LEDs), ro.hardware.camera=athene
# (overlay/fix168.py, overlay/fix168/)
if [[ ${PV%%.*} -ge 24 ]]; then PYTHONDONTWRITEBYTECODE=1 python3 /jobs/overlay/fix168.py; fi
# local (169): video playback: gralloc no longer maps usage 0x00400000 (now VIDEO_DECODER) to the
# missing ION camera heap (overlay/fix169.py)
if [[ ${PV%%.*} -ge 24 ]]; then PYTHONDONTWRITEBYTECODE=1 python3 /jobs/overlay/fix169.py; fi
# local (170): camera provider crash after a photo: keep libcrypto loaded (overlay/fix170.py)
if [[ ${PV%%.*} -ge 24 ]]; then PYTHONDONTWRITEBYTECODE=1 python3 /jobs/overlay/fix170.py; fi
# local (172): camera daemon crash on mode switch: keep all chromatix tuning libs loaded (overlay/fix172.py)
if [[ ${PV%%.*} -ge 24 ]]; then PYTHONDONTWRITEBYTECODE=1 python3 /jobs/overlay/fix172.py; fi
# local (174): kernel leaves eMMC command queueing off (UI freezes on an incomplete read under memory pressure);
# shipped in the prebuilt kernel installed by fix113 (local-patches/0014)
# local (175): camera wrapper flushes a preview request the HAL never finishes (drain timeout on session switch);
# built with the wrapper by fix168 (overlay/fix168/camera_wrapper.c)
# local (176): camera wrapper removes RAW from the back camera too (daemon crash on RAW); built by fix168
# local (177): camcorder profiles: no 4K (encoder max 1920x1920), 480p = 640x480 (overlay/fix177.py)
if [[ ${PV%%.*} -ge 24 ]]; then PYTHONDONTWRITEBYTECODE=1 python3 /jobs/overlay/fix177.py || echo "!!! PATCH FAILED: (177)"; fi
# local (178): camera daemon use-after-free in AF (msg->type read after queueing): libmmcamera2_stats_modules.so byte patch (overlay/fix178.py)
if [[ ${PV%%.*} -ge 24 ]]; then PYTHONDONTWRITEBYTECODE=1 python3 /jobs/overlay/fix178.py || echo "!!! PATCH FAILED: (178)"; fi
# local (179): streamed adb install: FileUtils.copy uses a userspace copy for AF_UNIX sockets (3.10 cannot splice from them) (overlay/fix179.py)
if [[ ${PV%%.*} -ge 24 ]]; then PYTHONDONTWRITEBYTECODE=1 python3 /jobs/overlay/fix179.py; fi
# local (182): SELinux step 2: device/athene-local policy dir (labels, motosh + panel HAL domains, rules) + modem fs context (overlay/fix182.py, overlay/fix182/)
if [[ ${PV%%.*} -ge 24 ]]; then PYTHONDONTWRITEBYTECODE=1 python3 /jobs/overlay/fix182.py || echo "!!! PATCH FAILED: (182)"; fi
# local (183): SELinux step 3: more labels and rules (vendor dir athene-local3), system_ext domains for perfservice, qtelephony, dataservice_app (overlay/fix183.py, overlay/fix183/)
if [[ ${PV%%.*} -ge 24 ]]; then PYTHONDONTWRITEBYTECODE=1 python3 /jobs/overlay/fix183.py || echo "!!! PATCH FAILED: (183)"; fi
# local (184): SELinux enforcing by default (cmdline) + last rules from the runtime enforcing test (overlay/fix184.py, overlay/fix184/; fallback tools/pc/boot-permissive.sh)
if [[ ${PV%%.*} -ge 24 ]]; then PYTHONDONTWRITEBYTECODE=1 python3 /jobs/overlay/fix184.py || echo "!!! PATCH FAILED: (184)"; fi
# local (185): cgroup2 root files are unlabeled on 3.10; system_server aborted on isolated process start under enforcing (overlay/fix185.py, overlay/fix185/)
if [[ ${PV%%.*} -ge 24 ]]; then PYTHONDONTWRITEBYTECODE=1 python3 /jobs/overlay/fix185.py || echo "!!! PATCH FAILED: (185)"; fi
# local (186): camera HAL torch could not reach the LED sysfs nodes under enforcing (overlay/fix186.py, overlay/fix186/)
if [[ ${PV%%.*} -ge 24 ]]; then PYTHONDONTWRITEBYTECODE=1 python3 /jobs/overlay/fix186.py || echo "!!! PATCH FAILED: (186)"; fi
# local (187): kernel loads firmware directly, avoids the ueventd firmware race (Wi-Fi/BT/camera at boot) (overlay/fix187.py)
if [[ ${PV%%.*} -ge 24 ]]; then PYTHONDONTWRITEBYTECODE=1 python3 /jobs/overlay/fix187.py || echo "!!! PATCH FAILED: (187)"; fi
# local (188): face detection: allocate the face module's internal frame buffers (they were flagged but never allocated, every frame dropped) (overlay/fix188.py)
if [[ ${PV%%.*} -ge 24 ]]; then PYTHONDONTWRITEBYTECODE=1 python3 /jobs/overlay/fix188.py || echo "!!! PATCH FAILED: (188)"; fi
# local (189): SELinux cleanup: last enforcing denials, f2fs_legacy as system property, vendor debug props removed (overlay/fix189.py, overlay/fix189/)
if [[ ${PV%%.*} -ge 24 ]]; then PYTHONDONTWRITEBYTECODE=1 python3 /jobs/overlay/fix189.py || echo "!!! PATCH FAILED: (189)"; fi
# local (190): FM radio: Qualcomm FM JNI backend, hw.fm.init triggers, FM tuner audio input (overlay/fix190.py)
if [[ ${PV%%.*} -ge 24 ]]; then PYTHONDONTWRITEBYTECODE=1 python3 /jobs/overlay/fix190.py || echo "!!! PATCH FAILED: (190)"; fi
# local (191): FM radio handshake via system_ext init (hw.fm.init -> vendor.hw.fm.init), run 31 denials (overlay/fix191.py)
if [[ ${PV%%.*} -ge 24 ]]; then PYTHONDONTWRITEBYTECODE=1 python3 /jobs/overlay/fix191.py || echo "!!! PATCH FAILED: (191)"; fi
# local (192): modem start: open-source libperipheral_client, pm-proxy as core service, no pm-service (overlay/fix192.py, overlay/fix192/)
if [[ ${PV%%.*} -ge 24 ]]; then PYTHONDONTWRITEBYTECODE=1 python3 /jobs/overlay/fix192.py || echo "!!! PATCH FAILED: (192)"; fi
# local (193): modem crash loop (fsg partition labeled for rmt_storage) and GPS configs (overlay/fix193.py, overlay/fix193/)
if [[ ${PV%%.*} -ge 24 ]]; then PYTHONDONTWRITEBYTECODE=1 python3 /jobs/overlay/fix193.py || echo "!!! PATCH FAILED: (193)"; fi
# local (195): mobile network: LineageOS IRadio 1.4 shim over rild (overlay/fix195.py, overlay/fix195/)
if [[ ${PV%%.*} -ge 24 ]]; then PYTHONDONTWRITEBYTECODE=1 python3 /jobs/overlay/fix195.py || echo "!!! PATCH FAILED: (195)"; fi
# local (196): mobile network: rild reads vendor.rild.libpath, not rild.libpath (overlay/fix196.py)
if [[ ${PV%%.*} -ge 24 ]]; then PYTHONDONTWRITEBYTECODE=1 python3 /jobs/overlay/fix196.py || echo "!!! PATCH FAILED: (196)"; fi
# local (197): mobile network: protobuf 3.0 (VNDK v28) for libsettings, which qcril needs (overlay/fix197.py, overlay/fix197/)
if [[ ${PV%%.*} -ge 24 ]]; then PYTHONDONTWRITEBYTECODE=1 python3 /jobs/overlay/fix197.py || echo "!!! PATCH FAILED: (197)"; fi
# local (198): mobile network: strndup16to8 shim for libril-qc-qmi-1 (overlay/fix198.py)
if [[ ${PV%%.*} -ge 24 ]]; then PYTHONDONTWRITEBYTECODE=1 python3 /jobs/overlay/fix198.py || echo "!!! PATCH FAILED: (198)"; fi
# local (199): mobile network: TARGET_LD_SHIM_LIBS is gone; patchelf libcutils_shim into libril-qc-qmi-1 (overlay/fix199.py)
if [[ ${PV%%.*} -ge 24 ]]; then PYTHONDONTWRITEBYTECODE=1 python3 /jobs/overlay/fix199.py || echo "!!! PATCH FAILED: (199)"; fi
# local (200): mobile network: IRadio 1.4 shim restarts when rild registers a slot again (overlay/fix200.py)
if [[ ${PV%%.*} -ge 24 ]]; then PYTHONDONTWRITEBYTECODE=1 python3 /jobs/overlay/fix200.py || echo "!!! PATCH FAILED: (200)"; fi
# local (201): SIM never activated: init_athene SetProperty() calls fail this early, multisim config missing (overlay/fix201.py)
if [[ ${PV%%.*} -ge 24 ]]; then PYTHONDONTWRITEBYTECODE=1 python3 /jobs/overlay/fix201.py || echo "!!! PATCH FAILED: (201)"; fi
# local (202): duplicate qcril per slot: rild may exec qmi_motext_hook (overlay/fix202.py, overlay/fix202/)
if [[ ${PV%%.*} -ge 24 ]]; then PYTHONDONTWRITEBYTECODE=1 python3 /jobs/overlay/fix202.py || echo "!!! PATCH FAILED: (202)"; fi
# local (203): launcher crash in recents: no F_SEAL_WRITE on bitmap blobs, read-only ashmem instead (overlay/fix203.py)
if [[ ${PV%%.*} -ge 24 ]]; then PYTHONDONTWRITEBYTECODE=1 python3 /jobs/overlay/fix203.py || echo "!!! PATCH FAILED: (203)"; fi
# local (204): Verizon DM Config Update app crashed every boot, not installed anymore (overlay/fix204.py)
if [[ ${PV%%.*} -ge 24 ]]; then PYTHONDONTWRITEBYTECODE=1 python3 /jobs/overlay/fix204.py || echo "!!! PATCH FAILED: (204)"; fi
# local (206): radio SELinux denials: vendor.ril.* props, net props, SAR sensor service, AtCmdFwd (overlay/fix206.py, overlay/fix206/)
if [[ ${PV%%.*} -ge 24 ]]; then PYTHONDONTWRITEBYTECODE=1 python3 /jobs/overlay/fix206.py || echo "!!! PATCH FAILED: (206)"; fi
# local (207): mm-pp-daemon back: IPowerManager shim for libmm-qdcm-diag, started again (overlay/fix207.py, overlay/fix207/)
if [[ ${PV%%.*} -ge 24 ]]; then PYTHONDONTWRITEBYTECODE=1 python3 /jobs/overlay/fix207.py || echo "!!! PATCH FAILED: (207)"; fi
# local (208): Digital TV (Brazil-only TV tuner app) not installed anymore, no tuner on the XT1622 (overlay/fix208.py)
if [[ ${PV%%.*} -ge 24 ]]; then PYTHONDONTWRITEBYTECODE=1 python3 /jobs/overlay/fix208.py || echo "!!! PATCH FAILED: (208)"; fi
# local (209): Motorola Settings plug-ins CoreSettingsExt/CarrierSettingsExt not installed anymore, their framework is missing (overlay/fix209.py)
if [[ ${PV%%.*} -ge 24 ]]; then PYTHONDONTWRITEBYTECODE=1 python3 /jobs/overlay/fix209.py || echo "!!! PATCH FAILED: (209)"; fi
# local (210): mm-pp-daemon may use /dev/ion (overlay/fix210.py, overlay/fix210/)
if [[ ${PV%%.*} -ge 24 ]]; then PYTHONDONTWRITEBYTECODE=1 python3 /jobs/overlay/fix210.py || echo "!!! PATCH FAILED: (210)"; fi
# local (171): torch strength slider: camera service + legacy provider pass a level to camera.athene (overlay/fix171.py; wrapper part in overlay/fix168/camera_wrapper.c)
if [[ ${PV%%.*} -ge 24 ]]; then PYTHONDONTWRITEBYTECODE=1 python3 /jobs/overlay/fix171.py || echo "!!! PATCH FAILED: (171)"; fi
# local (211): adb install again: SELinux denies the socket check of 179, assume AF_UNIX then (overlay/fix211.py)
if [[ ${PV%%.*} -ge 24 ]]; then PYTHONDONTWRITEBYTECODE=1 python3 /jobs/overlay/fix211.py || echo "!!! PATCH FAILED: (211)"; fi
# local (212): flash photos from Camera1 apps: create the slow JPEG stream before the pre-flash (overlay/fix212.py)
if [[ ${PV%%.*} -ge 24 ]]; then PYTHONDONTWRITEBYTECODE=1 python3 /jobs/overlay/fix212.py || echo "!!! PATCH FAILED: (212)"; fi
# local (213): Moto Camera as a privileged system app, patched from the stock APK (overlay/fix213.py); 229: panorama frames 1280x960
if [[ ${PV%%.*} -ge 24 ]]; then PYTHONDONTWRITEBYTECODE=1 python3 /jobs/overlay/fix213.py || echo "!!! PATCH FAILED: (213)"; fi
# local (214): chop-chop flashlight through CameraManager instead of the LED sysfs nodes (overlay/fix214.py)
if [[ ${PV%%.*} -ge 24 ]]; then PYTHONDONTWRITEBYTECODE=1 python3 /jobs/overlay/fix214.py || echo "!!! PATCH FAILED: (214)"; fi
# local (215): video recording hung at 0:00 (venus firmware load through ueventd timed out); kernel loads firmware via /lib/firmware (overlay/fix215.py, overlay/fix215/)
if [[ ${PV%%.*} -ge 24 ]]; then PYTHONDONTWRITEBYTECODE=1 python3 /jobs/overlay/fix215.py || echo "!!! PATCH FAILED: (215)"; fi
# local (216): sliders buzzed at every step (drag texture at full strength, vibrator without amplitude control) (overlay/fix216.py)
if [[ ${PV%%.*} -ge 24 ]]; then PYTHONDONTWRITEBYTECODE=1 python3 /jobs/overlay/fix216.py || echo "!!! PATCH FAILED: (216)"; fi
# local (218): Camera1 still captures go to the JPEG output only (preview/callback buffers of a still request never came back) (overlay/fix218.py)
if [[ ${PV%%.*} -ge 24 ]]; then PYTHONDONTWRITEBYTECODE=1 python3 /jobs/overlay/fix218.py || echo "!!! PATCH FAILED: (218)"; fi
# local (219): flash auto in the dark: takePicture() uses the torch when the AF run just needed it (overlay/fix219.py)
if [[ ${PV%%.*} -ge 24 ]]; then PYTHONDONTWRITEBYTECODE=1 python3 /jobs/overlay/fix219.py || echo "!!! PATCH FAILED: (219)"; fi
# local (220): front camera switch froze Moto Camera: Camera2Client surface ids were never initialized (overlay/fix220.py)
if [[ ${PV%%.*} -ge 24 ]]; then PYTHONDONTWRITEBYTECODE=1 python3 /jobs/overlay/fix220.py || echo "!!! PATCH FAILED: (220)"; fi
# local (221): Camera1 video sizes up to 1080p: hevc encoder cap disabled, msm8952 has no HEVC encoder (overlay/fix221.py)
if [[ ${PV%%.*} -ge 24 ]]; then PYTHONDONTWRITEBYTECODE=1 python3 /jobs/overlay/fix221.py || echo "!!! PATCH FAILED: (221)"; fi
# local (222): Camera1 manual focus (Qualcomm focus-mode manual, ratio position) and white balance presets with face detection on (overlay/fix222.py)
if [[ ${PV%%.*} -ge 24 ]]; then PYTHONDONTWRITEBYTECODE=1 python3 /jobs/overlay/fix222.py || echo "!!! PATCH FAILED: (222)"; fi
# local (223): stock Motorola camera sounds (shutter, focus, video start/stop) from the stock image, not in this repo (overlay/fix223.py)
if [[ ${PV%%.*} -ge 24 ]]; then PYTHONDONTWRITEBYTECODE=1 python3 /jobs/overlay/fix223.py || echo "!!! PATCH FAILED: (223)"; fi
# local (224): Moto Camera video pause/resume: its recording tone at the Android 8 path, camera service recording sounds left to it (overlay/fix224.py)
if [[ ${PV%%.*} -ge 24 ]]; then PYTHONDONTWRITEBYTECODE=1 python3 /jobs/overlay/fix224.py || echo "!!! PATCH FAILED: (224)"; fi
# local (225): Camera1 video sizes: no 4:3 sizes above 480p, so 1080p and 720p are 16:9 (overlay/fix225.py)
if [[ ${PV%%.*} -ge 24 ]]; then PYTHONDONTWRITEBYTECODE=1 python3 /jobs/overlay/fix225.py || echo "!!! PATCH FAILED: (225)"; fi
# local (227): Camera1 white balance presets: the default face-priority scene no longer counts as a chosen scene (overlay/fix227.py)
if [[ ${PV%%.*} -ge 24 ]]; then PYTHONDONTWRITEBYTECODE=1 python3 /jobs/overlay/fix227.py || echo "!!! PATCH FAILED: (227)"; fi
# local (228): Moto Camera panorama ends with the Motorola start tone instead of VideoStop.ogg (MediaActionSound, overlay/fix228.py)
if [[ ${PV%%.*} -ge 24 ]]; then PYTHONDONTWRITEBYTECODE=1 python3 /jobs/overlay/fix228.py || echo "!!! PATCH FAILED: (228)"; fi
# local (232): the zip shows the ROM version, build info and each install step in the recovery console (overlay/fix232/releasetools.py)
if [[ ${PV%%.*} -ge 24 ]]; then cp /jobs/overlay/fix232/releasetools.py device/motorola/athene/releasetools/releasetools.py || echo "!!! PATCH FAILED: (232)"; fi
# local (233): WebView on system instead of product, so the product partition has room for GApps (overlay/fix233.py)
if [[ ${PV%%.*} -ge 24 ]]; then PYTHONDONTWRITEBYTECODE=1 python3 /jobs/overlay/fix233.py || echo "!!! PATCH FAILED: (233)"; fi
# local (238): needed SELinux rules that sepolicy-legacy only gives debug builds (overlay/fix238.py, overlay/fix238/)
if [[ ${PV%%.*} -ge 24 ]]; then PYTHONDONTWRITEBYTECODE=1 python3 /jobs/overlay/fix238.py || echo "!!! PATCH FAILED: (238)"; fi
echo "local patches applied"
