# local (185): SELinux enforcing: system_server (and webview_zygote, app_zygote) may write the
# unlabeled cgroup2 root files on the 3.10 kernel; without it, starting an isolated process
# (WebView sandbox) made system_server abort under enforcing. Copies overlay/fix185/ into the
# system_ext private policy dir (sepolicy/athene-local-private, from 183). Run from /src.
import os
import shutil

TAG = "185"
P = "device/motorola/athene/sepolicy/athene-local-private"
if not os.path.isdir(P):
    raise SystemExit("!!! PATCH FAILED: (%s) %s missing (183 not applied?)" % (TAG, P))
shutil.copy("/jobs/overlay/fix185/athene_cgroup.te", P + "/athene_cgroup.te")
print("(%s): policy copied" % TAG)
