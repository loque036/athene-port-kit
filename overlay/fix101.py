# local (101): A16 isolates the vendor linker namespace (full treble forced, no legacy linkerconfig; fix 100 legacy
# config was withdrawn: keystore2/keymaster hang). hwcomposer.msm8952 linked libmedia.so (system) only for
# IMediaDeathNotifier -> dlopen fails in the vendor namespace -> no HWC -> surfaceflinger restart loop
# (logcat after fix 99, 2026-11-18). Drop the media player death subscription (only resets secure mode when
# mediaserver dies during DRM playback) and the libmedia dependency. Run from /src.

def patch(path, old, new, tag):
    s = open(path).read()
    if tag in s:
        print("(%s): already" % tag); return
    if s.count(old) != 1:
        print("!!! PATCH FAILED: (%s) %s, matches=%d" % (tag, path, s.count(old))); return
    open(path, "w").write(s.replace(old, new, 1))
    print("(%s): ok" % tag)

D = "hardware/qcom-caf/msm8952/display/libhwcomposer/"
mk = D + "Android.mk"
s = open(mk).read()
# libmedia re-exported libui (ui/Region.h in hwc_dump_layers.h) -> link libui (vendor_available) directly (101f)
if "libbinder libui libdisplayconfig" in s:
    print("(local (101a/f)): already")
elif s.count("libbinder libmedia libdisplayconfig") == 1 or s.count("libbinder libdisplayconfig") == 1:
    s = s.replace("libbinder libmedia libdisplayconfig", "libbinder libdisplayconfig", 1)
    open(mk, "w").write(s.replace("libbinder libdisplayconfig", "libbinder libui libdisplayconfig", 1))
    print("(local (101a/f)): ok")
else:
    print("!!! PATCH FAILED: (101a/f) %s" % mk)
patch(D + "hwc_qclient.h",
      "#include <media/IMediaDeathNotifier.h>\n",
      "// local (101b): no libmedia in the vendor namespace\n",
      "local (101b)")
patch(D + "hwc_qclient.h",
      "    class MPDeathNotifier : public android::IMediaDeathNotifier {\n",
      "    class MPDeathNotifier : public android::RefBase {  // local (101c)\n",
      "local (101c)")
patch(D + "hwc_qclient.h",
      "    const android::sp<android::IMediaDeathNotifier> mMPDeathNotifier;\n",
      "    const android::sp<MPDeathNotifier> mMPDeathNotifier;  // local (101d)\n",
      "local (101d)")
patch(D + "hwc_qclient.cpp",
      "    IMediaDeathNotifier::getMediaPlayerService();\n",
      "    // local (101e): IMediaDeathNotifier::getMediaPlayerService() needs libmedia (system only)\n",
      "local (101e)")

# g) FALLTHROUGH_INTENDED came from android-base/macros.h via IMediaDeathNotifier.h -> use C++17 [[fallthrough]]
q = D + "hwc_qclient.cpp"
t = open(q).read()
if "FALLTHROUGH_INTENDED" in t:
    open(q, "w").write(t.replace("FALLTHROUGH_INTENDED;", "[[fallthrough]];  // local (101g)"))
    print("(local (101g)): ok")
else:
    print("(local (101g)): already")
