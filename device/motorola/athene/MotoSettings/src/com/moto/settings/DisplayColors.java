/*
 * Copyright (C) 2015-2016 The CyanogenMod Project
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

package com.moto.settings;

import android.content.Context;
import android.preference.PreferenceManager;
import android.util.Log;

import java.io.FileWriter;
import java.io.IOException;

final class DisplayColors {
    static final String KEY_BURNIN = "display_burnin";
    private static final String NODE_KCAL = "/sys/devices/platform/kcal_ctrl.0/kcal";

    static void apply(Context context) {
        apply(PreferenceManager.getDefaultSharedPreferences(context).getBoolean(KEY_BURNIN, false));
    }

    static void apply(boolean limit) {
        // same values as Moto Settings in LineageOS
        try {
            FileWriter node = new FileWriter(NODE_KCAL);
            try {
                node.write(limit ? "180 180 180" : "256 256 256");
            } finally {
                node.close();
            }
        } catch (IOException e) {
            Log.e("MotoSettings", "Could not set the colour limits", e);
        }
    }

    private DisplayColors() {
    }
}
