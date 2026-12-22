#!/bin/bash
# Signs athene 24.0 target files with the release keys in /keys and makes the flashable zip,
# the GApps add-on (234) and SHA256SUMS in /out-zips/athene/<date>-24.0-release/.
# Usage (inside rom-build:athene, from /src, after a lunch-ed build): athene-24.0-sign.sh <target_files.zip>
set -eo pipefail
TF=${1:?target files zip}
K=/keys
B=out/host/linux-x86/bin
W=/tmp/sign; rm -rf $W; mkdir -p $W
unzip -o -q "$TF" META/apkcerts.txt META/apexkeys.txt -d $W

ARGS=(-o -d "$K")
# every APEX: container cert + payload key
for a in $(sed -n 's/^name="\([^"]*\)\.apex".*/\1/p' $W/META/apexkeys.txt); do
  [ "$a" = com.android.apex.cts.shim ] && continue
  ARGS+=(--extra_apks "$a.apex=$K/$a" --extra_apex_payload_key "$a.apex=$K/$a.pem")
done
# APKs signed with a module-specific test cert (APKs inside APEXes, resource APKs): releasekey
STD='build/make/target/product/security/(testkey|platform|shared|media|networkstack|sdk_sandbox|bluetooth|nfc|devkey)\.x509\.pem'
while read -r line; do
  n=$(sed -n 's/^name="\([^"]*\)".*/\1/p' <<<"$line")
  c=$(sed -n 's/.*certificate="\([^"]*\)".*/\1/p' <<<"$line")
  case "$c" in PRESIGNED|EXTERNAL|"") continue ;; esac
  grep -qE "^$STD$" <<<"$c" && continue
  ARGS+=(--extra_apks "$n=$K/releasekey")
done < $W/META/apkcerts.txt

# local (237): athene has no AVB (3.10 kernel, BOARD_AVB_ENABLE unset), so misc_info.txt has no
# avb_avbtool line, but sign_target_files_apks reads misc_info['avb_avbtool'] for every APEX payload
# (KeyError on run 66). Sign a copy whose misc_info.txt names avbtool; AVB stays off.
if ! unzip -p "$TF" META/misc_info.txt | grep -q '^avb_avbtool='; then
  python3 - "$TF" $W/target_files.zip <<'PY'
import sys, zipfile
src, dst = sys.argv[1], sys.argv[2]
with zipfile.ZipFile(src) as zi, zipfile.ZipFile(dst, "w", zipfile.ZIP_DEFLATED, allowZip64=True) as zo:
    for info in zi.infolist():
        data = zi.read(info)
        if info.filename == "META/misc_info.txt":
            data = data.rstrip(b"\n") + b"\navb_avbtool=avbtool\n"
        zo.writestr(info, data)
PY
  TF=$W/target_files.zip
fi

S=$W/signed-target_files.zip
PATH=$PWD/$B:$PATH $B/sign_target_files_apks "${ARGS[@]}" "$TF" $S
DATE=$(date -u +%Y%m%d)
Z=$W/lineage-24.0-$DATE-UNOFFICIAL-athene.zip
# same options as "m bacon" (build-ota-package-target), plus the release key
PATH=$PWD/$B:$PATH $B/ota_from_target_files --verbose --path out/host/linux-x86 --backup=true \
  -k $K/releasekey "$S" "$Z"

D=/out-zips/athene/$DATE-24.0-release
mkdir -p "$D"
cp -v "$Z" "$D"/
unzip -o -q "$S" IMAGES/boot.img IMAGES/system.img IMAGES/product.img -d $W/img 2>/dev/null || true
cp -v $W/img/IMAGES/*.img "$D"/ 2>/dev/null || true
bash /jobs/overlay/fix234/make-gapps-fix.sh /src "$D" || echo "!!! (234) athene-gapps-fix zip not built"
(cd "$D" && sha256sum *.zip *.img > SHA256SUMS && cat SHA256SUMS)
# checks: release keys in, debuggable off
unzip -p "$S" SYSTEM/build.prop | grep -E "^ro.build.(type|tags)=" || true
unzip -p "$S" SYSTEM/etc/security/otacerts.zip > $W/otacerts.zip && unzip -l $W/otacerts.zip | grep pem
rm -f $W/img -r
