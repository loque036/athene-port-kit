#!/bin/bash
# Quick target WITHOUT re-running athene-local.sh (its sed -i touches .mk files -> full kati/soong regen).
# Only use after patches are already applied to the tree. Targets passed as args.
set -eo pipefail
export PATH=/opt/py2:$PATH
cd /src
source build/envsetup.sh
source vendor/lineage/vars/aosp_target_release
lunch lineage_athene-$aosp_target_release-userdebug
export OVERRIDE_PRODUCT_COMPRESSED_APEX=false
m -j4 "$@"
