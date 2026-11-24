#!/bin/bash
# Quick target: rebuild precompiled_sepolicy only (fix 98 test). Runs inside rom-build:athene.
set -eo pipefail
export PATH=/opt/py2:$PATH
cd /src
bash /jobs/athene-local.sh
source build/envsetup.sh
source vendor/lineage/vars/aosp_target_release
lunch lineage_athene-$aosp_target_release-userdebug
export OVERRIDE_PRODUCT_COMPRESSED_APEX=false
m -j4 precompiled_sepolicy
ls -la out/target/product/athene/system/vendor/etc/selinux/precompiled_sepolicy* out/target/product/athene/obj/ETC/precompiled_sepolicy_intermediates/ 2>/dev/null
