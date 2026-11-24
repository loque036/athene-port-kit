# local (145): darker, Pixel-like notification shade in dark mode (blur on Adreno 405, fix 127).
# AOSP's night shade panel colors are only 32 % opaque, so with blur the wallpaper shows through
# strongly and the shade looks bright and washed out. Tuned live on the phone with fabricated
# overlays (2026-11-24, "p3", approved by the tester): the top part (behind quick settings) is a
# dark neutral, the notification card below is one accent tone lighter. All colors stay on the
# dynamic wallpaper palette (system_neutral1/system_accent1), only tones and alphas change.
#   shade_panel_bg    neutral1_500 lStar 4 @0.32  ->  neutral1_900 @0.92
#   shade_panel_fg    accent1_800 @0.32            ->  accent1_800 @0.10
#   shade_panel_scrim (no night variant, #404040 @0.40) -> black @0.50 in night mode
#   SystemUI notification_scrim_base (night) accent1_800 -> accent1_700
# Light mode is unchanged. Run from /src.
import os

HDR = '<?xml version="1.0" encoding="utf-8"?>\n<!-- local (145): darker Pixel-like shade in dark mode -->\n'


def csl(color, alpha):
    return (HDR + '<selector xmlns:android="http://schemas.android.com/apk/res/android">\n'
            '    <item android:color="%s"\n          android:alpha="%s"/>\n</selector>\n' % (color, alpha))


R = "frameworks/base/core/res/res/color-night/"
FILES = {
    R + "shade_panel_bg_color.xml": csl("@android:color/system_neutral1_900", "0.92"),
    R + "shade_panel_fg_color.xml": csl("@android:color/system_accent1_800", "0.10"),
    R + "shade_panel_scrim_color.xml": csl("@android:color/black", "0.50"),
}
for p, c in FILES.items():
    old = open(p).read() if os.path.exists(p) else None
    if old == c:
        print("(145): already " + p)
    else:
        open(p, "w").write(c)
        print("(145): ok " + p)

p = "frameworks/base/packages/SystemUI/res/values-night/colors.xml"
s = open(p).read()
old = '    <color name="notification_scrim_base">@android:color/system_accent1_800</color>\n'
new = ('    <!-- local (145): one tone lighter than the (darker) shade panel above it -->\n'
       '    <color name="notification_scrim_base">@android:color/system_accent1_700</color>\n')
if "local (145)" in s:
    print("(145): already " + p)
elif s.count(old) != 1:
    print("!!! PATCH FAILED: (145) %s" % p)
else:
    open(p, "w").write(s.replace(old, new))
    print("(145): ok " + p)
