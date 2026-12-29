#!/bin/bash
# Sync the CyanogenMod 11 (Android 4.4 KitKat) tree for the athene KitKat port.
# Runs in the rom-build:athene container (modern repo + python3); the build itself uses an
# Ubuntu 14.04 image (Java 7, python 2) because KitKat does not build on current hosts.
# Tree: /src (the host's /hdd/athene/cm-11.0). Shallow: history is not needed for the port.
set -uo pipefail
step() { echo "##### [$(date -u '+%F %T')] $*"; }
cd /src || exit 1
git config --global user.name "athene builder"
git config --global user.email "builder@localhost"
git config --global color.ui false
step "repo init cm-11.0"
repo init -u https://github.com/LineageOS/android.git -b cm-11.0 --depth=1 --no-clone-bundle </dev/null || exit 1
step "repo sync"
for i in 1 2 3; do
  repo sync -c -j8 --no-tags --no-clone-bundle --force-sync --fail-fast && break
  step "sync attempt $i failed, retrying"
done
step "projects: $(repo list | wc -l)"
# display HAL that CM 11 used for the MSM8939 (same GPU and display pipes as the MSM8952)
X=hardware/qcom/display-caf-new; rm -rf $X
git clone -q -b cm-11.0 https://github.com/LineageOS/android_hardware_qcom_display-caf-new "$X" && git -C "$X" checkout -q 99b51dd || exit 1
# FM radio: app, helper library and Java library; not in the CM 11 manifest
X=hardware/qcom/fm; rm -rf $X
git clone -q -b cm-11.0 https://github.com/LineageOS/android_hardware_qcom_fm "$X" && git -C "$X" checkout -q 5b44962 || exit 1
# our changes to the platform: patches/<project with _ for />/NNNN-*.patch, mounted at /patches
for d in /patches/*/; do
  [ -d "$d" ] || continue
  p=$(basename "$d"); p=${p//_/\/}
  for f in "$d"*.patch; do step "patch $p: $(basename "$f")"; git -C "$p" apply "$f" || exit 1; done
done
du -sh /src
step "DONE"
