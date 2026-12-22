#!/bin/bash
# Creates the private release keys for a signed athene build (once; existing keys are kept).
# Usage (inside the build container, from the tree root):
#   make-release-keys.sh <keydir> [<target_files dir or zip>]
# - platform keys (APKs): releasekey platform shared media networkstack sdk_sandbox bluetooth
#   nfc testkey cyngn-app verity, 2048-bit, as in the LineageOS signing guide
# - one key per APEX found in the target files (container cert + 4096-bit payload key .pem)
# The keys have no password and must never be committed or published. Keep a backup: a later
# build signed with other keys cannot be installed over this one without wiping data.
set -euo pipefail
K=${1:?keydir}
TF=${2:-}
SUBJECT='/C=US/ST=California/L=Mountain View/O=Android/OU=Android/CN=Android/emailAddress=android@android.com'
MK=development/tools/make_key
[ -x "$MK" ] || { echo "run from the tree root ($MK missing)"; exit 1; }
mkdir -p "$K"; chmod 700 "$K"

newkey() {  # name bits
  [ -f "$K/$1.pk8" ] && return 0
  sed "s/2048/$2/g" "$MK" > /tmp/make_key_$2; chmod +x /tmp/make_key_$2
  echo "" | /tmp/make_key_$2 "$K/$1" "$SUBJECT" >/dev/null 2>&1 || true
  [ -f "$K/$1.pk8" ] || { echo "key $1 not created"; exit 1; }
  echo "new key: $1"
}

for c in releasekey platform shared media networkstack sdk_sandbox bluetooth nfc testkey cyngn-app verity; do
  newkey "$c" 2048
done

if [ -n "$TF" ]; then
  # the same list the sign script uses: every APEX in META/apexkeys.txt (also APEXes nested deeper,
  # e.g. SYSTEM/system_ext/apex or VENDOR/apex, which a */apex/*.apex file match misses)
  if [ -d "$TF" ]; then
    AK=$(cat "$TF/META/apexkeys.txt")
  else
    AK=$(unzip -p "$TF" META/apexkeys.txt)
  fi
  APEXES=$(sed -n 's/^name="\([^"]*\)\.apex".*/\1/p' <<<"$AK" | sort -u)
  for a in $APEXES; do
    [ "$a" = com.android.apex.cts.shim ] && continue   # presigned test shim, left as is
    newkey "$a" 4096
    [ -f "$K/$a.pem" ] || openssl pkcs8 -in "$K/$a.pk8" -inform DER -nocrypt -out "$K/$a.pem"
  done
fi
chmod 600 "$K"/*
echo "keys in $K: $(ls "$K" | wc -l) files"
