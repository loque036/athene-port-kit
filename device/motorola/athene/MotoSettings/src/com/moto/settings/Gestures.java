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
import android.content.Intent;
import android.content.SharedPreferences;
import android.hardware.Sensor;
import android.hardware.SensorEvent;
import android.hardware.SensorEventListener;
import android.hardware.SensorManager;
import android.media.AudioManager;
import android.os.Handler;
import android.os.PowerManager;
import android.os.UserHandle;
import android.os.Vibrator;
import android.preference.PreferenceManager;
import android.util.Log;

/** Moto Actions of the LineageOS builds, rewritten for Android 4.4. */
final class Gestures implements SensorEventListener,
        SharedPreferences.OnSharedPreferenceChangeListener {
    static final String KEY_CHOP_CHOP = "gesture_chop_chop";
    static final String KEY_FLIP = "gesture_flip_to_mute";
    private static final String KEY_SAVED_RINGER = "saved_ringer_mode";
    private static final String TAG = "MotoSettings";

    // sensor types of Motorola's sensor hub
    private static final int TYPE_FLAT_DOWN = 65538;
    private static final int TYPE_STOWED = 65539;
    private static final int TYPE_CHOP_CHOP = 65546;

    private static final int PROXIMITY_WAIT_MS = 300;

    private final Context mContext;
    private final SensorManager mSensors;
    private final AudioManager mAudio;
    private final Vibrator mVibrator;
    private final PowerManager.WakeLock mWakeLock;
    private final SharedPreferences mPrefs;
    private final Handler mHandler = new Handler();

    private boolean mChopChopOn;
    private boolean mFlipOn;
    private boolean mFlatDown;
    private boolean mStowed;
    private boolean mCheckingProximity;

    private final Runnable mToggleTorch = new Runnable() {
        @Override
        public void run() {
            stopProximity();
            mVibrator.vibrate(250);
            mContext.sendBroadcastAsUser(
                    new Intent("net.cactii.flash2.TOGGLE_FLASHLIGHT"), UserHandle.CURRENT);
        }
    };

    Gestures(Context context) {
        mContext = context;
        mSensors = (SensorManager) context.getSystemService(Context.SENSOR_SERVICE);
        mAudio = (AudioManager) context.getSystemService(Context.AUDIO_SERVICE);
        mVibrator = (Vibrator) context.getSystemService(Context.VIBRATOR_SERVICE);
        mWakeLock = ((PowerManager) context.getSystemService(Context.POWER_SERVICE))
                .newWakeLock(PowerManager.PARTIAL_WAKE_LOCK, TAG);
        mPrefs = PreferenceManager.getDefaultSharedPreferences(context);
    }

    void start() {
        mPrefs.registerOnSharedPreferenceChangeListener(this);
        update();
    }

    @Override
    public void onSharedPreferenceChanged(SharedPreferences prefs, String key) {
        if (KEY_CHOP_CHOP.equals(key) || KEY_FLIP.equals(key)) {
            update();
        }
    }

    private void update() {
        boolean chopChop = mPrefs.getBoolean(KEY_CHOP_CHOP, true);
        boolean flip = mPrefs.getBoolean(KEY_FLIP, false);

        if (chopChop != mChopChopOn) {
            mChopChopOn = chopChop;
            listen(TYPE_CHOP_CHOP, chopChop);
        }
        if (flip != mFlipOn) {
            mFlipOn = flip;
            mFlatDown = mStowed = false;
            listen(TYPE_FLAT_DOWN, flip);
            listen(TYPE_STOWED, flip);
        }
        if (!flip) {
            restoreRinger();
        }
    }

    private void listen(int type, boolean on) {
        Sensor sensor = mSensors.getDefaultSensor(type);
        if (sensor == null) {
            Log.e(TAG, "No sensor of type " + type);
        } else if (on) {
            mSensors.registerListener(this, sensor, SensorManager.SENSOR_DELAY_NORMAL);
        } else {
            mSensors.unregisterListener(this, sensor);
        }
    }

    @Override
    public void onSensorChanged(SensorEvent event) {
        switch (event.sensor.getType()) {
            case TYPE_CHOP_CHOP:
                onChopChop();
                break;
            case Sensor.TYPE_PROXIMITY:
                if (mCheckingProximity) {
                    mHandler.removeCallbacks(mToggleTorch);
                    if (event.values[0] < event.sensor.getMaximumRange()) {
                        stopProximity();        // in a pocket or bag
                    } else {
                        mToggleTorch.run();
                    }
                }
                break;
            case TYPE_FLAT_DOWN:
                mFlatDown = event.values[0] != 0;
                onFlip();
                break;
            case TYPE_STOWED:
                mStowed = event.values[0] != 0;
                onFlip();
                break;
        }
    }

    @Override
    public void onAccuracyChanged(Sensor sensor, int accuracy) {
    }

    /** The proximity sensor is on only for this check, not all the time. */
    private void onChopChop() {
        if (mCheckingProximity) {
            return;
        }
        mWakeLock.acquire(2000);
        mCheckingProximity = true;
        listen(Sensor.TYPE_PROXIMITY, true);
        mHandler.postDelayed(mToggleTorch, PROXIMITY_WAIT_MS);
    }

    private void stopProximity() {
        if (mCheckingProximity) {
            mCheckingProximity = false;
            listen(Sensor.TYPE_PROXIMITY, false);
        }
    }

    private void onFlip() {
        if (mFlatDown && mStowed) {
            int mode = mAudio.getRingerMode();
            if (!mPrefs.contains(KEY_SAVED_RINGER) && mode != AudioManager.RINGER_MODE_SILENT) {
                mPrefs.edit().putInt(KEY_SAVED_RINGER, mode).apply();
                mAudio.setRingerMode(AudioManager.RINGER_MODE_SILENT);
            }
        } else if (!mFlatDown) {
            restoreRinger();
        }
    }

    /** The old mode is kept in the settings, so a restart while face down does not lose it. */
    private void restoreRinger() {
        if (!mPrefs.contains(KEY_SAVED_RINGER)) {
            return;
        }
        int mode = mPrefs.getInt(KEY_SAVED_RINGER, AudioManager.RINGER_MODE_NORMAL);
        mPrefs.edit().remove(KEY_SAVED_RINGER).apply();
        if (mAudio.getRingerMode() == AudioManager.RINGER_MODE_SILENT) {
            mAudio.setRingerMode(mode);
        }
    }
}
