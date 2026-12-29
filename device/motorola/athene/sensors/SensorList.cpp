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

#include <float.h>
#include <limits.h>
#include <string.h>

#include <hardware/sensors.h>
#include "mot_sensorhub_stml0xx.h"

#include "Sensors.h"
#include "SensorList.h"

/*****************************************************************************/

/*
 * The SENSORS Module
 */

/* Accel/Gyro conditional compilation choices */
#ifdef _ENABLE_BMI160
#define VENDOR_ACCEL  "Bosch"
#define VENDOR_GYRO   "Bosch"
/* Current draw figures in mA */
#define ACCEL_MA      0.55f
#define GYRO_MA       0.90f
#endif

#if _ENABLE_KXCJ9
#define VENDOR_ACCEL  "Kionix"
/* Current draw figures in mA */
#define ACCEL_MA      0.12f
#endif

/* Vendor names */
#define VENDOR_MOT     "Motorola"
#define VENDOR_PROXALS "TAOS"

/* Range settings */
#define ACCEL_FULLSCALE_G  RANGE_G
#define GYRO_FULLSCALE_DPS (2000.f)
#define MAG_FULLSCALE_UT   (4912.f)
#define ALS_FULLSCALE_LUX  ((float)UINT16_MAX)

/* Resolution settings */
#define GYRO_QUANTIZATION_LEVELS  (INT16_MAX)
#define ALS_QUANTIZATION_LEVELS   (UINT16_MAX)
#define RV_QUANTIZATION_LEVELS    (INT16_MAX)
#define GRAV_QUANTIZATION_LEVELS  (INT16_MAX)

/* Min delays */
//ACCEL_MIN_DELAY_US is defined in SensorList.h
//GYRO_MIN_DELAY_US is defined in SensorList.h
//MAG_MIN_DELAY_US is defined in SensorList.h
#define STEP_MIN_DELAY_US  1000000 /* 1 sec */

/* Max delays */
//ACCEL_MAX_DELAY_US is defined in SensorList.h
//GYRO_MAX_DELAY_US is defined in SensorList.h
//MAG_MAX_DELAY_US is defined in SensorList.h
//FUSION_MAX_DELAY_US is defined in SensorList.h
#define STEP_MAX_DELAY_US   0

/* Various current draw figures in mA */
#define MAG_MA    0.10f
#define ALS_MA    0.25f
#define PROX_MA   0.0467f /* 100mA (LED drive) * (7us/pulse * 4 pulses)/60ms */

/* Estimated algorithm current draw in mA*/
#define ORIENT_ALGO_MA    1.0f
#define CAM_ACT_ALGO_MA   1.0f
#define CHOP_CHOP_ALGO_MA 1.0f
#define LIFT_ALGO_MA      1.0f
#define MOT_GAMERV_MA     1.0f
#define MOT_LAGRAV_MA     1.0f
#define GLANCE_ALGO_MA    (ACCEL_MA + PROX_MA + ALS_MA)

const struct moto_sensor_t sMotoSensors[] = {
    { .name = "3-axis Accelerometer",
        .vendor = VENDOR_ACCEL,
        .version = 1,
        .handle = SENSORS_HANDLE_BASE + ID_A,
        .type = SENSOR_TYPE_ACCELEROMETER,
        .maxRange = ACCEL_FULLSCALE_G * GRAVITY_EARTH,
        .resolution = GRAVITY_EARTH / LSG,
        .power = ACCEL_MA,
        .minDelay = ACCEL_MIN_DELAY_US,
        .maxDelay = ACCEL_MAX_DELAY_US,
        .flags = SENSOR_FLAG_CONTINUOUS_MODE },
#ifdef _ENABLE_GYROSCOPE
    { .name = "3-axis Gyroscope",
        .vendor = VENDOR_GYRO,
        .version = 1,
        .handle = SENSORS_HANDLE_BASE + ID_G,
        .type = SENSOR_TYPE_GYROSCOPE,
        .maxRange = GYRO_FULLSCALE_DPS,
        .resolution = GYRO_FULLSCALE_DPS / GYRO_QUANTIZATION_LEVELS,
        .power = GYRO_MA,
        .minDelay = GYRO_MIN_DELAY_US,
        .maxDelay = GYRO_MAX_DELAY_US,
        .flags = SENSOR_FLAG_CONTINUOUS_MODE },
    { .name = "3-axis Uncalibrated Gyroscope",
        .vendor = VENDOR_GYRO,
        .version = 1,
        .handle = SENSORS_HANDLE_BASE + ID_UNCALIB_GYRO,
        .type = SENSOR_TYPE_GYROSCOPE_UNCALIBRATED,
        .maxRange = GYRO_FULLSCALE_DPS,
        .resolution = GYRO_FULLSCALE_DPS / GYRO_QUANTIZATION_LEVELS,
        .power = GYRO_MA,
        .minDelay = GYRO_MIN_DELAY_US,
        .maxDelay = GYRO_MAX_DELAY_US,
        .flags = SENSOR_FLAG_CONTINUOUS_MODE },
    { .name = "Game Rotation Vector",
        .vendor = VENDOR_MOT,
        .version = 1,
        .handle = SENSORS_HANDLE_BASE + ID_GAME_RV,
        .type = SENSOR_TYPE_GAME_ROTATION_VECTOR,
        .maxRange = 1.0f,
        .resolution = 1.0f / RV_QUANTIZATION_LEVELS,
        .power = ACCEL_MA + GYRO_MA + MOT_GAMERV_MA,
        .minDelay = GYRO_MIN_DELAY_US,
        .maxDelay = FUSION_MAX_DELAY_US,
        .flags = SENSOR_FLAG_CONTINUOUS_MODE },
    { .name = "Gravity",
        .vendor = VENDOR_MOT,
        .version = 1,
        .handle = SENSORS_HANDLE_BASE + ID_GRAVITY,
        .type = SENSOR_TYPE_GRAVITY,
        .maxRange = GRAVITY_EARTH,
        .resolution = GRAVITY_EARTH / GRAV_QUANTIZATION_LEVELS,
        .power = ACCEL_MA + GYRO_MA + MOT_LAGRAV_MA,
        .minDelay = ACCEL_MIN_DELAY_US,
        .maxDelay = FUSION_MAX_DELAY_US,
        .flags = SENSOR_FLAG_CONTINUOUS_MODE },
    { .name = "Linear Acceleration",
        .vendor = VENDOR_MOT,
        .version = 1,
        .handle = SENSORS_HANDLE_BASE+ID_LA,
        .type = SENSOR_TYPE_LINEAR_ACCELERATION,
        .maxRange = ACCEL_FULLSCALE_G * GRAVITY_EARTH,
        .resolution = GRAVITY_EARTH / LSG,
        .power = ACCEL_MA + GYRO_MA + MOT_LAGRAV_MA,
        .minDelay = ACCEL_MIN_DELAY_US,
        .maxDelay = FUSION_MAX_DELAY_US,
        .flags = SENSOR_FLAG_CONTINUOUS_MODE },
#endif /* _ENABLE_GYROSCOPE */
#ifdef _ENABLE_PEDO
    { .name = "Step Detector sensor",
        .vendor = VENDOR_ACCEL,
        .version = 1,
        .handle = SENSORS_HANDLE_BASE+ID_STEP_DETECTOR,
        .type = SENSOR_TYPE_STEP_DETECTOR,
        .maxRange = 1.0f,
        .resolution = 0,
        .power = 0,
        .minDelay = 0,
        .maxDelay = 0,
        .flags = SENSOR_FLAG_SPECIAL_REPORTING_MODE },
    { .name = "Step Counter sensor",
        .vendor = VENDOR_ACCEL,
        .version = 1,
        .handle = SENSORS_HANDLE_BASE+ID_STEP_COUNTER,
        .type = SENSOR_TYPE_STEP_COUNTER,
        .maxRange = FLT_MAX,
        .resolution = 0,
        .power = 0,
        .minDelay = STEP_MIN_DELAY_US,
        .maxDelay = STEP_MAX_DELAY_US,
        .flags = SENSOR_FLAG_ON_CHANGE_MODE },
#endif
    { .name = "Ambient Light sensor",
        .vendor = VENDOR_PROXALS,
        .version = 1,
        .handle = SENSORS_HANDLE_BASE + ID_L,
        .type = SENSOR_TYPE_LIGHT,
        .maxRange = ALS_FULLSCALE_LUX,
        .resolution = ALS_FULLSCALE_LUX / ALS_QUANTIZATION_LEVELS,
        .power = ALS_MA,
        .minDelay = 0,
        .maxDelay = 0,
        .flags = SENSOR_FLAG_ON_CHANGE_MODE },
    { .name = "Proximity sensor",
        .vendor = VENDOR_PROXALS,
        .version = 1,
        .handle = SENSORS_HANDLE_BASE + ID_P,
        .type = SENSOR_TYPE_PROXIMITY,
        .maxRange = 100.0f,
        .resolution = 100.0f,
        .power = PROX_MA,
        .minDelay = 0,
        .maxDelay = 0,
        .flags = SENSOR_FLAG_ON_CHANGE_MODE | SENSOR_FLAG_WAKE_UP },
    { .name = "Display Rotation sensor",
        .vendor = VENDOR_MOT,
        .version = 1,
        .handle = SENSORS_HANDLE_BASE + ID_DR,
        .type = SENSOR_TYPE_DISPLAY_ROTATE,
        .maxRange = 4.0f,
        .resolution = 1.0f,
        .power = ACCEL_MA,
        .minDelay = 0,
        .maxDelay = 0,
        .flags = SENSOR_FLAG_ON_CHANGE_MODE },
    { .name = "Flat Up",
        .vendor = VENDOR_MOT,
        .version = 1,
        .handle = SENSORS_HANDLE_BASE + ID_FU,
        .type = SENSOR_TYPE_FLAT_UP,
        .maxRange = 1.0f,
        .resolution = 1.0f,
        .power = ACCEL_MA,
        .minDelay = 0,
        .maxDelay = 0,
        .flags = SENSOR_FLAG_ON_CHANGE_MODE | SENSOR_FLAG_WAKE_UP },
    { .name = "Flat Down",
        .vendor = VENDOR_MOT,
        .version = 1,
        .handle = SENSORS_HANDLE_BASE + ID_FD,
        .type = SENSOR_TYPE_FLAT_DOWN,
        .maxRange = 1.0f,
        .resolution = 1.0f,
        .power = ACCEL_MA,
        .minDelay = 0,
        .maxDelay = 0,
        .flags = SENSOR_FLAG_ON_CHANGE_MODE | SENSOR_FLAG_WAKE_UP },
    { .name = "Stowed",
        .vendor = VENDOR_MOT,
        .version = 1,
        .handle = SENSORS_HANDLE_BASE + ID_S,
        .type = SENSOR_TYPE_STOWED,
        .maxRange = 1.0f,
        .resolution = 1.0f,
        .power = PROX_MA,
        .minDelay = 0,
        .maxDelay = 0,
        .flags = SENSOR_FLAG_ON_CHANGE_MODE | SENSOR_FLAG_WAKE_UP },
    { .name = "Camera Activation sensor",
        .vendor = VENDOR_MOT,
        .version = 1,
        .handle = SENSORS_HANDLE_BASE + ID_CA,
        .type = SENSOR_TYPE_CAMERA_ACTIVATE,
        .maxRange = 1.0f,
        .resolution = 1.0f,
        .power = CAM_ACT_ALGO_MA,
        .minDelay = 0,
        .maxDelay = 0,
        .flags = SENSOR_FLAG_SPECIAL_REPORTING_MODE | SENSOR_FLAG_WAKE_UP },
#ifdef _ENABLE_CHOPCHOP
    { .name = "ChopChop Gesture",
        .vendor = VENDOR_MOT,
        .version = 1,
        .handle = SENSORS_HANDLE_BASE + ID_CC,
        .type = SENSOR_TYPE_CHOPCHOP_GESTURE,
        .maxRange = 1.0f,
        .resolution = 1.0f,
        .power = CHOP_CHOP_ALGO_MA,
        .minDelay = 0,
        .maxDelay = 0,
        .flags = SENSOR_FLAG_SPECIAL_REPORTING_MODE | SENSOR_FLAG_WAKE_UP },
#endif
#ifdef _ENABLE_LIFT
    { .name = "Lift Gesture Virtual Sensor",
        .vendor = VENDOR_MOT,
        .version = 1,
        .handle = SENSORS_HANDLE_BASE + ID_LF,
        .type = SENSOR_TYPE_LIFT_GESTURE,
        .maxRange = 1.0f,
        .resolution = 1.0f,
        .power = LIFT_ALGO_MA,
        .minDelay = 0,
        .maxDelay = 0,
        .flags = SENSOR_FLAG_SPECIAL_REPORTING_MODE | SENSOR_FLAG_WAKE_UP },
#endif
    { .name = "Glance Gesture",
      .vendor = VENDOR_MOT,
      .version = 1,
      .handle = SENSORS_HANDLE_BASE+ID_GLANCE_GESTURE,
      .type = SENSOR_TYPE_GLANCE_GESTURE,
      .maxRange = 1.0f,
      .resolution = 1.0f,
      .power = GLANCE_ALGO_MA,
      .minDelay = 0,
      .maxDelay = 0,
      .flags = SENSOR_FLAG_SPECIAL_REPORTING_MODE | SENSOR_FLAG_WAKE_UP },
    { .name = "Moto Glance Gesture",
      .vendor = VENDOR_MOT,
      .version = 1,
      .handle = SENSORS_HANDLE_BASE+ID_MOTO_GLANCE_GESTURE,
      .type = SENSOR_TYPE_MOTO_GLANCE_GESTURE,
      .maxRange = 1.0f,
      .resolution = 1.0f,
      .power = GLANCE_ALGO_MA,
      .minDelay = 0,
      .maxDelay = 0,
      .flags = SENSOR_FLAG_SPECIAL_REPORTING_MODE | SENSOR_FLAG_WAKE_UP },
        };



/* Clean up definitions */
#undef VENDOR_ACCEL
#undef VENDOR_GYRO
#undef VENDOR_MAG
#undef VENDOR_MOT
#undef VENDOR_PROXALS

#undef ACCEL_MA
#undef GYRO_MA
#undef MAG_MA
#undef ALS_MA
#undef PROX_MA

#undef ORIENT_ALGO_MA
#undef CAM_ACT_ALGO_MA
#undef CHOP_CHOP_ALGO_MA
#undef LIFT_ALGO_MA
#undef MOT_GAMERV_MA
#undef MOT_LAGRAV_MA

#undef ACCEL_FULLSCALE_G
#undef GYRO_FULLSCALE_DPS
#undef MAG_FULLSCALE_UT
#undef ALS_FULLSCALE_LUX

#undef GYRO_QUANTIZATION_LEVELS
#undef ALS_QUANTIZATION_LEVELS
#undef RV_QUANTIZATION_LEVELS
#undef GRAV_QUANTIZATION_LEVELS

const unsigned int sSensorCount = sizeof(sMotoSensors) / sizeof(sMotoSensors[0]);

const struct moto_sensor_t* findSensor(int handle)
{
    for (unsigned int i = 0; i < sSensorCount; i++)
        if (sMotoSensors[i].handle == handle)
            return &sMotoSensors[i];
    return NULL;
}

const struct sensor_t* getSensorList()
{
    static struct sensor_t list[sizeof(sMotoSensors) / sizeof(sMotoSensors[0])];
    for (unsigned int i = 0; i < sSensorCount; i++) {
        list[i].name = sMotoSensors[i].name;
        list[i].vendor = sMotoSensors[i].vendor;
        list[i].version = sMotoSensors[i].version;
        list[i].handle = sMotoSensors[i].handle;
        list[i].type = sMotoSensors[i].type;
        list[i].maxRange = sMotoSensors[i].maxRange;
        list[i].resolution = sMotoSensors[i].resolution;
        list[i].power = sMotoSensors[i].power;
        list[i].minDelay = sMotoSensors[i].minDelay;
    }
    return list;
}
