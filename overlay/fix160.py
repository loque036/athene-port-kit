# local (160): notification shade keeps its colors after the screen turns off and on.
# The athene overlay sets config_displayBlanksAfterDoze (Motorola, command-mode panel), so on
# every wake ScrimState.UNLOCKED.prepare() takes the "display requires blanking" branch: it sets
# the scrims black for the transition and skips the notificationShadeBlur branch that sets the
# shade panel and notification scrim colors and alphas. Nothing sets them again until the colors
# change (toggling blur did that). Seen by the tester: with blur on the two-tone shade (dark top,
# lighter notification card) is gone after a screen off/on and only the raw blur is left; with
# blur off the shade turns black instead of the wallpaper-tinted color. Checked on run 19 with
# SystemUI's scrim debug log, and by disabling the blanking with a runtime overlay (colors stay).
# Fix: keep the blanking (the front scrim still starts black and fades out), but also apply the
# shade colors afterwards. Pixels do not blank after doze, so AOSP never runs both. Run from /src.
import sys
sys.path.insert(0, "/jobs/overlay")
from fixlib24 import edit

P = "frameworks/base/packages/SystemUI/src/com/android/systemui/statusbar/phone/ScrimState.java"
edit("160", P,
     "                mBlankScreen = true;\n"
     "            } else if (Flags.notificationShadeBlur()) {\n"
     "                mBehindTint = mShadePanelColor;\n",
     "                mBlankScreen = true;\n"
     "            }\n"
     "            // local (160): also after blanking, or the shade keeps the black blanking tint and\n"
     "            // zero alpha until its colors change (config_displayBlanksAfterDoze on athene).\n"
     "            if (Flags.notificationShadeBlur()) {\n"
     "                mBehindTint = mShadePanelColor;\n",
     mark="local (160)")
