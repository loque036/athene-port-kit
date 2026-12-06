/*
 * Peripheral manager client API (Qualcomm), as used by the msm8952 vendor blobs
 * (pm-proxy, libril-qc-qmi-1, liblbs_core, libsubsystem_control) and by the CAF audio HAL.
 * Values checked against the stock pm-service binary (state name table order).
 */
#ifndef ATHENE_PM_SERVICE_H
#define ATHENE_PM_SERVICE_H

#ifdef __cplusplus
extern "C" {
#endif

enum pm_event {
    EVENT_PERIPH_GOING_OFFLINE = 0,
    EVENT_PERIPH_IS_OFFLINE = 1,
    EVENT_PERIPH_GOING_ONLINE = 2,
    EVENT_PERIPH_IS_ONLINE = 3,
};

enum pm_ret {
    PM_RET_SUCCESS = 0,
    PM_RET_FAILED = -1,
    PM_RET_UNSUPPORTED = -2,
};

typedef void (*pm_client_notif_cb)(void *client_data, enum pm_event event);

int pm_client_register(pm_client_notif_cb cb, void *client_data, const char *peripheral,
                       const char *client_name, enum pm_event *state, void **handle);
int pm_client_unregister(void *handle);
int pm_client_connect(void *handle);
int pm_client_disconnect(void *handle);
int pm_client_event_acknowledge(void *handle, enum pm_event event);
int pm_show_peripherals(void);
int pm_service_shutdown(void);

#ifdef __cplusplus
}
#endif
#endif
