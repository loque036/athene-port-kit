# Fix index

One commit per fix; `git log --grep='^fix N:'` shows the full description.

| # | Fix |
|---|---|
| 8 | prebuilt vendor apks/jars fail manifest_check uses-library ver... |
| 9 | duplicate sysprops (ro.secure, ro.adb.secure, persist.radio.vi... |
| 10 | Doze uses R.string.switch_bar_on/off, removed from SettingsLi... |
| 11 | libhdmi includes binder -> needs android-base headers |
| 12 | prebuilt framework jars have no manifest; manifest_check feed... |
| 14 | 3.10 kernel has no bpf() syscall -> bpfloader fails -> init r... |
| 15 | A12 audio.service only tries audio HAL 4.0-7.0; tree ships 2.... |
| 16 | SurfaceFlinger SkiaGL RenderEngine aborts on old Adreno 405 b... |
| 17 | debug boot logger (logcat -> /data/bootlog.txt), userdebug on... |
| 18 | bake the PC adb public key in (debuggable builds only) so adb... |
| 19 | adbd "offline" forever on 3.10: A12 adbd uses non-blocking Fu... |
| 20 | kernel = athene main + acroreiser backports (f_fs AIO, binder... |
| 21 | 3.10 has no cgroup2 -> per-app process groups (/sys/fs/cgroup... |
| 24 | BOARD_PLAT_{PUBLIC,PRIVATE}_SEPOLICY_DIR are obsolete in 13 -... |
| 25 | hardware/lineage/compat now ships android.hidl.base@1.0 / man... |
| 26 | LineageOS 20 dropped msm8952 from QCOM_BOARD_PLATFORMS -> the... |
| 27 | LineageOS 20 enforces that every PRODUCT_PACKAGES entry exist... |
| 28 | device/lineage/sepolicy/qcom renames hal_perf_default etc. to... |
| 29 | LineageOS 20 kernel.mk dropped TARGET_KERNEL_ADDITIONAL_CONFI... |
| 30 | clang-r450784d -Wenum-enum-conversion is an error in the 2016... |
| 31 | MotoActions/MotoSettings include the old SettingsLib/common.m... |
| 32 | Android 12+ manifest merger requires explicit android:exporte... |
| 33 | Android 13 removed FDE; libfs_mgr rejects "encryptable=<path>... |
| 35 | 20.0 (35) gpuservice BpfMap abort, (37) audio HAL threadpool... |
| 39 | A14 removed BOARD_BUILD_SYSTEM_ROOT_IMAGE -> boot via first-s... |
| 40 | A14 forces LOCAL_SDK_VERSION=system_current on vendor apps ->... |
| 41 | A14 always enforces VNDK link types; the 2016 msm8952 display... |
| 42 | A14 dropped HIDL health/usb/wifi/clearkey defaults + soft fla... |
| 43 | blob interface libs that LOS 21 also builds from source -> du... |
| 44 | legacy vndk-sp copy list: libbacktrace no longer has a device... |
| 45 | A14 libui/libhardware no longer re-export EGL/libhardware hea... |
| 46 | A14 removed <cutils/threads.h>; the GPS HAL only needs gettid... |
| 47 | superseded by (58) (it changed the apex allowed_deps list) |
| 48 | config.fs defines [AID_VENDOR_MOT_ESDFS] 3x; A14's fs_config_... |
| 49 | A14 system/sepolicy/public declares bt_device itself -> drop... |
| 50 | libhardware headers are no longer re-exported -> add libhardw... |
| 51 | A14 clang errors on calling unprototyped function pointers (a... |
| 52 | A14 String8 dropped .string() -> .c_str() in the msm8952 hwco... |
| 53 | utils/Log.h is no longer reachable through liblog for vendor... |
| 55 | ims-ext-common_system is a boot jar; A14's check_boot_jars wa... |
| 56 | A14 libvintf rejects HIDL <hal> entries without <fqname>/<int... |
| 57 | A14 needs a shipping FCM level (no matrices < 5 left) -> targ... |
| 59 | no system-as-root any more -> recovery.fstab must mount syste... |
| 60 | A14 EGL loader has no egl-dir fallback -> ro.hardware.egl=adr... |
| 63 | imsrcsd (IMS RCS blob) needs a HIDL symbol A14 removed -> cra... |
| 64 | fs_mgr formats /data as plain f2fs (3.10 driver) |
| 68 | no serial console - nothing listens on ttyHSL0 and printk at... |
| 71 | HIDL ABI shim (gBnConstructorMap) for the old interface blobs... |
| 72 | no dalvik heap profile was inherited -> ART default 16 MB gro... |
| 73 | A15 surfaceflinger pulls //<qcom ns>/display:display_intf_hea... |
| 75 | hardware/qcom-caf/common no longer sets MSM_VIDC_TARGET_LIST... |
| 76 | run from /src: replace the PRODUCT_COPY_FILES block that copi... |
| 77 | lineage_generator generated_kernel_includes runs in sbox, whi... |
| 78 | C++20 libc++ removed shared_ptr::unique() |
| 79 | Doze -> Android.bp using org.lineageos.settings.resources |
| 80 | legacy vendor sepolicy has no vendor_hal_soter attribute (no... |
| 81 | A15 gen_build_prop only accepts product-config keys as overri... |
| 82 | host_init_verifier rejects the C-style comment header in perf... |
| 83 | new clang -Werror on "using namespace std" before any std hea... |
| 84 | A15 defaults AB_OTA_UPDATER to true when unset; athene is non... |
| 85 | drop nano_recovery (nano + ncurses + terminfo) so the 22.2 re... |
| 86 | A15 fsck.f2fs "repairs" (= corrupts) the 3.10-kernel f2fs /da... |
| 89 | Android 16 dropped the HIDL vibrator 1.0 HAL -> LineageOS AID... |
| 90 | LineageOS 23 hardware/qcom-caf/common defines mkdir modules v... |
| 91 | LineageOS 23 build/make dropped the binary.mk hack that turne... |
| 92 | Lineage 23 generated_kernel_includes cmd dropped "mkdir -p $(... |
| 93 | four LineageOS 23 / Android 16 build breaks, run from /src |
| 94 | run from /src |
| 95 | Android 16 system.img overflows the 2.6 GB partition by ~13-2... |
| 96 | LOS 23 dropped BOARD_KERNEL_SEPARATED_DT (QCDT dt.img in the... |
| 97 | Android 16 bionic arc4random requires MADV_WIPEONFORK (Linux... |
| 98 | Android 16 sepolicy has allowxperm ... nlmsg rules (AVTAB_XPE... |
| 99 | A16 libprocessgroup aborts CgroupSetup on the first failing c... |
| 100 | A16 forces PRODUCT_FULL_TREBLE and linkerconfig dropped the... |
| 101 | A16 isolates the vendor linker namespace (full treble forced... |
| 102 | libdisplayconfig (libqdutils/Android.mk) was a system module... |
| 103 | A16 netbpfload made its minimum kernel version checks fatal... |
| 104 | A16 aconfig flag storage lives at the hard-coded /metadata/a... |
| 105 | A16 Fingerprint/FaceService.getDeclaredInstances() always ap... |
| 106 | A16 BpfMapRO's constructor aborts when the pinned map does n... |
| 107 | A16 isolated vendor namespace: Qualcomm blobs link system li... |
| 108 | A16 isolated vendor namespace vs pre-Treble Qualcomm/Motorol... |
| 109 | LOS 23 init takes the vendor init lib from soong_config libi... |
| 110 | athene is micro-USB: no /sys/class/typec -> example AIDL USB... |
| 111 | Android 17 (LOS 24) removed HIDL android.hardware.light@2.0... |
| 112 | Android 17 dropped framework compatibility matrices 5 and 6.... |
| 113 | LOS 24 builds kernels with clang only (GCC kernel path and a... |
| 114 | LOS 24 dropped doze_settings_help_title/_text from packages/... |
| 115 | LOS 24 qcom vendor_init.te sets vendor_ssr_prop, a type only... |
| 116 | LOS 24 QTI power HAL (PowerHintSession.cpp) includes the ven... |
| 117 | LOS 24 system.img tree 2520 MiB > 2479 MiB partition (run 5,... |
| 118 | LOS 24 target_files SYSTEM = 2485 MiB > 2479 MiB (run 6, 202... |
| 119 | Android 17 BPF on 3.10 (run 8 first boot hung in wait_for_pr... |
| 120 | Android 17 ueventd no longer reads /vendor/ueventd.rc |
| 121 | Android 17 libui requires gralloc 4 unless legacy_gralloc; a... |
| 122 | /dev/ion back into zygote's fd allowlist |
| 123 | install the display-config lib that fix 116 made the QTI pow... |
| 124 | real XT1622 system partition is 2560 MiB (blockdev + fastboo... |
| 125 | BPF ringbuf maps need kernel 5.8+; on 3.10 they are never cr... |
| 126 | port device/motorola/athene/MotoSettings to SettingsLib |
| 127 | display props |
| 128 | Wi-Fi chip mode id mismatch |
| 129 | wpa_supplicant is AIDL on A14+ and the framework starts it l... |
| 130 | Bluetooth HAL. The Motorola prebuilt android.hardware.blueto... |
| 131 | legacy HIDL constructor maps |
| 132 | Wi-Fi driver start in chip mode 3 |
| 133 | no GL driver preload in zygote |
| 134 | real-time budget for the cpu cgroups |
| 135 | netlink address messages without IFA_FLAGS (kernel < 3.14) |
| 136 | Bluetooth profile sysprops (A13+ bluetooth.profile.*.enabled) |
| 137 | Bluetooth OPP share/enable activities shipped enabled |
| 138 | Widevine HAL: protobuf-lite v29 and @1.2 manifest entry |
| 139 | system libhidltransport for Motorola camera libs |
| 140 | camera HAL: drop dead libcamerabgproc-jni NEEDED (needs system-only JNI libs) |
| 141 | drop drm@1.0-service (default instance not declared, crash loop) |
| 142 | MotoActions ported to SettingsLib; gestures screen back in Settings > System > Gestures |
| 143 | do not start mm-pp-daemon (cannot link on A17, crash loop) |
| 144 | hwui bitmap parcel blob: F_SEAL_WRITE fallback on pre-5.1 kernels (widget/notification image crashes) |
| 145 | darker Pixel-like notification shade in dark mode (palette colors, lighter notification card) |
| 146 | kernel: kernfs write errors no longer corrupt the file position (deep sleep: userspace-abort stuck) |
| 147 | bionic posix_spawn CLOEXEC_DEFAULT works without close_range (Wi-Fi hotspot turned itself off) |
| 148 | Bluetooth Audio HAL (AOSP software A2DP) and bluetooth audio module: headphone audio no longer stays on the speaker |
| 149 | camera: libfastcvopt and libmmcamera_imglib also in /system/lib, so the Motorola JustShoot camera libs load |
| 150 | GPS: loc_launcher started as root like the stock ROM (it drops to the gps user itself; it crash looped) |
| 151 | /system full: Updater (no OTA server for unofficial builds) and ImsServiceEntitlement (no IMS) left out, ~12 MB |
| 153 | camera: motcamera provider rc not installed (its restart loop killed the camera daemon every 5 s, SystemUI froze); AOSP provider: libhwbinder NEEDED dropped, 32-bit system camera.device@1.0 installed |
| 154 | no compass: android.hardware.sensor.compass marked unavailable (the XT1622 has no magnetometer; AOSP handheld_core_hardware.xml declares it) |
| 155 | battery current sign: own health HAL (AOSP example + sign flip); qpnp-fg reports discharge as positive, Android expects negative |
| 156 | WITHDRAWN 2026-11-26. Was: /system built for the resized partition (3392 MB, tools/repartition). The Motorola bootloader writes the stock partition table back on every boot, so the resize never survives a reboot |
| 157 | SELinux step 1: widevine, Moto sensors, fingerprint and Moto power services get their HAL domains instead of running as init (still permissive) |
| 158 | "Blur effects" switch in Moto Settings > Display (writes Settings.Global.DISABLE_WINDOW_BLURS, live) |
| 159 | /product on its own partition: the unused oem partition (p45, 656 MB, stock carrier customisation) gets product.img, mounted in first stage; frees 473 MB on /system |
| 160 | notification shade keeps its colors after screen off/on: ScrimState.UNLOCKED skipped the shade blur colors after display blanking (config_displayBlanksAfterDoze), leaving alpha 0 / black |
| 161 | deep Doze never started: no significant motion sensor, so DeviceIdleController had no motion sensor; config_autoPowerModeAnyMotionSensor = 30 (Motorola Motion Detect, wake-up) |
| 162 | XT1622 has no fingerprint sensor: init bind-mounts an unavailable-feature file over android.hardware.fingerprint.xml when ro.boot.hardware.sku=XT1622; other models keep it |
| 163 | Wi-Fi hotspot authentication error: Android 17 randomizes the hotspot MAC, prima keeps its fixed BSSID, clients drop EAPOL msg 1 from the random address; RRO WifiOverlayAthene sets config_wifi_ap_mac_randomization_supported=false (WIFI_HIDL_FEATURE_DISABLE_AP_MAC_RANDOMIZATION is no longer read) |
| 164 | kernel: USB mode switch from File transfer back to charging dropped adb until reboot: the backported f_fs AIO cancel hook did not drop the reference 3.10's kiocb_cancel() takes, so cancelled reads kept the endpoint file open and ep0 stayed EBUSY (local-patches/0011) |
| 165 | kernel: input_dev_release_keys() sent an empty SYN_REPORT to every key-capable input device on each resume, waking every evdev reader and taking its wakeup source (about 11,400 events per device in 2 h); now only sent when a key was released, as in newer kernels (local-patches/0012). Not the cause of the Doze drain seen then: that was the open wireless adb connection; without it 2 h of Doze used 0% |
| 166 | cameras work: the camera HAL needed ~Fence() (gone from libui) and its Fence code uses the Android 7 layout (no vtable); TARGET_LD_SHIM_LIBS no longer exists and the old shim was a system lib with an empty stub. New vendor libshims_camera (old-ABI Fence, tolerant pthread_mutex_destroy for libmmcamera2_isp_modules, which destroys a mutex twice and made the daemon abort) with the blobs' imports renamed in place (patchelf --rename-dynamic-symbols breaks blobs with Android packed relocations); system libshims_justshoot for sensorservice toString() in libjustshoot; camera provider declared hwbinder instead of passthrough in VINTF (overlay/fix166.py, overlay/fix166/) |
| 167 | video recording: (1) the camera provider crashed in pthread_key_clean_all when a capture session closed: libfastcvopt loads libadsprpc (through libfastcvadsp_stub), libadsprpc registers a pthread key destructor and is unloaded again after the JPEG session, so the exiting cam_data_proc thread jumped into unmapped code; libadsprpc is now NEEDED by camera.msm8952.so (overlay/fix167.py). (2) kernel: FUSE direct I/O could not pin VM_PFNMAP/VM_IO pages, so writing codec output (an ion mapping) to a /sdcard file failed with EFAULT; such writes are now copied into new pages (local-patches/0013) |
| 168 | flashlight: Motorola camera.msm8952.so is camera module API 2.3 without set_torch_mode, so the provider reported torch as unsupported (the camera service fallback that opened the camera with FLASH_MODE_TORCH is gone). New vendor HAL module camera.athene (ro.hardware.camera=athene) wraps it, reports API 2.4 and drives the qpnp flash LED (led:torch_0 current + led:switch to fire it; both now group camera). torch-light0 (msm camera-flash) only set the current and left the switch off, so the LED stayed dark; torch is off and reported not available while a camera is open (overlay/fix168.py, overlay/fix168/) |
| 169 | video playback: decoder output buffers failed to allocate (ION_IOC_ALLOC ENODEV, heap mask 0x100000): the msm8952 gralloc maps usage 0x00400000 (GRALLOC_USAGE_PRIVATE_CAMERA_HEAP) to the ION camera heap, which this kernel does not have, and that bit is BufferUsage::VIDEO_DECODER since Android 8. The camera heap selection is removed from libgralloc alloc_controller.cpp (overlay/fix169.py) |
| 170 | camera provider crash after every photo when the camera closed (SIGSEGV in pthread_key_clean_all, thread cam_data_proc): the JPEG encoder (libqomx_jpegenc -> libmmqjpeg_codec) loads /vendor/lib/libcrypto.so, which registers a pthread key destructor, and is unloaded when the photo session ends. libcrypto.so becomes NEEDED by camera.msm8952.so (patchelf), like libadsprpc in 167. Tested with a bind-mounted patched HAL: photo then close, no crash | overlay/fix170.py |
| 172 | mm-qcamera-daemon crash when switching camera modes (front photo -> video -> back video -> back photo): SIGSEGV in af_port_handle_set_parm_event (libmmcamera2_stats_modules) reading memory of an unloaded chromatix tuning library. Every mode loads its libchromatix_*.so and unloads the previous ones while autofocus keeps a pointer into them. All 63 chromatix libraries (3.3 MB) become NEEDED by the daemon (patchelf), like 167/170. Tested with a bind-mounted patched daemon: repeated mode and camera switches in Aperture and the ROM test app camera section, no crash in that path | overlay/fix172.py |
| 173 | front camera RAW crashed mm-qcamera-daemon (NULL read in mct_bus_handler_thread_run, libmmcamera2_mct), taking every open camera down: Motorola's HAL lists the RAW capability and RAW_SENSOR/RAW10/RAW16/RAW_OPAQUE streams for the ov5693 front sensor, which has no working RAW path (stock 8.1 used HAL1 and never offered RAW). The camera wrapper (168) now reports camera 1 without the RAW capability, RAW stream configurations, min frame/stall durations, RAW entries in availableFormats, and the RAW size lists (metadata cloned once and cached). Tested with a bind-mounted wrapper: dumpsys shows camera 1 with 5 capabilities and no RAW formats, camera 0 unchanged, front and back photos in Aperture without crash. | overlay/fix168/camera_wrapper.c |
| 174 | kernel: random UI freezes with adb still alive: with eMMC command queueing (CMDQ) on, a page-cache read could stay incomplete forever under memory pressure (98 pages locked, not uptodate, no holder, no mmc error). loop13 (the tzdata APEX) hung in __generic_file_splice_read/lock_page, and system_server's InputDispatcher reading tzdata hung behind it. Reproduced in about 25 min of camera use with memory pressure; with CMDQ off, 40 cycles (22 min) of the same load without a freeze. CMDQ is now off unless sdhci_msm.cmdq=1 is on the kernel command line (local-patches/0014) | kernel/local-patches/0014-local-mmc-sdhci-msm-leave-eMMC-command-queueing-off.patch |
| 175 | back camera video and RAW failed when the app switched sessions ("Error waiting for HAL to drain: Connection timed out", then camera device error): after stopRepeating, Motorola's QCamera3 HAL returns the metadata of the last preview request but keeps its preview buffer in the ISP until another request arrives, so Camera3-Device's 5 s waitUntilDrained times out. Apps that call abortCaptures first (Aperture) never hit it. The camera wrapper (168) now wraps the HAL3 device ops and callbacks, tracks the outstanding buffers of each request, and a watchdog thread calls the HAL's flush when buffers are outstanding, no new request came for 1 s, no result arrived for 1 s, and none of the pending requests has a JPEG/RAW output or an input buffer. Tested with a bind-mounted wrapper: ROM test app back camera video records 480p/720p/1080p (was a drain timeout), the RAW test reconfigures after a 1.4 s switch (was a timeout), "request(s) stuck ... flushing" in logcat at each switch | overlay/fix168/camera_wrapper.c |
| 176 | back camera RAW crashed mm-qcamera-daemon the same way as the front camera in 173: with preview + RAW16 4160x3120 the RDI path delivers two frames, the sensor stops sending start-of-frame, and after about 2.5 s the daemon forces a tombstone (NULL read in mct_bus_handler_thread_run), taking every open camera down. The camera wrapper (168) now removes RAW from every camera, not only camera 1. Both cameras stay at hardware level FULL (RAW is not required for it). Tested with a bind-mounted wrapper: dumpsys shows both cameras with 5 capabilities and no RAW, "camera 0: RAW removed" and "camera 1: RAW removed" in logcat | overlay/fix168/camera_wrapper.c |
| 177 | camcorder profiles asked for sizes the hardware can't do: media_profiles_vendor.xml (generic msm8952) lists 3840x2160 H.264 for "high", "2160p" and the timelapse variants, but the msm8952 encoder stops at 1920x1920 (MediaRecorder.prepare failed for QUALITY_HIGH/2160p), and 720x480 for 480p, which neither camera offers. 2160p profiles are dropped, "high"/"timelapsehigh" become 1920x1080, 480p becomes 640x480, and the h264 VideoEncoderCap ends at 1920x1088. Tested with a bind-mounted file | overlay/fix177.py |
| 178 | mm-qcamera-daemon SIGSEGV in af_port_handle_set_parm_event (libmmcamera2_stats_modules.so) when a camera session started, reading <page>+4 of an unmapped page: the function mallocs an 8.9 KB AF thread message, queues it with q3a_af_thread_en_q_msg and only then reads msg->type to decide whether to free it itself (synchronous messages). The AF thread frees async messages, sometimes before that read; Android 7's allocator kept the block mapped, Android 17's unmaps it. Byte patch: msg->type is read into r5 before queueing (same 22 bytes, bl re-encoded); the only such site among the 27 calls. The 12-02 crash first blamed on unloaded tuning libraries (172) had this signature too. Tested with a bind-mounted library | overlay/fix178.py |
| 179 | streamed `adb install` failed with "splice failed: EINVAL" (only `--no-streaming` worked): PackageInstallerSession copies the abb socket into the APK with FileUtils.copy, which for sockets splices socket -> pipe -> file without a fallback. Splicing from an AF_UNIX stream socket needs unix_stream_splice_read (Linux 4.2); the 3.10 kernel returns EINVAL. FileUtils.copy now uses its userspace copy when the input is an AF_UNIX socket (SO_DOMAIN); TCP sockets, pipes and files keep the kernel paths. Framework patch, tested in the build | overlay/fix179.py |
| 180 | the debug boot logger from 19.1 (17) still ran on every boot: logcat -b all to /data/bootlog.txt (3 x 8 MB rotating), constant flash writes and CPU for nothing. It now starts only when persist.athene.bootlog=1 (and stops with 0), so it stays available for boot and hang debugging | overlay/vendor/athene-local/bootlog/bootlog.rc |
| 181 | the kernel was built without CONFIG_AUDIT, so it never reported SELinux denials: a permissive capture showed only 14 (all from servicemanager, which logs by itself) while a confined domain could open an unlabeled device node without a trace. With CONFIG_AUDIT=y the same boot plus Wi-Fi, Bluetooth and screen use shows 223 distinct denials in about 40 domains (mostly unlabeled vendor files, 42 /dev nodes labeled `device`, generic sysfs and properties). Needed before any enforcing work; tested with fastboot boot | overlay/athene_bpf.config (kernel config), prebuilt kernel |
| 182 | SELinux step 2: most of the 223 denials from 181 came from missing labels, because the device had no policy of its own and /vendor is /system/vendor (no vendor partition), so plat and sepolicy-legacy rules for /vendor, /odm and /devices/platform/soc never matched. New policy dir device/.../sepolicy/athene-local: labels for /dev/ion (gralloc on 3.10 still uses ion, and Android 17 dropped every plat ion_device rule), the sensor hub and ALS/proximity nodes, same-process HAL libs, /system/vendor/odm configs, 3.10 sysfs paths under /devices/soc.0 (LEDs, battery, devfreq), Motorola and QTI hwservices, and about 80 vendor props that were default_prop (now vendor_athene_prop); own domains for motosh and the Motorola display panel HAL; the remaining allow rules. The modem partition (stock ext4 xattrs, unlabeled) is mounted with context=firmware_file. Still permissive; step 3 covers the rest and enforcing. Policy compiles (selinux_policy) | overlay/fix182.py, overlay/fix182/ |
| 183 | SELinux step 3: run 25 (with 182) still logged 64 denials. Vendor policy (athene-local3): ion for the camera HAL, default_prop reads by old blobs probing unset properties, labels for the kcal color calibration node, GPU bandwidth devfreq, HMP scheduler and printk tunables written by init.qcom*.rc, the Widevine L3 store (/data/vendor/mediadrm, relabeled on post-fs-data) and the Moto audio extension HAL; wpa_supplicant setuid/setgid; vendor_init property sets. New system_ext private dir (athene-local-private) for platform-side domains: a domain for Moto's QTI perfservice blob in /system/bin (ran in init's domain), qtelephony and dataservice_app lookups, storaged eMMC stats, and the 3.10 bpf fs / cgroup2 objects that get no per-path labels. Still permissive; policy compiles | overlay/fix183.py, overlay/fix183/ |
| 184 | SELinux enforcing: the kernel command line no longer sets androidboot.selinux=permissive, so the phone boots enforcing. Before that, run 26 was switched to enforcing at runtime (setenforce 1) and used for photo and video, Wi-Fi off/on, Bluetooth off/on, screen off/on and all 22 sensors with no failures; the only new denials were the camera HAL looking up the graphics allocator and probing debug properties, and the legacy Wi-Fi HAL writing TCP tunables in /proc/net, now allowed (athene-local4). Fallback: tools/pc/boot-permissive.sh appends androidboot.selinux=permissive to a copy of boot.img (cmdline field only), then fastboot flash boot. Policy compiles | overlay/fix184.py, overlay/fix184/, tools/pc/boot-permissive.sh |
| 185 | under enforcing (184), the system restarted (soft reboot) when an app started an isolated process such as the WebView sandbox: system_server aborted with "Unable to create process group for ... (uid: 99000), errno: -13". The 3.10 cgroup2 backport creates the root cgroup.procs at mount time, before the policy loads, so the kernel checks writes to it against `unlabeled` (ls -Z still shows cgroup_v2); zygote was allowed in 183, system_server writes it for isolated processes. Now allowed for system_server, webview_zygote and app_zygote (system_ext private policy). Found by the ROM test app's System / ROM sanity section on run 27 | overlay/fix185.py, overlay/fix185/ |
| 186 | under enforcing (184), the flashlight did not work: the camera provider's torch code writes /sys/class/leds/led:torch_0/brightness itself, but hal_camera_default could not search the LED dirs (sysfs_leds, labeled in 182), so CameraService answered 'Camera "0" has no flashlight' (quick settings tile and apps). The camera HAL may now read and write the LED nodes. Found by the ROM test app's camera torch test on run 27 | overlay/fix186.py, overlay/fix186/ |
| 187 | some boots ended with Wi-Fi off, Bluetooth restarting in a loop and 0 cameras (seen on run 28, and in the logs of runs 8, 18 and k181): ueventd lost one Wi-Fi/Bluetooth chip firmware blob ("couldn't open firmware loading fd for wcnss.b04"), the kernel waited 60 s for it, ueventd handled no other device events meanwhile (camera sensors not found), and the chip watchdog then reset. The kernel command line now has firmware_class.path=/vendor/firmware_mnt/image, so the kernel reads the WCNSS firmware straight from the modem partition (policy already allows it); other blobs still fall back to ueventd. Tested with a one-shot boot: no wcnss blob went through ueventd, boot 73 s. | overlay/fix187.py |
| 188 | face detection never found a face on either camera (ROM test app: "HAL advertises it but reports no faces"): the face module in libmmcamera2_imglib_modules.so dropped every preview frame with "Can not process no memory". Its stream setup (map_streams/config_streams) marks the 1920x1080 preview as "copy into internal buffers", but map_buffers only allocates those buffers when scaling, stride or format conversion is needed or when the face engine says it wants them; the software engine (faceproc_comp, libmmcamera_imglib.so) does not know that query and returns -4, so no buffer was allocated and each frame failed the size check against an empty buffer. Found with the camera debug logs (persist.camera.imglib.logs) and Ghidra | byte patch in module_faceproc_client_map_buffers: on that error, use (and allocate) the internal buffers; also skip a debug-log-only branch that would clear the flag again (2 bytes, overlay/fix188.py) |
| 189 | SELinux denials left on the enforcing boot (run 30): tftp_server (rfs_access) could not look up /mnt/vendor; the Wi-Fi HAL and vendor_init could not look up the firmware dir; the Qualcomm power-off alarm and telephony apps (uid system) could not reach /data/user/0, which has per-user MLS categories; the power HAL logged a lookup of a display service this phone does not have. Init also refused vendor properties: ro.fs_mgr.f2fs_legacy (fix 64, so a /data format would have used f2fs features the 3.10 kernel cannot mount), a debug block (ro.secure=0, ro.debuggable=1, ro.adb.secure=0, persist.sys.usb.config), persist.sys.cnd.iwlan, the coresight debug config and the adb nonblocking_ffs setprops | rules for rfs_access, hal_wifi_default and vendor_init; poweroffalarm_app and qtelephony are mlstrustedsubject like AOSP system_app; dontaudit for the display service lookup; ro.fs_mgr.f2fs_legacy moved to system properties; the refused vendor properties and setprops removed (they never took effect under enforcing) (overlay/fix189.py, overlay/fix189/) |
| 190 | FM radio never started: the FMRadio app JNI (libfmjni) was built with its MediaTek backend and opened /dev/fm, which does not exist (chip 0x0); and the audio policy never made the FM tuner input available ("getInputForAttr could not find device ... FM_TUNER"): at start it test-opens each input port with one device, and the "primary input" port also listed Telephony Rx, which the HAL refuses outside a call, so the whole port was dropped | Qualcomm backend selected (soong libfmjni vendor qcom, no_fm_firmware: the Pronto chip needs no fm_qsoc_patches); hw.fm.init, the property the backend sets, labelled fm_prop (the init trigger is 191); Telephony Rx removed from the primary input route (it keeps voice_rx) (overlay/fix190.py) |
| 191 | FM radio still did not power up on run 31 (iris_radio "Error while enabling RECV FM -19"): init refuses property triggers on non-vendor properties in /vendor init files ("unexported property trigger found: hw.fm.init"), so the trigger from 190 never ran and the chip FM channel stayed closed. Run 31 enforcing boot also denied vendor_init reading the ADSP firmware (the boot_adsp write loads it in the writer context) and the Qualcomm power-off alarm app reading zygote_config_prop | system_ext init file forwards hw.fm.init to vendor.hw.fm.init, whose existing triggers write fmsmd_set; the 190 triggers removed from init.qcom.rc; vendor_init may read firmware_file files; poweroffalarm_app may read zygote_config_prop (overlay/fix191.py, overlay/fix191/) |
| 192 | Modem never started (baseband and IMEI empty, no GPS): nothing voted for it. pm-proxy was only started by a trigger on init.svc.per_mgr (the service is vendor.per_mgr, and init refuses that trigger in vendor files), and started by hand it aborted ("stack corruption detected" in BpPeripheralManager::registar): the stock libperipheral_client allocates android::Parcel on its stack at the 2016 size, and the Android 17 Parcel is larger. rild (libril-qc-qmi-1) and GPS (liblbs_core) use the same library | open-source libperipheral_client with the same C API and no binder: a vote is an open fd on /dev/subsys_<peripheral>, so the kernel loads the modem firmware and boots it; the client gets EVENT_PERIPH_IS_ONLINE once the open returns. pm-service (binder server) is no longer installed, pm-proxy runs as a normal core service; hal_gnss_qti and location may open the subsystem device (overlay/fix192.py, overlay/fix192/) |
| 193 | With 192 the modem booted but crashed ~200 ms later and restarted in a loop ("fs_device_efs_rmts.c: Invalid shared ram address from Apps"): rmt_storage seeds the modem EFS from Motorola's carrier images on the fsg partition (/vendor/fsg/0.img.gz), which is ext4 without SELinux labels, so reading it was denied (unlabeled) and the modem's open request failed. GPS also ran without its main config: libgps.utils reads /vendor/etc/gps.conf, flp.conf and sap.conf, but device.mk only installed izat.conf, lowi.conf and xtwifi.conf | fsg mounted with context=u:object_r:fsg_file:s0 (like the modem partition) and rmt_storage may read fsg_file; gps.conf, flp.conf and sap.conf installed from the device tree (overlay/fix193.py, overlay/fix193/) |
| 194 | Run 34: /vendor/fsg was not mounted at all, so the modem still crashed in a loop: init's context= mount was refused (avc relabelfrom on fsg_file:filesystem), because fsg_file is a file type and AOSP lets init relabel only fs_type filesystems. rmt_storage property lookups (default_prop, radio_control_prop) were also denied | init may mount and relabel fsg_file filesystems, fsg_file may associate with itself; rmt_storage may read default_prop and radio_control_prop (overlay/fix193/athene_rmt.te, installed by fix193.py) |
| 195 | Mobile network: no SIM, baseband version or IMEI although the modem runs. rild is AOSP's open-source rild + libril over Qualcomm's legacy RIL (libril-qc-qmi-1), and libril implements only IRadio 1.1; Android 17 telephony needs IRadio >= 1.4 or the AIDL radio HALs ("IRadio <1.4 is no longer supported", radio proxy disabled for slot1) | LineageOS IRadio 1.4 shim (android.hardware.radio@1.4-service.legacy): takes IRadio/slotN from rild, registers itself as IRadio 1.4 under the same names and converts the old responses and indications; device manifest declares IRadio 1.4 (ISap stays 1.1); the shim (hal_radio_default) is also a telephony HAL client so it can call rild and receive its callbacks (overlay/fix195.py, overlay/fix195/) |
| 196 | Mobile network (run 36): rild never loaded the Qualcomm RIL ("RIL_Init starting sleep loop"), so no IRadio was registered; the IRadio 1.4 shim (195) and com.android.phone waited for it and the phone process was killed as an ANR every ~10 s. AOSP rild is built with PRODUCT_COMPATIBLE_PROPERTY and reads vendor.rild.libpath, the device still set the old rild.libpath | vendor_prop.mk sets vendor.rild.libpath=/vendor/lib64/libril-qc-qmi-1.so; the old libargs ("-d[SPACE]/dev/smd0", only used by the reference RIL) is dropped (overlay/fix196.py) |
| 197 | Mobile network (run 37): with 196 rild loads libril-qc-qmi-1, but the dlopen fails: libsettings.so (Qualcomm, linked by qcril) needs libprotobuf-cpp-full.so. It was built against protobuf 3.0; the vendor protobuf 3.9.1 (v29, fix 76) lacks 17 of the 60 protobuf symbols it imports. vendor_init was also denied setting vendor.rild.libpath | AOSP's Android 9 VNDK protobuf (prebuilts/vndk/v28, all 60 symbols) installed on vendor as libprotobuf-cpp-full-v28.so (SONAME renamed, no clash with v29); libsettings patched to need it (patchelf); vendor_init may set vendor_rild_libpath_prop. Source path: VNDK28 (default: the LineageOS 18.1 tree) (overlay/fix197.py, overlay/fix197/) |
| 198 | Mobile network (run 38): protobuf resolves (197), but the Qualcomm RIL still fails to load: "cannot locate symbol strndup16to8 referenced by libril-qc-qmi-1.so" (removed from libcutils). A full symbol check of libril-qc-qmi-1 and all its dependencies against the vendor image and the phone's LLNDK libs found no other missing symbol | LineageOS libcutils_shim (hardware/lineage/compat) installed on vendor and shimmed into libril-qc-qmi-1 with TARGET_LD_SHIM_LIBS (overlay/fix198.py) |
| 199 | Mobile network (run 39): fix 198 had no effect, strndup16to8 still missing. TARGET_LD_SHIM_LIBS is not implemented in LineageOS 24 (no linker or build support in the tree), so the list does nothing; the old IMS and camera entries in it are dead too | libcutils_shim.so added to the NEEDED list of libril-qc-qmi-1.so with patchelf (the blob_fixup way); fix 198 still installs the shim library (overlay/fix199.py) |
| 200 | Mobile network (run 40): the Qualcomm RIL now loads and the IRadio 1.4 shim registers ("Radio HAL service ready"), but ~1 s later each rild forks a qcril child that registers IRadio 1.1 slotN again; hwservicemanager then drops the shim's 1.4 instance, so com.android.phone waits for radio@1.4::IRadio/slot1 and is killed as an ANR every ~10 s. The shim only reacted to rild dying | The shim (hardware/lineage/interfaces/radio/1.4/legacy/service.cpp) listens for IRadio registrations once it is ready and exits when a remote (rild) instance registers a slot again; init restarts it and it wraps the current rild instance (overlay/fix200.py) |
