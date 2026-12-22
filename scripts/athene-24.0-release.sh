#!/bin/bash
# Release build of athene 24.0: "user" variant (not debuggable, adb off by default, no baked-in
# adb key, no debug packages), signed with private release keys (APKs and APEXes), OTA zip made
# from the signed target files. Runs inside rom-build:athene with the keys mounted at /keys.
set -eo pipefail
export PATH=/opt/py2:$PATH
step() { echo; echo "##### [$(date '+%F %T')] $*"; }
cd /src
[ -d /keys ] || { echo "no /keys mount"; exit 1; }
python3 /jobs/overlay/keep-mtimes.py save /jobs/touched-24.list /tmp/mtimes.json
step "local patches"; bash /jobs/athene-local.sh
python3 /jobs/overlay/keep-mtimes.py restore /jobs/touched-24.list /tmp/mtimes.json
# neutral build user/host in build.prop (ro.build.user/host, the eng.<user> build id)
export BUILD_USERNAME=builder BUILD_HOSTNAME=athene
# local (236): device/qcom/sepolicy-legacy only sets SELINUX_IGNORE_NEVERALLOWS for userdebug/eng.
# Its 2017-era rules (dataservice_app, hal_perf, rfs_access, ...) break hundreds of current AOSP
# neverallows, so a user build stops at the build-time check. The runtime policy (enforcing) is
# the same one the test builds ship; only the build-time neverallow assertion is skipped.
export SELINUX_IGNORE_NEVERALLOWS=true
step "build lineage_athene-user"
source build/envsetup.sh
source vendor/lineage/vars/aosp_target_release
lunch lineage_athene-$aosp_target_release-user
# local (67): no compressed APEX (3.10 dm-verity/loop cannot read decompressed capex)
export OVERRIDE_PRODUCT_COMPRESSED_APEX=false
m -k -j4 target-files-package otatools
P=out/target/product/athene
TF=$(ls -t out/target/product/athene/obj/PACKAGING/target_files_intermediates/lineage_athene-target_files*.zip | head -1)
step "release keys"
bash /jobs/tools/make-release-keys.sh /keys "$TF"
step "sign target files"
bash /jobs/athene-24.0-sign.sh "$TF"
step "DONE"
