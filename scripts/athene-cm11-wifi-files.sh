#!/bin/bash
# Copy the Wi-Fi calibration of the G4 from the vendor tree of a LineageOS build for athene.
# It is a Motorola file, so it is not in this repository.
# Usage: athene-cm11-wifi-files.sh <cm-11.0 tree> <vendor/motorola/athene of a LineageOS tree>
set -euo pipefail
D=${1:?tree}/vendor/motorola/athene/wifi; mkdir -p "$D"
cp "${2:?vendor tree}/proprietary/etc/firmware/wlan/prima/WCNSS_qcom_wlan_nv.bin" "$D/"
echo "62783097afa0fbab13243386f77f11e0a73571a6f5cf3a6aedcf375a14ca9658  $D/WCNSS_qcom_wlan_nv.bin" | sha256sum -c
