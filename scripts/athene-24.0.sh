#!/bin/bash
# athene: save 23.2 run-15 outputs, archive 23.2 source to /storage, switch tree in place to lineage-24.0, sync. Runs inside rom-build:athene.
set -euo pipefail
export PATH=/opt/py2:$PATH
step() { echo; echo "##### [$(date '+%F %T')] $*"; }
SRC=/src; ARCH=/storage/athene/lineage-23.2
cd "$SRC"
if [[ -f .repo/.is-23.2 && ! -f .repo/.is-24.0 ]]; then
  P=out/target/product/athene; D=/storage/athene/out-zips/23.2-run15
  step "saving 23.2 run-15 outputs -> $D"
  mkdir -p "$D"
  Z=$(ls -t $P/lineage-23.2-*-UNOFFICIAL-athene.zip | head -1)
  cp -v "$Z" $P/system.img $P/boot.img $P/dt.img $P/recovery.img "$D"/
  (cd "$D" && sha256sum *.zip *.img > SHA256SUMS && cat SHA256SUMS)
  step "deleting 23.2 out/"
  rm -rf --one-file-system out
  step "archiving 23.2 source -> $ARCH"
  [[ -e $ARCH ]] && { echo "$ARCH exists, aborting"; exit 1; }
  mkdir -p "$ARCH"
  rsync -aH --info=progress2 --no-inc-recursive "$SRC"/ "$ARCH"/
  step "verifying archive"
  if rsync -aH --dry-run --itemize-changes "$SRC"/ "$ARCH"/ | grep -q .; then echo "VERIFY FAILED"; exit 1; fi
  echo "verify OK"; du -sh "$ARCH"
  step "reverting local patches before branch switch"
  repo forall -c "git reset -q --hard; git clean -qfd" || true
  git -C kernel/motorola/athene checkout -q --detach athene-caf/main
  rm -rf vendor/athene-local
fi
step "repo init lineage-24.0"
repo init -u https://github.com/LineageOS/android.git -b lineage-24.0 --git-lfs --no-clone-bundle --depth=1 --groups=all,-darwin
touch .repo/.is-24.0
rm -f .repo/local_manifests/roomservice.xml
# local manifest unchanged from 23.2 (.repo/local_manifests/athene.xml kept as is)
step "repo sync"
for try in 1 2 3; do repo sync -c -j6 --force-sync --no-clone-bundle --no-tags --optimized-fetch && break; echo "sync attempt $try failed"; [[ $try == 3 ]] && exit 1; done
du -sh "$SRC"
step "SYNC DONE"
