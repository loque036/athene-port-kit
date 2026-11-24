#!/usr/bin/env python3
# local (142): port device/motorola/athene/MotoActions to SettingsLib, like MotoSettings in (126).
# - Both screens (Ambient display = DozePreferenceActivity, Moto Actions gestures =
#   ActionsPreferenceActivity) were android.preference.PreferenceActivity with a plain
#   DeviceDefault theme: on A15+ edge-to-edge the first row sits under the title bar, no cards,
#   old switches. Now CollapsingToolbarBaseActivity + SettingsBasePreferenceFragment
#   (expressive theme on v36+), SwitchPreferenceCompat.
# - The gestures screen (camera twist, chop-chop torch, hand wave silencer, flip to mute, lift to
#   silence) was reached through Lineage Settings' config_customGesturesPackage, which LOS 24 no
#   longer has: the screen could not be opened at all. Inject it into Settings > System > Gestures
#   (EXTRA_SETTINGS tile, category ia.gestures).
# - The fingerprint category is hidden when the phone has no fingerprint nodes (XT1622).
# Idempotent: only writes when content differs.
import os, re

ROOT = "/src/device/motorola/athene/MotoActions"
PKG = ROOT + "/src/com/moto/actions"
LICENSE = """/*
 * Copyright (C) 2016 The CyanogenMod Project
 * Copyright (C) 2017 The LineageOS Project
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
"""

FILES = {}

FILES[ROOT + "/Android.bp"] = """// local (142): converted from Android.mk to use SettingsLib
android_app {
    name: "MotoActions",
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
<!-- local (142): SettingsLib based theme -->
<resources>
    <style name="MotoActions" parent="@style/Theme.SubSettingsBase" />
</resources>
"""

FILES[ROOT + "/res/values-v36/styles.xml"] = """<?xml version="1.0" encoding="utf-8"?>
<!-- local (142): expressive SettingsLib theme on Android 16+ -->
<resources>
    <style name="MotoActions" parent="@style/Theme.SubSettingsBase.Expressive" />
</resources>
"""

ACTIVITY = LICENSE + """
package com.moto.actions;

import android.os.Bundle;

import com.android.settingslib.collapsingtoolbar.CollapsingToolbarBaseActivity;

// local (142): SettingsLib collapsing toolbar instead of PreferenceActivity
public class %(cls)s extends CollapsingToolbarBaseActivity {

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        if (savedInstanceState == null) {
            getSupportFragmentManager().beginTransaction()
                .replace(com.android.settingslib.collapsingtoolbar.R.id.content_frame,
                        new %(frag)s())
                .commit();
        }
    }
}
"""

FILES[PKG + "/DozePreferenceActivity.java"] = ACTIVITY % {
    "cls": "DozePreferenceActivity", "frag": "DozePreferenceFragment"}
FILES[PKG + "/ActionsPreferenceActivity.java"] = ACTIVITY % {
    "cls": "ActionsPreferenceActivity", "frag": "ActionsPreferenceFragment"}

FILES[PKG + "/DozePreferenceFragment.java"] = LICENSE + """
package com.moto.actions;

import android.os.Bundle;
import android.provider.Settings;

import androidx.preference.TwoStatePreference;

import com.android.settingslib.widget.SettingsBasePreferenceFragment;

// local (142): was a nested androidx PreferenceFragment in DozePreferenceActivity
public class DozePreferenceFragment extends SettingsBasePreferenceFragment {
    private static final String KEY_AMBIENT_DISPLAY_ENABLE = "doze_enabled";

    @Override
    public void onCreatePreferences(Bundle savedInstanceState, String rootKey) {
        addPreferencesFromResource(R.xml.doze_panel);

        TwoStatePreference ambient = findPreference(KEY_AMBIENT_DISPLAY_ENABLE);
        if (ambient == null) return;
        // Read from DOZE_ENABLED secure setting
        ambient.setChecked(MotoActionsSettings.isDozeEnabled(
                requireActivity().getContentResolver()));
        ambient.setOnPreferenceChangeListener((preference, newValue) ->
                Settings.Secure.putInt(requireContext().getContentResolver(),
                        Settings.Secure.DOZE_ENABLED, (Boolean) newValue ? 1 : 0));
    }
}
"""

FILES[PKG + "/ActionsPreferenceFragment.java"] = LICENSE + """
package com.moto.actions;

import android.app.AlertDialog;
import android.app.NotificationManager;
import android.content.Context;
import android.content.Intent;
import android.os.Bundle;
import android.text.TextUtils;

import androidx.preference.Preference;
import androidx.preference.PreferenceCategory;
import androidx.preference.TwoStatePreference;

import com.android.settingslib.widget.SettingsBasePreferenceFragment;

import java.io.File;

import com.moto.actions.actions.Constants;
import com.moto.actions.utils.FileUtils;

// local (142): SettingsBasePreferenceFragment (expressive cards on v36+)
public class ActionsPreferenceFragment extends SettingsBasePreferenceFragment {
    private static final String KEY_FP_CATEGORY = "fp_key";

    private TwoStatePreference mFlipPref;
    private NotificationManager mNotificationManager;
    private boolean mFlipClick = false;

    @Override
    public void onCreatePreferences(Bundle savedInstanceState, String rootKey) {
        addPreferencesFromResource(R.xml.actions_panel);
        initNodePreferences();

        mNotificationManager = (NotificationManager)
                requireActivity().getSystemService(Context.NOTIFICATION_SERVICE);

        mFlipPref = findPreference("gesture_flip_to_mute");
        if (mFlipPref != null) {
            mFlipPref.setOnPreferenceClickListener(preference -> {
                if (!mNotificationManager.isNotificationPolicyAccessGranted()) {
                    mFlipPref.setChecked(false);
                    new AlertDialog.Builder(requireContext())
                        .setTitle(getString(R.string.flip_to_mute_title))
                        .setMessage(getString(R.string.dnd_access))
                        .setNegativeButton(android.R.string.cancel, null)
                        .setPositiveButton(android.R.string.ok, (dialog, which) -> {
                            mFlipClick = true;
                            startActivity(new Intent(
                                android.provider.Settings.ACTION_NOTIFICATION_POLICY_ACCESS_SETTINGS));
                        }).show();
                }
                return true;
            });
            // Users may deny DND access after giving it
            if (!mNotificationManager.isNotificationPolicyAccessGranted()) {
                mFlipPref.setChecked(false);
            }
        }
    }

    private void initNodePreferences() {
        for (String pref : Constants.sBooleanNodePreferenceMap.keySet()) {
            Preference p = findPreference(pref);
            if (!(p instanceof TwoStatePreference)) continue;
            TwoStatePreference b = (TwoStatePreference) p;

            b.setOnPreferenceChangeListener((preference, newValue) -> {
                String node = Constants.sBooleanNodePreferenceMap.get(preference.getKey());
                if (TextUtils.isEmpty(node)) return false;
                boolean value = (Boolean) newValue;
                FileUtils.writeLine(node, value ? "1" : "0");
                Preference home = findPreference(Constants.FP_HOME_KEY);
                Preference wakeup = findPreference(Constants.FP_HOME_WAKEUP_KEY);
                Preference sleep = findPreference(Constants.FP_HOME_SLEEP_KEY);
                String key = preference.getKey();
                if ((key.equals(Constants.FP_HOME_WAKEUP_KEY)
                        || key.equals(Constants.FP_HOME_SLEEP_KEY)) && home != null) {
                    home.setEnabled(!value);
                }
                if (key.equals(Constants.FP_HOME_KEY)) {
                    if (wakeup != null) wakeup.setEnabled(!value);
                    if (sleep != null) sleep.setEnabled(!value);
                }
                return true;
            });

            String node = Constants.sBooleanNodePreferenceMap.get(pref);
            if (!TextUtils.isEmpty(node) && new File(node).exists()) {
                b.setChecked("1".equals(FileUtils.readOneLine(node)));
            } else {
                b.setEnabled(false);
            }
        }

        // No fingerprint sensor (XT1622): hide the category instead of three dead switches.
        PreferenceCategory fp = findPreference(KEY_FP_CATEGORY);
        if (fp != null) {
            boolean any = false;
            for (int i = 0; i < fp.getPreferenceCount(); i++) {
                if (fp.getPreference(i).isEnabled()) any = true;
            }
            if (!any) getPreferenceScreen().removePreference(fp);
        }
    }

    @Override
    public void onResume() {
        super.onResume();
        if (mFlipPref != null && mNotificationManager.isNotificationPolicyAccessGranted()
                && mFlipClick) {
            mFlipPref.setChecked(true);
        }
    }
}
"""

OLD_ACTIONS = """        <activity
            android:name=".ActionsPreferenceActivity"
            android:label="@string/moto_actions_title"
            android:summary="@string/screen_gestures_panel_summary"
            android:theme="@style/MotoActions">
        </activity>"""
NEW_ACTIONS = """        <!-- local (142): LOS 24 Settings has no config_customGesturesPackage any more;
             show the gestures screen as a tile in Settings > System > Gestures -->
        <activity android:exported="true"
            android:name=".ActionsPreferenceActivity"
            android:label="@string/moto_actions_title"
            android:theme="@style/MotoActions">
            <intent-filter>
                <action android:name="com.android.settings.action.EXTRA_SETTINGS" />
            </intent-filter>
            <meta-data
                android:name="com.android.settings.category"
                android:value="com.android.settings.category.ia.gestures" />
            <meta-data
                android:name="com.android.settings.summary"
                android:resource="@string/screen_gestures_panel_summary" />
        </activity>"""


def write(path, content):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    old = open(path).read() if os.path.exists(path) else None
    if old != content:
        with open(path, "w") as f:
            f.write(content)
        print("fix142: wrote " + path)
        return 1
    return 0


changed = 0
for path, content in FILES.items():
    changed += write(path, content)

# Keep the file (older athene-local.sh lines sed it under set -e) but empty it,
# so Android.bp is the only definition of MotoActions.
changed += write(ROOT + "/Android.mk", "# local (142): MotoActions is built from Android.bp\n")

man = ROOT + "/AndroidManifest.xml"
s = open(man).read()
if "local (142)" not in s:
    if s.count(OLD_ACTIONS) != 1:
        print("!!! PATCH FAILED: (142) ActionsPreferenceActivity block in " + man)
    else:
        changed += write(man, s.replace(OLD_ACTIONS, NEW_ACTIONS))

for x in ("doze_panel.xml", "actions_panel.xml"):
    p = ROOT + "/res/xml/" + x
    s = open(p).read()
    n = re.sub(r"<SwitchPreference(\s)", r"<SwitchPreferenceCompat\1", s)
    n = n.replace("</SwitchPreference>", "</SwitchPreferenceCompat>")
    changed += write(p, n)

print("fix142: done (%d files changed)" % changed)
