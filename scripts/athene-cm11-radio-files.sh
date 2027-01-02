#!/bin/bash
# Fetch the programs that talk to the modem into a cm-11.0 tree.
# They are closed source, from the CM 11 vendor files of the YU Yureka (tomato, MSM8939), whose
# modem is of the same family. Usage: athene-cm11-radio-files.sh <cm-11.0 tree>
set -euo pipefail
R=TheMuppets/proprietary_vendor_yu C=4223efae51c3e80dff5b12481c6715eb4566083e
D=${1:?tree}/vendor/motorola/athene/ril; mkdir -p "$D"; cd "$D"
while read -r sum p; do
  f=${p#tomato/proprietary/}
  echo "$sum  $f" | sha256sum -c --status 2>/dev/null && continue
  curl -sfL --create-dirs -o "$f" "https://raw.githubusercontent.com/$R/$C/$p"
  echo "$sum  $f" | sha256sum -c
done <<'L'
fcdb684179897e3741db57ebb990e158b1cdabe7d5355fac3e28d575660b09d3 tomato/proprietary/bin/netmgrd
aedb600e396923c74a46b1002ae22d462a43521d396aae4a56b69384e348cfd0 tomato/proprietary/bin/qmuxd
38c0ac013608029c56e016d6267b5269cedd6c73734c26a1f8e1cc3f23d15aff tomato/proprietary/lib/librmnetctl.so
16bae7933659d60d644804433de99b39e461081aadd93b4a5618b01f3e980b25 tomato/proprietary/vendor/lib/libconfigdb.so
40c6ab3030c606f63029dfaf4c91f15686a0c013fac1c648003c03660a33fa64 tomato/proprietary/vendor/lib/libdiag.so
f09e677abbfac389d6872e259a99ca0b152caebba511cd415d71d3a762e67038 tomato/proprietary/vendor/lib/libdsi_netctrl.so
3ddc8c291ccab40049a46d305136f9bf90bc24ade5da00f91b5437234512e6ee tomato/proprietary/vendor/lib/libdsnetutils.so
6ca9683b35f82f722ebf18d41a71a119ec74c29274a465b7cf39d0e0fe4a6c69 tomato/proprietary/vendor/lib/libdsutils.so
9bb928c9da207aa8c4835d443634b3b47093fdfafe735da44d4ba59cac98f410 tomato/proprietary/vendor/lib/libidl.so
a0e76e5331c69582b3d8942aa884a1e9beae293e4fe1765dec99dc0f87a30436 tomato/proprietary/vendor/lib/libmdmdetect.so
393a87ff7b73c480a24b20ec0563f12fc80f0d3b67c79c965e27398a1b283731 tomato/proprietary/vendor/lib/libnetmgr.so
9278833cf734ef59777343d48a6393100f16fea2435623575abf50553f1cb525 tomato/proprietary/vendor/lib/libqcci_legacy.so
e0ce800cdf499a4dfdfd200f0ea82511d5870fb1722a6eb14ecc77491964a39d tomato/proprietary/vendor/lib/libqdi.so
2ce30e9c1ea313ae09408b9cc5dd2aff55224c4b12b59089df3e9a8255b19809 tomato/proprietary/vendor/lib/libqdp.so
ba7339f310e8953e5d6f137ea5e5665979860bd575cbbf4f0b9fb00d48f19c79 tomato/proprietary/vendor/lib/libqmi.so
e8709c074f9f27775254cafd6aee4815514c354acbd37b1cc4f529ff076bb02e tomato/proprietary/vendor/lib/libqmi_cci.so
d8dd21774a1d667e63fbb0707d45f0815e68aebb84734b19978968a5a0310fe1 tomato/proprietary/vendor/lib/libqmi_client_qmux.so
01a935028f5d7aef968687f3dbc67bdba050e737baaab978873a43ae7e956f6e tomato/proprietary/vendor/lib/libqmi_common_so.so
2f6e12358324703410320d187f25eb76bd2523f885de5bd386657095a67d3407 tomato/proprietary/vendor/lib/libqmi_csi.so
f73596b9069782eddf809ebcfe7b84137d1c3f5a149d0529d0caeaecab57867b tomato/proprietary/vendor/lib/libqmi_csvt_srvc.so
ea24666598175122def5fc151e451c63520d2e12b19b54d288d0d8cca3e46824 tomato/proprietary/vendor/lib/libqmi_encdec.so
a5a105adbea06635c103079244a0a6543593f394cde193f34f6386d686978c67 tomato/proprietary/vendor/lib/libqmiservices.so
61127a0f9634b3c23884804a3a971942eec1bf28d92e20103eef8e4207216aa1 tomato/proprietary/vendor/lib/libril-qc-qmi-1.so
105bc6f00467ac13f5498b12abd1f4004dfab28534a0c95ba2ca17b18d12c59d tomato/proprietary/vendor/lib/libril-qcril-hook-oem.so
e7915063718bd47e9456fa2ed6d1972084ce4a1c1d9c1ead076ac64428757882 tomato/proprietary/vendor/lib/libtime_genoff.so
86333320b65d11ce97dad95766563291de843cc8e3a6bd8e821131b6f2791bfb tomato/proprietary/vendor/lib/libxml.so
L
