# local (158): "Blur effects" switch in Moto Settings > Display.
# Blur behind the notification shade costs about half of each shade frame on the Adreno 405
# (median 73 ms with blur, 40 ms without, run 18). Android's own switch for it is hidden in
# Developer options ("Allow window-level blurs"). This switch writes the same global setting
# (Settings.Global.DISABLE_WINDOW_BLURS, also used by `wm disable-blur`); WindowManager observes it,
# so the change is live. MotoSettings runs as android.uid.system and gets WRITE_SECURE_SETTINGS.
# Run from /src.
import sys
sys.path.insert(0, "/jobs/overlay")
from fixlib24 import edit

D = "device/motorola/athene/MotoSettings/"

edit("158a", D + "res/xml/display.xml",
     '            android:summary="@string/category_display_burnin_summary" />\n',
     '            android:summary="@string/category_display_burnin_summary" />\n'
     '\n'
     '        <!-- local (158) -->\n'
     '        <SwitchPreferenceCompat\n'
     '            android:key="display_blur"\n'
     '            android:persistent="false"\n'
     '            android:defaultValue="true"\n'
     '            android:title="@string/category_display_blur_title"\n'
     '            android:summary="@string/category_display_blur_summary" />\n',
     mark="display_blur")

edit("158b", D + "res/values/strings.xml",
     '    <string name="category_display_burnin_summary">',
     '    <!-- local (158) -->\n'
     '    <string name="category_display_blur_title">Blur effects</string>\n'
     '    <string name="category_display_blur_summary">Blur behind the notification shade, volume '
     'panel and other windows. Turn off for a smoother notification shade.</string>\n'
     '    <string name="category_display_burnin_summary">',
     mark="category_display_blur_title")

edit("158c", D + "AndroidManifest.xml",
     '    <uses-permission android:name="android.permission.WAKE_LOCK" />\n',
     '    <uses-permission android:name="android.permission.WAKE_LOCK" />\n'
     '    <!-- local (158): blur switch writes Settings.Global.DISABLE_WINDOW_BLURS -->\n'
     '    <uses-permission android:name="android.permission.WRITE_SECURE_SETTINGS" />\n',
     mark="local (158)")

F = D + "src/com/moto/settings/MotoSettingsPreferenceFragment.java"
edit("158d", F,
     "import android.os.Bundle;\n",
     "import android.os.Bundle;\nimport android.provider.Settings;\n",
     mark="import android.provider.Settings;")
edit("158e", F,
     "        initNodePreferences();\n    }\n",
     "        initNodePreferences();\n        initBlurPreference();\n    }\n"
     "\n"
     "    // local (158): blur on/off = inverse of Settings.Global.DISABLE_WINDOW_BLURS (live in WM)\n"
     "    private void initBlurPreference() {\n"
     "        Preference p = findPreference(\"display_blur\");\n"
     "        if (!(p instanceof TwoStatePreference)) return;\n"
     "        TwoStatePreference blur = (TwoStatePreference) p;\n"
     "        blur.setChecked(Settings.Global.getInt(requireContext().getContentResolver(),\n"
     "                Settings.Global.DISABLE_WINDOW_BLURS, 0) == 0);\n"
     "        blur.setOnPreferenceChangeListener((preference, newValue) -> Settings.Global.putInt(\n"
     "                requireContext().getContentResolver(), Settings.Global.DISABLE_WINDOW_BLURS,\n"
     "                (Boolean) newValue ? 0 : 1));\n"
     "    }\n",
     mark="initBlurPreference")
