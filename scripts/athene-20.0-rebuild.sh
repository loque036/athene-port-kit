#!/bin/bash
# Incremental rebuild of athene 20.0 (no sync). Runs inside rom-build:athene.
set -eo pipefail
export PATH=/opt/py2:$PATH
step() { echo; echo "##### [$(date '+%F %T')] $*"; }
cd /src
step "local patches"; bash /jobs/athene-local.sh
step "build lineage_athene-userdebug"
source build/envsetup.sh
lunch lineage_athene-userdebug
m -k -j4 bacon  # -k: collect all compile errors in one run
step "collecting outputs"
P=out/target/product/athene
Z=$(ls -t $P/lineage-20.0-*-UNOFFICIAL-athene.zip | head -1)
D=/out-zips/athene/$(basename "$Z" | cut -d- -f3)-20.0
mkdir -p "$D"; cp -v "$Z" $P/boot.img $P/recovery.img "$D"/
(cd "$D" && sha256sum *.zip *.img > SHA256SUMS && cat SHA256SUMS)
ls -l $P/recovery.img
ccache -s | head -5
step "DONE"
