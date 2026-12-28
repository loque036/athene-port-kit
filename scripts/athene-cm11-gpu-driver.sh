#!/bin/bash
# Fetch the Adreno 405 driver for Android 4.4 into a cm-11.0 tree.
# It is closed source, from the CM 11 vendor files of the YU Yureka (tomato, MSM8939), which has
# the same GPU. Usage: athene-cm11-gpu-driver.sh <cm-11.0 tree>
set -euo pipefail
R=TheMuppets/proprietary_vendor_yu C=4223efae51c3e80dff5b12481c6715eb4566083e
D=${1:?tree}/vendor/motorola/athene/gpu; mkdir -p "$D"; cd "$D"
while read -r sum p; do
  f=${p#tomato/proprietary/}
  echo "$sum  $f" | sha256sum -c --status 2>/dev/null && continue
  curl -sfL --create-dirs -o "$f" "https://raw.githubusercontent.com/$R/$C/$p"
  echo "$sum  $f" | sha256sum -c
done <<'L'
7b1f95aba802b7374baf06eb1c442df5b4ffdf58200b28c09abe69e32621e13f tomato/proprietary/etc/firmware/a420_pfp.fw
954a82ec1f86588821c9b5a78b72c7838be961759581b90a69460b2cb86d7627 tomato/proprietary/etc/firmware/a420_pm4.fw
e789279a48ef0219d978981521f6f613f5ab92f2617af5fc92cdb7a95962b763 tomato/proprietary/vendor/lib/egl/eglsubAndroid.so
281d60104b1cfc26154d4e7ccce680b212e9f54f7814f92ab09ddce3f4347bb2 tomato/proprietary/vendor/lib/egl/libEGL_adreno.so
4f4e5282ea57bfe38a8663fce115925104b91f23dc17bed65bd0b50c03ef8420 tomato/proprietary/vendor/lib/egl/libGLESv1_CM_adreno.so
1bfac982019511407e6687b0fe237e1fe2b0f49b46d8f63a5514d11f8a28758d tomato/proprietary/vendor/lib/egl/libGLESv2_adreno.so
f269c0dab2dcba72c4cdb3d746bbf5110b731846348cb3fa46d8a92512fb8cb6 tomato/proprietary/vendor/lib/libC2D2.so
ca83215bb1327fa02c6319a8be74b94e38051da4af4922930473c9fc8d681600 tomato/proprietary/vendor/lib/libadreno_utils.so
cb2bde72286de07e789d4013ad7f6ff680f100551bcea605973d6f5451e834fb tomato/proprietary/vendor/lib/libc2d30-a4xx.so
50717d3b79a108f18a2588bcbedd94761947e3e921d8140972930c283a908453 tomato/proprietary/vendor/lib/libgsl.so
b6fad27011af9ec0f187579d14a1844a6c6e5039b39a493f5c7fce26690027c9 tomato/proprietary/vendor/lib/libllvm-qcom.so
65fd62a3198cd1dc1567a9a71192971cefe8f81af56b8d8d3001bd31c56dbc71 tomato/proprietary/vendor/lib/libsc-a2xx.so
17052adc833afe87fccc38cd347c3242c4937d614bdb8a8ea9d4b79f6398a733 tomato/proprietary/vendor/lib/libsc-a3xx.so
L
