#!/bin/bash
# Quick target: rebuild precompiled_sepolicy only (fix 98/99 test). Runs inside rom-build:athene.
set -eo pipefail
export PATH=/opt/py2:$PATH
cd /src
bash /jobs/athene-local.sh
source build/envsetup.sh
source vendor/lineage/vars/aosp_target_release
lunch lineage_athene-$aosp_target_release-userdebug
export OVERRIDE_PRODUCT_COMPRESSED_APEX=false
m -j4 init_second_stage libprocessgroup cgroups.json task_profiles.json precompiled_sepolicy
cd out/target/product/athene; ls -la --time-style=+%H:%M system/bin/init system/lib64/libprocessgroup.so system/lib/libprocessgroup.so system/etc/cgroups.json system/etc/task_profiles.json
