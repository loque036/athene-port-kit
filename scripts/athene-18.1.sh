#!/bin/bash
# athene: archive 17.1 tree to HDD, sync lineage-18.1, build. Runs inside rom-build:athene.
set -euo pipefail
export PATH=/opt/py2:$PATH
step() { echo; echo "##### [$(date '+%F %T')] $*"; }

SRC=/src; ARCH=/hdd/athene/lineage-17.1
if [[ -d $SRC/.repo && ! -f $SRC/.repo/.is-18.1 ]]; then
  step "deleting 17.1 out/"
  rm -rf --one-file-system "$SRC/out"
  step "archiving 17.1 source -> $ARCH"
  [[ -e $ARCH ]] && { echo "$ARCH exists, aborting"; exit 1; }
  mkdir -p "$ARCH"
  rsync -aH --info=progress2 --no-inc-recursive "$SRC"/ "$ARCH"/
  step "verifying archive"
  if rsync -aH --dry-run --itemize-changes "$SRC"/ "$ARCH"/ | grep -q .; then echo "VERIFY FAILED - source kept"; exit 1; fi
  echo "verify OK"; du -sh "$ARCH"
  step "removing 17.1 from SSD"
  find "$SRC" -mindepth 1 -maxdepth 1 -exec rm -rf --one-file-system {} +
fi

cd "$SRC"
step "repo init lineage-18.1"
repo init -u https://github.com/LineageOS/android.git -b lineage-18.1 --git-lfs --no-clone-bundle --depth=1 --groups=all,-darwin
touch .repo/.is-18.1
mkdir -p .repo/local_manifests
cat > .repo/local_manifests/athene.xml <<'XML'
<?xml version="1.0" encoding="UTF-8"?>
<manifest>
  <remote name="athene-caf" fetch="https://github.com/Moto-G4-Plus-CAF" />
  <project name="android_device_motorola_athene.git" path="device/motorola/athene" remote="athene-caf" revision="lineage-18.1" />
  <project name="android_vendor_motorola_athene" path="vendor/motorola/athene" remote="athene-caf" revision="lineage-18.1" />
  <project name="android_kernel_motorola_athene" path="kernel/motorola/athene" remote="athene-caf" revision="main" />
</manifest>
XML
step "repo sync"
for try in 1 2 3; do repo sync -c -j6 --force-sync --no-clone-bundle --no-tags --optimized-fetch && break; echo "sync attempt $try failed"; [[ $try == 3 ]] && exit 1; done
du -sh "$SRC"

step "build lineage_athene-userdebug"
set +u  # envsetup.sh/lunch use unset variables
source build/envsetup.sh
lunch lineage_athene-userdebug
mka bacon -j4

step "collecting outputs"
P=out/target/product/athene
Z=$(ls -t $P/lineage-18.1-*-UNOFFICIAL-athene.zip | head -1)
D=/out-zips/athene/$(basename "$Z" | cut -d- -f3)
mkdir -p "$D"; cp -v "$Z" $P/boot.img $P/recovery.img "$D"/
(cd "$D" && sha256sum *.zip *.img > SHA256SUMS && cat SHA256SUMS)
ccache -s | head -5
step "DONE"
