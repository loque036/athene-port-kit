/*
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

package com.moto.actions.actions;

import android.content.Context;
import android.hardware.camera2.CameraAccessException;
import android.hardware.camera2.CameraCharacteristics;
import android.hardware.camera2.CameraManager;
import android.os.Handler;
import android.os.Looper;
import android.os.Vibrator;
import android.util.Log;

import com.moto.actions.SensorAction;

// local (214): toggle the flashlight through the camera service (CameraManager.setTorchMode)
// instead of writing the LED sysfs nodes. Those nodes belong to the camera HAL now (168, 171), so
// the direct write failed with EACCES and Moto Actions crashed on every chop-chop. Going through
// the camera service also keeps the quick settings tile and its brightness level in sync.
// MotoActionsSettings creates a new TorchAction for every chop-chop, so the state is static and
// the torch callback is registered once.
public class TorchAction implements SensorAction {
    private static final String TAG = "MotoActions";

    private static String sRearCameraId;
    private static boolean sInitialized;
    private static volatile boolean sTorchEnabled;

    private final CameraManager mCameraManager;
    private final Vibrator mVibrator;

    public TorchAction(Context context) {
        Context app = context.getApplicationContext() != null
                ? context.getApplicationContext() : context;
        mCameraManager = app.getSystemService(CameraManager.class);
        mVibrator = app.getSystemService(Vibrator.class);
        init(mCameraManager);
    }

    private static synchronized void init(CameraManager cm) {
        if (sInitialized) {
            return;
        }
        sInitialized = true;
        try {
            for (String id : cm.getCameraIdList()) {
                CameraCharacteristics c = cm.getCameraCharacteristics(id);
                Boolean flash = c.get(CameraCharacteristics.FLASH_INFO_AVAILABLE);
                Integer facing = c.get(CameraCharacteristics.LENS_FACING);
                if (Boolean.TRUE.equals(flash) && facing != null
                        && facing == CameraCharacteristics.LENS_FACING_BACK) {
                    sRearCameraId = id;
                    break;
                }
            }
        } catch (CameraAccessException | RuntimeException e) {
            Log.e(TAG, "Can't find a camera with a flashlight", e);
        }
        if (sRearCameraId == null) {
            sInitialized = false; // try again next time
            return;
        }
        cm.registerTorchCallback(new CameraManager.TorchCallback() {
            @Override
            public void onTorchModeChanged(String cameraId, boolean enabled) {
                if (cameraId.equals(sRearCameraId)) {
                    sTorchEnabled = enabled;
                }
            }

            @Override
            public void onTorchModeUnavailable(String cameraId) {
                if (cameraId.equals(sRearCameraId)) {
                    sTorchEnabled = false;
                }
            }
        }, new Handler(Looper.getMainLooper()));
    }

    @Override
    public void action() {
        mVibrator.vibrate(250);
        if (sRearCameraId == null) {
            Log.e(TAG, "No camera with a flashlight");
            return;
        }
        try {
            mCameraManager.setTorchMode(sRearCameraId, !sTorchEnabled);
        } catch (CameraAccessException | RuntimeException e) {
            // e.g. the camera is in use by an app: the flashlight is unavailable then
            Log.e(TAG, "Can't toggle the flashlight", e);
        }
    }
}
