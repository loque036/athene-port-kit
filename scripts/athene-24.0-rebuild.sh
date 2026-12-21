#!/bin/bash
# Incremental rebuild of athene 24.0 (no sync). Runs inside rom-build:athene.
set -eo pipefail
export PATH=/opt/py2:$PATH
step() { echo; echo "##### [$(date '+%F %T')] $*"; }
cd /src
python3 /jobs/overlay/keep-mtimes.py save /jobs/touched-24.list /tmp/mtimes.json
step "local patches"; bash /jobs/athene-local.sh
python3 /jobs/overlay/keep-mtimes.py restore /jobs/touched-24.list /tmp/mtimes.json
step "build lineage_athene-userdebug"
source build/envsetup.sh
source vendor/lineage/vars/aosp_target_release
lunch lineage_athene-$aosp_target_release-userdebug
# local (67): no compressed APEX - decompressed capex on /data + 3.10 dm-verity/loop -> endless
# "attempt to access beyond end of device" reads that hang userspace
export OVERRIDE_PRODUCT_COMPRESSED_APEX=false
m -k -j4 bacon  # -k: collect all compile errors in one run
step "collecting outputs"
P=out/target/product/athene
# all lineage-*.zip in $P are hardlinks of the same OTA (same mtime): pick by date in the name
Z=$(ls $P/lineage-24.0-*-UNOFFICIAL-athene.zip | sort | tail -1)
D=/out-zips/athene/$(basename "$Z" | cut -d- -f3)-24.0-$(date +%H%M)
mkdir -p "$D"; cp -v "$Z" $P/boot.img $P/recovery.img $P/system.img $P/dt.img "$D"/
[ -f $P/product.img ] && cp -v $P/product.img "$D"/   # local (159): /product on oem
# local (234): GApps add-on that installs Play Services from its EROFS APEX as a normal app
bash /jobs/overlay/fix234/make-gapps-fix.sh /src "$D" || echo "!!! (234) athene-gapps-fix zip not built"
(cd "$D" && sha256sum *.zip *.img > SHA256SUMS && cat SHA256SUMS)
ls -l $P/recovery.img
ccache -s | head -5
step "DONE"
