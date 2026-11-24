#!/bin/bash
# athene: archive 18.1 source to HDD, switch tree in place to lineage-19.1, sync, build. Runs inside rom-build:athene.
set -euo pipefail
export PATH=/opt/py2:$PATH
step() { echo; echo "##### [$(date '+%F %T')] $*"; }
SRC=/src; ARCH=/hdd/athene/lineage-18.1
cd "$SRC"
if [[ -f .repo/.is-18.1 && ! -f .repo/.is-19.1 ]]; then
  step "deleting 18.1 out/"
  rm -rf --one-file-system out
  step "archiving 18.1 source -> $ARCH"
  [[ -e $ARCH ]] && { echo "$ARCH exists, aborting"; exit 1; }
  mkdir -p "$ARCH"
  rsync -aH --info=progress2 --no-inc-recursive "$SRC"/ "$ARCH"/
  step "verifying archive"
  if rsync -aH --dry-run --itemize-changes "$SRC"/ "$ARCH"/ | grep -q .; then echo "VERIFY FAILED"; exit 1; fi
  echo "verify OK"; du -sh "$ARCH"
  step "reverting local patches before branch switch"
  git -C device/motorola/athene checkout -- .
  rm -f kernel/motorola/athene/arch/arm64/configs/athene_local.config
fi
step "repo init lineage-19.1"
repo init -u https://github.com/LineageOS/android.git -b lineage-19.1 --git-lfs --no-clone-bundle --depth=1 --groups=all,-darwin
touch .repo/.is-19.1
rm -f .repo/local_manifests/roomservice.xml
cat > .repo/local_manifests/athene.xml <<'XML'
<?xml version="1.0" encoding="UTF-8"?>
<manifest>
  <!-- device repo named with .git so lunch's roomservice (regex android_device_.*_athene$) does not
       chase lineage.dependencies, which lists a nonexistent LineageOS/kernel_motorola_msm8952 (infinite loop) -->
  <remote name="athene-caf" fetch="https://github.com/Moto-G4-Plus-CAF" />
  <project name="android_device_motorola_athene.git" path="device/motorola/athene" remote="athene-caf" revision="lineage-19.1" />
  <!-- no lineage-19.1 vendor branch exists: reuse 18.1 blobs -->
  <project name="android_vendor_motorola_athene" path="vendor/motorola/athene" remote="athene-caf" revision="lineage-18.1" />
  <project name="android_kernel_motorola_athene" path="kernel/motorola/athene" remote="athene-caf" revision="main" />
  <!-- LineageOS 19.1 dropped msm8952 support: pull the 18.1 legacy sepolicy and msm8952 HALs -->
  <project path="device/qcom/sepolicy-legacy" name="LineageOS/android_device_qcom_sepolicy" remote="github" revision="lineage-18.1-legacy" />
  <project path="hardware/qcom-caf/msm8952/audio" name="LineageOS/android_hardware_qcom_audio" remote="github" revision="lineage-18.1-caf-msm8952" />
  <project path="hardware/qcom-caf/msm8952/display" name="LineageOS/android_hardware_qcom_display" remote="github" revision="lineage-18.1-caf-msm8952" />
  <project path="hardware/qcom-caf/msm8952/media" name="LineageOS/android_hardware_qcom_media" remote="github" revision="lineage-18.1-caf-msm8952" />
</manifest>
XML
step "repo sync"
for try in 1 2 3; do repo sync -c -j6 --force-sync --no-clone-bundle --no-tags --optimized-fetch && break; echo "sync attempt $try failed"; [[ $try == 3 ]] && exit 1; done
du -sh "$SRC"
step "local patches"; bash /jobs/athene-local.sh
step "build lineage_athene-userdebug"
set +u
source build/envsetup.sh
lunch lineage_athene-userdebug
mka bacon -j4
step "collecting outputs"
P=out/target/product/athene
Z=$(ls -t $P/lineage-19.1-*-UNOFFICIAL-athene.zip | head -1)
D=/out-zips/athene/$(basename "$Z" | cut -d- -f3)
mkdir -p "$D"; cp -v "$Z" $P/boot.img $P/recovery.img "$D"/
(cd "$D" && sha256sum *.zip *.img > SHA256SUMS && cat SHA256SUMS)
ls -l $P/recovery.img
ccache -s | head -5
step "DONE"
