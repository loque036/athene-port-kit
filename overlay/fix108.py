#!/usr/bin/env python3
# local (108): A16 isolated vendor namespace vs pre-Treble Qualcomm/Motorola blobs (idempotent). Run from /src.
#  a) .vendor variants of vendor_available libs (HIDL interfaces etc) -> device.mk PRODUCT_PACKAGES
#  b) system-only libs (Motorola camera blobs in /system/lib, libpowermanager, libandroid, libstdc++) ->
#     system linker.config provideLibs (PRODUCT_EXTRA_STUB_LIBRARIES) + vendor/etc/linker.config.pb requireLibs
#     (no vendor image -> Makefile never generates it; prebuilt pb from /jobs/overlay copied in)
#  c) tombstoned: 3.10 f2fs has no O_TMPFILE (EOPNOTSUPP -> PLOG(FATAL) loop) -> named temp file + renameat
#  d) drop NFC + compass feature xmls (XT1622 has neither)
import os, shutil, sys
NL = chr(10); BS = chr(92)
done = []

def edit(path, old, new, tag):
    s = open(path).read()
    if tag in s:
        done.append(path + ": already"); return
    if s.count(old) != 1:
        sys.exit("fix108: anchor count %d in %s" % (s.count(old), path))
    open(path, "w").write(s.replace(old, new)); done.append(path + ": patched")

# a + b
mk = "device/motorola/athene/device.mk"
s = open(mk).read()
if "# local (108)" not in s:
    s = s.rstrip(NL) + NL + NL + NL.join([
        "# local (108): vendor variants of vendor_available libs used by Qualcomm/Motorola blobs (A16 isolated vendor ns)",
        "PRODUCT_PACKAGES += android.hidl.base@1.0.vendor android.hidl.manager@1.0.vendor android.system.net.netd@1.0.vendor android.system.net.netd@1.1.vendor android.hardware.drm@1.1.vendor android.hardware.drm@1.2.vendor android.hardware.radio.config@1.0.vendor android.frameworks.sensorservice@1.0.vendor android.hardware.media.omx@1.0.vendor vendor.qti.hardware.perf@1.0.vendor android.hardware.broadcastradio@1.1.vendor libion.vendor libsysutils.vendor libxml2.vendor libprotobuf-cpp-lite.vendor libprotobuf-cpp-full.vendor libcurl.vendor",
        "# local (108): system-only libs the vendor namespace may link to (system provideLibs + vendor linker.config requireLibs)",
        "PRODUCT_EXTRA_STUB_LIBRARIES += libpowermanager libcamerabgprocservice libjustshoot libmot_lux_standardization libmot_sensorlistener lib_mottof libmotimager_utils libmbs libstdc++",
        "PRODUCT_COPY_FILES += device/motorola/athene/configs/local-vendor-linker.config.pb:$(TARGET_COPY_OUT_VENDOR)/etc/linker.config.pb",
    ]) + NL
    open(mk, "w").write(s); done.append(mk + ": appended")
else:
    done.append(mk + ": already")
os.makedirs("device/motorola/athene/configs", exist_ok=True)
shutil.copyfile("/jobs/overlay/local-vendor-linker.config.pb", "device/motorola/athene/configs/local-vendor-linker.config.pb")

# d
lines = open(mk).read().split(NL)
out = []; dropped = 0
for ln in lines:
    t = ln.strip()
    if t.startswith("frameworks/native/data/etc/") and (".nfc" in t or "nfc_extras" in t or "sensor.compass.xml" in t):
        dropped += 1
        if not t.endswith(BS) and out and out[-1].rstrip().endswith(BS):
            out[-1] = out[-1].rstrip()[:-1].rstrip()
        continue
    out.append(ln)
open(mk, "w").write(NL.join(out)); done.append(mk + ": dropped %d nfc/compass xml lines" % dropped)

# c
tc = "system/core/debuggerd/tombstoned/tombstoned.cpp"
edit(tc,
  "    result.fd.reset(openat(dir_fd_, \".\", O_WRONLY | O_APPEND | O_TMPFILE | O_CLOEXEC, 0660));" + NL + "    if (result.fd == -1) {",
  "    result.fd.reset(openat(dir_fd_, \".\", O_WRONLY | O_APPEND | O_TMPFILE | O_CLOEXEC, 0660));" + NL +
  "    if (result.fd == -1 && (errno == EOPNOTSUPP || errno == EISDIR || errno == EINVAL)) {" + NL +
  "      // local (108): kernel 3.10 f2fs has no O_TMPFILE -> named temp file, renamed into place on commit" + NL +
  "      static unsigned tmp_seq = 0;" + NL +
  "      std::string tmp_name = StringPrintf(\".tmp_tombstone_%d_%u\", getpid(), tmp_seq++);" + NL +
  "      result.fd.reset(openat(dir_fd_, tmp_name.c_str(), O_WRONLY | O_APPEND | O_CREAT | O_EXCL | O_CLOEXEC, 0660));" + NL +
  "    }" + NL + "    if (result.fd == -1) {",
  "local (108): kernel 3.10 f2fs")
edit(tc,
  "  rc = linkat(AT_FDCWD, fd_path.c_str(), dirfd.get(), path.c_str(), AT_SYMLINK_FOLLOW);",
  "  {  // local (108b): named temp file (no O_TMPFILE) -> rename instead of linkat" + NL +
  "    char tgt[4096];" + NL +
  "    ssize_t tl = readlink(fd_path.c_str(), tgt, sizeof(tgt) - 1);" + NL +
  "    if (tl > 0) {" + NL +
  "      tgt[tl] = 0;" + NL +
  "      std::string t(tgt);" + NL +
  "      if (t.find(\"/.tmp_tombstone_\") != std::string::npos && t.find(\" (deleted)\") == std::string::npos) {" + NL +
  "        if (renameat(AT_FDCWD, t.c_str(), dirfd.get(), path.c_str()) != 0) {" + NL +
  "          PLOG(ERROR) << \"failed to rename tombstone to \" << path;" + NL +
  "          return false;" + NL +
  "        }" + NL +
  "        return true;" + NL +
  "      }" + NL +
  "    }" + NL +
  "  }" + NL +
  "  rc = linkat(AT_FDCWD, fd_path.c_str(), dirfd.get(), path.c_str(), AT_SYMLINK_FOLLOW);",
  "local (108b)")
print("fix108:", NL.join(done))
