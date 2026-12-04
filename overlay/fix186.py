# local (186): SELinux enforcing: the camera HAL may use the LED sysfs nodes (torch). Copies
# overlay/fix186/athene_torch.te into the vendor policy dir from 184 (sepolicy/athene-local4).
# Run from /src, after fix184.py.
import os
import shutil

TAG = "186"
P = "device/motorola/athene/sepolicy/athene-local4"
if not os.path.isdir(P):
    raise SystemExit("!!! PATCH FAILED: (%s) %s missing (184 not applied?)" % (TAG, P))
shutil.copy("/jobs/overlay/fix186/athene_torch.te", P + "/athene_torch.te")
print("(%s): policy copied" % TAG)
