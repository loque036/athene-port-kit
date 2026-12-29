/*
 * Copyright (C) 2015 Motorola Mobility
 *
 * Copyright (C) 2008 The Android Open Source Project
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

#ifndef SENSORLIST_H
#define SENSORLIST_H

#include <float.h>
#include <limits.h>

#include <hardware/sensors.h>
#include "mot_sensorhub_stml0xx.h"

#include "Sensors.h"

#define ACCEL_MAX_DELAY_US  200000
#define ACCEL_MIN_DELAY_US  10000

#define GYRO_MAX_DELAY_US   200000
#define GYRO_MIN_DELAY_US   5000

#define MAG_MAX_DELAY_US    200000
#define MAG_MIN_DELAY_US    20000

#define FUSION_MAX_DELAY_US 10000

// What newer Android versions keep in sensor_t. Android 4.4 gets the part it knows, see SensorList.cpp
struct moto_sensor_t {
    const char* name;
    const char* vendor;
    int version;
    int handle;
    int type;
    float maxRange;
    float resolution;
    float power;
    int32_t minDelay;
    int32_t maxDelay;
    uint32_t flags;
};
#define SENSOR_FLAG_WAKE_UP                 0x1
#define SENSOR_FLAG_CONTINUOUS_MODE         0x0
#define SENSOR_FLAG_ON_CHANGE_MODE          0x2
#define SENSOR_FLAG_ONE_SHOT_MODE           0x4
#define SENSOR_FLAG_SPECIAL_REPORTING_MODE  0x6
#define REPORTING_MODE_MASK                 0xE

extern const struct moto_sensor_t sMotoSensors[];
extern const unsigned int sSensorCount;
const struct moto_sensor_t* findSensor(int handle);
const struct sensor_t* getSensorList();
#endif // SENSORLIST_H

