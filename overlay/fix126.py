#!/usr/bin/env python3
# local (126): port device/motorola/athene/MotoSettings to SettingsLib
# (CollapsingToolbarBaseActivity + SettingsBasePreferenceFragment, expressive
# theme on v36+). Old version used android.preference.PreferenceActivity with a
# plain DeviceDefault theme -> clipped first item, no cards, old switches.
# Idempotent: only writes when content differs.
import os

ROOT = "/src/device/motorola/athene/MotoSettings"
PKG = ROOT + "/src/com/moto/settings"

FILES = {}

FILES[ROOT + "/Android.bp"] = """// local (126): converted from Android.mk to use SettingsLib
android_app {
    name: "MotoSettings",
    defaults: ["SettingsLibDefaults"],

    srcs: ["src/**/*.java"],
    resource_dirs: ["res"],
    manifest: "AndroidManifest.xml",

    certificate: "platform",
    platform_apis: true,

    static_libs: [
        "androidx.core_core",
        "androidx.preference_preference",
    ],

    optimize: {
        proguard_flags_files: ["proguard.flags"],
    },
}
"""

FILES[ROOT + "/res/values/styles.xml"] = """<?xml version="1.0" encoding="utf-8"?>
<!-- local (126): SettingsLib based theme -->
<resources>
    <style name="MotoSettings" parent="@style/Theme.SubSettingsBase" />
</resources>
"""

FILES[ROOT + "/res/values-v36/styles.xml"] = """<?xml version="1.0" encoding="utf-8"?>
<!-- local (126): expressive SettingsLib theme on Android 16+ -->
<resources>
    <style name="MotoSettings" parent="@style/Theme.SubSettingsBase.Expressive" />
</resources>
"""

FILES[PKG + "/MotoSettingsPreferenceActivity.java"] = """/*
 * Copyright (c) 2016 The CyanogenMod Project
 * Copyright (c) 2017 The LineageOS Project
 *
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 *      http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 */

package com.moto.settings;

import android.os.Bundle;

import com.android.settingslib.collapsingtoolbar.CollapsingToolbarBaseActivity;

// local (126): SettingsLib collapsing toolbar instead of PreferenceActivity
public class MotoSettingsPreferenceActivity extends CollapsingToolbarBaseActivity {

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        if (savedInstanceState == null) {
            getSupportFragmentManager().beginTransaction()
                .replace(com.android.settingslib.collapsingtoolbar.R.id.content_frame,
                        new MotoSettingsPreferenceFragment())
                .commit();
        }
    }
}
"""

FILES[PKG + "/MotoSettingsPreferenceFragment.java"] = """/*
 * Copyright (C) 2016 The CyanogenMod Project
 *
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 *      http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 */

package com.moto.settings;

import android.os.Bundle;
import android.text.TextUtils;

import androidx.preference.Preference;
import androidx.preference.TwoStatePreference;

import com.android.settingslib.widget.SettingsBasePreferenceFragment;

import java.io.File;

import com.moto.settings.utils.FileUtils;

// local (126): SettingsBasePreferenceFragment (expressive cards on v36+)
public class MotoSettingsPreferenceFragment extends SettingsBasePreferenceFragment {

    @Override
    public void onCreatePreferences(Bundle savedInstanceState, String rootKey) {
        addPreferencesFromResource(R.xml.thermal);
        addPreferencesFromResource(R.xml.display);
        initNodePreferences();
    }

    private void initNodePreferences() {
        for (String pref : Constants.sBooleanNodePreferenceMap.keySet()) {
            Preference p = findPreference(pref);
            if (!(p instanceof TwoStatePreference)) continue;
            TwoStatePreference b = (TwoStatePreference) p;

            b.setOnPreferenceChangeListener((preference, newValue) -> {
                String node = Constants.sBooleanNodePreferenceMap.get(preference.getKey());
                if (TextUtils.isEmpty(node)) return false;
                FileUtils.writeLine(node, (Boolean) newValue ? "1" : "0");
                return true;
            });

            String node = Constants.sBooleanNodePreferenceMap.get(pref);
            if (!TextUtils.isEmpty(node) && new File(node).exists()) {
                String cur = FileUtils.readOneLine(node);
                b.setChecked("1".equals(cur));
            } else {
                b.setEnabled(false);
            }
        }

        // local (126b): burn-in has no boolean node, so it was never applied
        // from here (only via a weakly held prefs listener that got GC'd).
        Preference burnin = findPreference(Constants.ID_DISPLAY_BURNIN);
        if (burnin instanceof TwoStatePreference) {
            if (!new File(Constants.NODE_DISPLAY_KCAL).exists()) {
                burnin.setEnabled(false);
            } else {
                burnin.setOnPreferenceChangeListener((preference, newValue) -> {
                    DisplayColors dc = new DisplayColors(requireContext());
                    if ((Boolean) newValue) {
                        dc.ApplyBurnInWorkaround();
                    } else {
                        dc.RevertBurnInWorkaround();
                    }
                    return true;
                });
            }
        }
    }
}
"""

FILES[PKG + "/MotoSettingsService.java"] = """/*
 * Copyright (c) 2015 The CyanogenMod Project
 * Copyright (c) 2017 The LineageOS Project
 *
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 *      http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 */

package com.moto.settings;

import android.app.IntentService;
import android.content.Context;
import android.content.Intent;
import android.util.Log;

public class MotoSettingsService extends IntentService {
    private static final String TAG = "MotoSettings";

    // local (126b): keep a strong reference. SharedPreferences holds change
    // listeners weakly, so a MotoSettings only referenced from a local
    // variable was garbage-collected and stopped applying preference changes.
    private static MotoSettings sMotoSettings;

    public MotoSettingsService(Context context) {
        super("MotoSettingsService");

        Log.d(TAG, "Starting");

        sMotoSettings = new MotoSettings(context);
    }

    @Override
    protected void onHandleIntent(Intent intent) {
    }
}
"""

def xml_switch_compat(path):
    with open(path) as f:
        s = f.read()
    n = s.replace("<SwitchPreference\n", "<SwitchPreferenceCompat\n")
    if n != s:
        with open(path, "w") as f:
            f.write(n)
        print("fix126: " + path + " -> SwitchPreferenceCompat")

changed = 0
for path, content in FILES.items():
    os.makedirs(os.path.dirname(path), exist_ok=True)
    old = None
    if os.path.exists(path):
        with open(path) as f:
            old = f.read()
    if old != content:
        with open(path, "w") as f:
            f.write(content)
        changed += 1
        print("fix126: wrote " + path)

# Keep the file (older athene-local.sh lines sed it under set -e) but empty it,
# so Android.bp is the only definition of MotoSettings.
mk = ROOT + "/Android.mk"
MK_STUB = "# local (126): MotoSettings is built from Android.bp\n"
old = open(mk).read() if os.path.exists(mk) else None
if old != MK_STUB:
    with open(mk, "w") as f:
        f.write(MK_STUB)
    print("fix126: stubbed Android.mk")

for x in ("thermal.xml", "display.xml"):
    xml_switch_compat(ROOT + "/res/xml/" + x)

print("fix126: done (%d files changed)" % changed)
