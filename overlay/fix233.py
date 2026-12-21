# local (233): GApps did not fit. The product partition (oem, 656 MB) had 159 MB free, while
# MindTheGapps 17 puts its core in /product: Play Services (a 147 MB flat APEX), Play Store
# (107 MB) and smaller apps, about 300 MB after its installer drops the optional big apps.
# The largest thing on product was the WebView prebuilt (256 MB), while system had 430 MB
# free. WebView now installs to /system/app/webview: product gets about 415 MB free, system
# about 175 MB (enough for the GApps system_ext part, about 20 MB). The system image stays
# under BOARD_SYSTEMIMAGE_PARTITION_SIZE (2.47 of 2.68 GB).
# Run from /src. Idempotent.
import sys
sys.path.insert(0, "/jobs/overlay")
from fixlib24 import edit

TAG = "233"
P = "external/chromium-webview/Android.bp"

edit(TAG, P,
     "    name: \"webview\",\n"
     "    product_specific: true,\n",
     "    name: \"webview\",\n"
     "    // local (233): on system, so the product partition has room for GApps\n",
     mark="local (233)")
