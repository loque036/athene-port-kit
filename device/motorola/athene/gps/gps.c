/*
 * Copyright (C) 2026 loque036
 * SPDX-License-Identifier: Apache-2.0
 *
 * GPS of the Moto G4 for Android 4.4.
 *
 * The receiver is part of the modem and is used through the modem's location
 * service (QMI service 16). This driver talks to it directly over the kernel's
 * message router, without Qualcomm's closed QMI libraries. The message formats are
 * those of hardware/qcom/gps/loc_api/loc_api_v02 (BSD, Code Aurora Forum).
 */
#include <errno.h>
#include <poll.h>
#include <pthread.h>
#include <stdint.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
#include <unistd.h>
#include <sys/ioctl.h>
#include <sys/socket.h>
#include <sys/time.h>

#include <linux/msm_ipc.h>

#define LOG_TAG "gps_athene"
#include <cutils/log.h>
#include <hardware/gps.h>

#define SERVICE_LOC             16

#define LOC_REG_EVENTS          0x21
#define LOC_START               0x22
#define LOC_STOP                0x23
#define LOC_POSITION            0x24
#define LOC_SATELLITES          0x25
#define LOC_NMEA                0x26
#define LOC_TIME_WANTED         0x28
#define LOC_ORBITS_WANTED       0x29
#define LOC_ENGINE_STATE        0x2b
#define LOC_INJECT_ORBITS       0x35
#define LOC_INJECT_TIME         0x38
#define LOC_DELETE_DATA         0x44
#define LOC_SET_MODE            0x4a

/* position, satellites, NMEA, time wanted, orbits wanted, engine state */
#define EVENTS                  (0x01 | 0x02 | 0x04 | 0x10 | 0x20 | 0x80)

#define MODE_STANDALONE         4
#define SYSTEM_GPS              1
#define SYSTEM_SBAS             3
#define SYSTEM_GLONASS          5
#define SV_TRACK                3
#define ORBITS_PART             1024
#define ORBITS_MAX              (512 * 1024)
#define SESSION                 1

struct message {
    uint8_t data[ORBITS_PART + 64];
    int len;
};

static GpsCallbacks callbacks;
static GpsXtraCallbacks xtra_callbacks;

static pthread_mutex_t lock = PTHREAD_MUTEX_INITIALIZER;       /* state below */
static pthread_mutex_t request_lock = PTHREAD_MUTEX_INITIALIZER; /* one request at a time */
static pthread_cond_t answered = PTHREAD_COND_INITIALIZER;
static int sock = -1;
static struct sockaddr_msm_ipc modem;
static uint16_t transaction;
static int waiting_for = -1, wait_error;
static int orbits_status = -1;
static int started, thread_running, engine_on;
static uint32_t interval_ms = 1000;

/* ---- messages ---- */

static void begin(struct message *m, uint16_t id)
{
    memset(m->data, 0, 7);
    m->data[3] = id & 0xff;
    m->data[4] = id >> 8;
    m->len = 7;
}

static void add(struct message *m, uint8_t type, const void *value, int len)
{
    m->data[m->len++] = type;
    m->data[m->len++] = len & 0xff;
    m->data[m->len++] = len >> 8;
    memcpy(m->data + m->len, value, len);
    m->len += len;
}

static void add8(struct message *m, uint8_t type, uint8_t v) { add(m, type, &v, 1); }
static void add16(struct message *m, uint8_t type, uint16_t v) { add(m, type, &v, 2); }
static void add32(struct message *m, uint8_t type, uint32_t v) { add(m, type, &v, 4); }
static void add64(struct message *m, uint8_t type, uint64_t v) { add(m, type, &v, 8); }

/* Copies the value of a field; returns 1 when it is there and long enough */
static int get(const uint8_t *p, int len, uint8_t type, void *value, int size)
{
    while (len >= 3) {
        int l = p[1] | p[2] << 8;
        if (l > len - 3)
            return 0;
        if (p[0] == type) {
            if (l < size)
                return 0;
            memcpy(value, p + 3, size);
            return 1;
        }
        p += 3 + l;
        len -= 3 + l;
    }
    return 0;
}

static const uint8_t *field(const uint8_t *p, int len, uint8_t type, int *size)
{
    while (len >= 3) {
        int l = p[1] | p[2] << 8;
        if (l > len - 3)
            return NULL;
        if (p[0] == type) {
            *size = l;
            return p + 3;
        }
        p += 3 + l;
        len -= 3 + l;
    }
    return NULL;
}

static void deadline(struct timespec *ts, int seconds)
{
    struct timeval now;
    gettimeofday(&now, NULL);
    ts->tv_sec = now.tv_sec + seconds;
    ts->tv_nsec = now.tv_usec * 1000;
}

/* Sends a request and waits for the answer: 0, a QMI error, or -1 */
static int request(struct message *m)
{
    struct timespec until;
    int body, ret = -1;

    pthread_mutex_lock(&request_lock);
    pthread_mutex_lock(&lock);
    if (sock < 0)
        goto out;
    if (!++transaction)
        transaction = 1;
    body = m->len - 7;
    m->data[1] = transaction & 0xff;
    m->data[2] = transaction >> 8;
    m->data[5] = body & 0xff;
    m->data[6] = body >> 8;
    waiting_for = transaction;
    if (sendto(sock, m->data, m->len, 0, (struct sockaddr *)&modem, sizeof(modem)) < 0) {
        ALOGE("cannot send %#x: %s", m->data[3], strerror(errno));
        goto out;
    }
    deadline(&until, 5);
    while (waiting_for >= 0)
        if (pthread_cond_timedwait(&answered, &lock, &until) == ETIMEDOUT)
            break;
    if (waiting_for < 0)
        ret = wait_error;
    if (ret)
        ALOGE("request %#x: %s (%d)", m->data[3], ret < 0 ? "no answer" : "refused", ret);
out:
    waiting_for = -1;
    pthread_mutex_unlock(&lock);
    pthread_mutex_unlock(&request_lock);
    return ret;
}

/* ---- events from the modem ---- */

static void on_position(const uint8_t *p, int len)
{
    GpsLocation loc;
    uint32_t status = 2;
    double d;
    float f, minor, major;
    uint64_t utc;

    get(p, len, 0x01, &status, 4);
    if (status)                 /* unfinished ones start at a made-up place, 7000 km wrong */
        return;
    memset(&loc, 0, sizeof(loc));
    loc.size = sizeof(loc);
    if (!get(p, len, 0x10, &loc.latitude, 8) || !get(p, len, 0x11, &d, 8))
        return;
    loc.longitude = d;
    loc.flags = GPS_LOCATION_HAS_LAT_LONG;
    if (get(p, len, 0x12, &f, 4)) {
        loc.accuracy = f;
        loc.flags |= GPS_LOCATION_HAS_ACCURACY;
    } else if (get(p, len, 0x13, &minor, 4) && get(p, len, 0x14, &major, 4)) {
        loc.accuracy = major;
        loc.flags |= GPS_LOCATION_HAS_ACCURACY;
    }
    if (get(p, len, 0x18, &f, 4)) {
        loc.speed = f;
        loc.flags |= GPS_LOCATION_HAS_SPEED;
    }
    if (get(p, len, 0x1a, &f, 4)) {
        loc.altitude = f;
        loc.flags |= GPS_LOCATION_HAS_ALTITUDE;
    }
    if (get(p, len, 0x20, &f, 4)) {
        loc.bearing = f;
        loc.flags |= GPS_LOCATION_HAS_BEARING;
    }
    if (get(p, len, 0x25, &utc, 8))
        loc.timestamp = utc;
    if (callbacks.location_cb)
        callbacks.location_cb(&loc);
}

static void on_satellites(const uint8_t *p, int len)
{
    GpsSvStatus st;
    const uint8_t *v;
    int i, count, size = 0;

    memset(&st, 0, sizeof(st));
    st.size = sizeof(st);
    v = field(p, len, 0x10, &size);
    count = v && size > 0 ? v[0] : 0;
    /* packed: valid mask 4, system 4, id 2, health 1, status 4, data 1, elevation 4,
     * azimuth 4, signal 4 */
    for (i = 0; i < count && 1 + (i + 1) * 28 <= size && st.num_svs < GPS_MAX_SVS; i++) {
        const uint8_t *s = v + 1 + i * 28;
        GpsSvInfo *sv = &st.sv_list[st.num_svs];
        uint32_t valid, system, state;
        uint16_t id;

        memcpy(&valid, s, 4);
        memcpy(&system, s + 4, 4);
        memcpy(&id, s + 8, 2);
        memcpy(&state, s + 11, 4);
        if ((valid & 3) != 3 || !id)
            continue;
        sv->size = sizeof(*sv);
        sv->prn = id;
        if (valid & 0x20)
            memcpy(&sv->elevation, s + 16, 4);
        if (valid & 0x40)
            memcpy(&sv->azimuth, s + 20, 4);
        if (valid & 0x80)
            memcpy(&sv->snr, s + 24, 4);
        if (system == SYSTEM_GPS && id <= 32) {
            uint32_t bit = 1u << (id - 1);
            if ((valid & 0x10) && (s[15] & 1))
                st.ephemeris_mask |= bit;
            if ((valid & 0x10) && (s[15] & 2))
                st.almanac_mask |= bit;
            if ((valid & 0x08) && state == SV_TRACK)
                st.used_in_fix_mask |= bit;
        }
        st.num_svs++;
    }
    if (callbacks.sv_status_cb)
        callbacks.sv_status_cb(&st);
}

static void on_nmea(const uint8_t *p, int len)
{
    char text[256];
    const uint8_t *v;
    struct timeval now;
    int size;

    v = field(p, len, 0x01, &size);
    if (!v || size <= 0 || !callbacks.nmea_cb)
        return;
    if (size > (int)sizeof(text) - 1)
        size = sizeof(text) - 1;
    memcpy(text, v, size);
    text[size] = 0;
    gettimeofday(&now, NULL);
    callbacks.nmea_cb(now.tv_sec * 1000LL + now.tv_usec / 1000, text, strlen(text));
}

static void report_status(GpsStatusValue value)
{
    GpsStatus st;
    st.size = sizeof(st);
    st.status = value;
    if (callbacks.status_cb)
        callbacks.status_cb(&st);
}

static void on_event(int id, const uint8_t *p, int len)
{
    uint32_t v = 0;

    switch (id) {
    case LOC_POSITION:
        on_position(p, len);
        break;
    case LOC_SATELLITES:
        on_satellites(p, len);
        break;
    case LOC_NMEA:
        on_nmea(p, len);
        break;
    case LOC_ENGINE_STATE:
        get(p, len, 0x01, &v, 4);
        if ((v == 1) != engine_on) {
            engine_on = v == 1;
            report_status(engine_on ? GPS_STATUS_ENGINE_ON : GPS_STATUS_ENGINE_OFF);
        }
        break;
    case LOC_TIME_WANTED:
        if (callbacks.request_utc_time_cb)
            callbacks.request_utc_time_cb();
        break;
    case LOC_ORBITS_WANTED:
        if (xtra_callbacks.download_request_cb)
            xtra_callbacks.download_request_cb();
        break;
    case LOC_INJECT_ORBITS:
        get(p, len, 0x01, &v, 4);
        pthread_mutex_lock(&lock);
        orbits_status = v;
        pthread_cond_broadcast(&answered);
        pthread_mutex_unlock(&lock);
        break;
    }
}

/* ---- connection ---- */

static int find_service(int s)
{
    union {
        struct server_lookup_args args;
        uint8_t space[sizeof(struct server_lookup_args) + sizeof(struct msm_ipc_server_info)];
    } u;

    memset(&u, 0, sizeof(u));
    u.args.port_name.service = SERVICE_LOC;
    u.args.num_entries_in_array = 1;
    if (ioctl(s, IPC_ROUTER_IOCTL_LOOKUP_SERVER, &u) < 0 || u.args.num_entries_found < 1)
        return -1;
    memset(&modem, 0, sizeof(modem));
    modem.family = AF_MSM_IPC;
    modem.address.addrtype = MSM_IPC_ADDR_ID;
    modem.address.addr.port_addr.node_id = u.args.srv_info[0].node_id;
    modem.address.addr.port_addr.port_id = u.args.srv_info[0].port_id;
    return 0;
}

static int send_start(void)
{
    struct message m;

    begin(&m, LOC_START);
    add8(&m, 0x01, SESSION);
    add32(&m, 0x10, 1);         /* periodic */
    add32(&m, 0x11, 3);         /* high accuracy */
    add32(&m, 0x12, 1);         /* unfinished ones too: without them the receiver stays off */
    add32(&m, 0x13, interval_ms);
    return request(&m);
}

/* Runs after every connect: requests need the reader thread, so not in it */
static void *setup(void *unused)
{
    struct message m;
    int again;

    (void)unused;
    begin(&m, LOC_REG_EVENTS);
    add64(&m, 0x01, EVENTS);
    if (!request(&m))
        ALOGI("connected to the location service");
    begin(&m, LOC_SET_MODE);
    add32(&m, 0x01, MODE_STANDALONE);
    request(&m);
    pthread_mutex_lock(&lock);
    again = started;
    pthread_mutex_unlock(&lock);
    if (again)
        send_start();
    return NULL;
}

static void reader(void *unused)
{
    static uint8_t in[8192];
    struct sockaddr_msm_ipc from;
    socklen_t fromlen;
    pthread_t t;
    int s, len, told = 0;

    (void)unused;
    for (;;) {
        s = socket(AF_MSM_IPC, SOCK_DGRAM, 0);
        if (s < 0) {
            ALOGE("no message router: %s", strerror(errno));
            return;
        }
        if (find_service(s)) {
            if (!told++)
                ALOGI("waiting for the modem");
            close(s);
            sleep(3);
            continue;
        }
        pthread_mutex_lock(&lock);
        sock = s;
        pthread_mutex_unlock(&lock);
        if (!pthread_create(&t, NULL, setup, NULL))
            pthread_detach(t);

        for (;;) {
            int id, tx;
            struct pollfd p = { s, POLLIN, 0 };

            /* A thread that waits in recvfrom() blocks every sender on this socket */
            if (poll(&p, 1, -1) < 0 && errno == EINTR)
                continue;
            fromlen = sizeof(from);
            len = recvfrom(s, in, sizeof(in), MSG_DONTWAIT, (struct sockaddr *)&from, &fromlen);
            if (len < 0 && (errno == EINTR || errno == EAGAIN || errno == ENOMSG))
                continue;
            if (len <= 0)
                break;
            if (len < 7)
                continue;
            tx = in[1] | in[2] << 8;
            id = in[3] | in[4] << 8;
            if (in[0] == 2) {
                uint16_t result[2] = { 1, 1 };
                get(in + 7, len - 7, 0x02, result, 4);
                pthread_mutex_lock(&lock);
                if (tx == waiting_for) {
                    wait_error = result[0] ? result[1] : 0;
                    waiting_for = -1;
                    pthread_cond_broadcast(&answered);
                }
                pthread_mutex_unlock(&lock);
            } else if (in[0] == 4) {
                on_event(id, in + 7, len - 7);
            }
        }
        ALOGE("lost the modem: %s", strerror(errno));
        pthread_mutex_lock(&lock);
        sock = -1;
        pthread_mutex_unlock(&lock);
        close(s);
        sleep(3);
    }
}

/* ---- Android's interface ---- */

static int gps_init(GpsCallbacks *cb)
{
    callbacks = *cb;
    if (callbacks.set_capabilities_cb)
        callbacks.set_capabilities_cb(GPS_CAPABILITY_SCHEDULING | GPS_CAPABILITY_ON_DEMAND_TIME);
    if (!thread_running) {
        thread_running = 1;
        callbacks.create_thread_cb("gps_athene", reader, NULL);
    }
    return 0;
}

static int gps_start(void)
{
    int connected;

    pthread_mutex_lock(&lock);
    started = 1;
    connected = sock >= 0;
    pthread_mutex_unlock(&lock);
    report_status(GPS_STATUS_SESSION_BEGIN);
    if (connected)              /* else it starts as soon as the modem is there */
        send_start();
    return 0;
}

static int gps_stop(void)
{
    struct message m;

    pthread_mutex_lock(&lock);
    started = 0;
    pthread_mutex_unlock(&lock);
    begin(&m, LOC_STOP);
    add8(&m, 0x01, SESSION);
    request(&m);
    report_status(GPS_STATUS_SESSION_END);
    return 0;
}

static void gps_cleanup(void)
{
}

static int gps_inject_time(GpsUtcTime utc, int64_t reference, int uncertainty)
{
    struct message m;
    struct timespec now;

    clock_gettime(7 /* CLOCK_BOOTTIME */, &now);
    utc += now.tv_sec * 1000LL + now.tv_nsec / 1000000 - reference;
    if (utc < 1577836800000LL)  /* before 2020: the clock is not set yet */
        return -1;
    begin(&m, LOC_INJECT_TIME);
    add64(&m, 0x01, utc);
    add32(&m, 0x02, uncertainty);
    return request(&m) ? -1 : 0;
}

static int gps_inject_location(double latitude, double longitude, float accuracy)
{
    (void)latitude; (void)longitude; (void)accuracy;
    return 0;
}

static void gps_delete_aiding_data(GpsAidingData flags)
{
    struct message m;

    if (flags != GPS_DELETE_ALL)
        return;
    begin(&m, LOC_DELETE_DATA);
    add8(&m, 0x01, 1);
    request(&m);
}

static int gps_set_position_mode(GpsPositionMode mode, GpsPositionRecurrence recurrence,
        uint32_t min_interval, uint32_t accuracy, uint32_t time)
{
    (void)mode; (void)recurrence; (void)accuracy; (void)time;
    interval_ms = min_interval < 1000 ? 1000 : min_interval;
    return 0;
}

static int xtra_init(GpsXtraCallbacks *cb)
{
    xtra_callbacks = *cb;
    return 0;
}

/* Predicted orbits, in parts; the modem confirms each one: 0, or why it refused */
static int send_orbits(const char *data, int length)
{
    struct message m;
    struct timespec until;
    uint8_t part[2 + ORBITS_PART];
    int i, parts = (length + ORBITS_PART - 1) / ORBITS_PART, status = 0;

    for (i = 0; i < parts && !status; i++) {
        int n = length - i * ORBITS_PART;
        if (n > ORBITS_PART)
            n = ORBITS_PART;
        part[0] = n & 0xff;
        part[1] = n >> 8;
        memcpy(part + 2, data + i * ORBITS_PART, n);
        begin(&m, LOC_INJECT_ORBITS);
        add32(&m, 0x01, length);
        add16(&m, 0x02, parts);
        add16(&m, 0x03, i + 1);
        add(&m, 0x04, part, n + 2);
        add32(&m, 0x10, 0);     /* XTRA */
        pthread_mutex_lock(&lock);
        orbits_status = -1;
        pthread_mutex_unlock(&lock);
        if (request(&m))
            return -1;
        deadline(&until, 5);
        pthread_mutex_lock(&lock);
        while (orbits_status < 0)
            if (pthread_cond_timedwait(&answered, &lock, &until) == ETIMEDOUT)
                break;
        status = orbits_status;
        pthread_mutex_unlock(&lock);
    }
    ALOGI("orbit data: %d bytes, status %d", length, status);
    return status;
}

static int xtra_inject(char *data, int length)
{
    static pthread_mutex_t one_file = PTHREAD_MUTEX_INITIALIZER;
    int tries, status = -1;

    if (length <= 0 || length > ORBITS_MAX)
        return -1;
    /* A busy modem, for example right after its data was deleted, refuses good files */
    pthread_mutex_lock(&one_file);
    for (tries = 0; tries < 3 && status; tries++) {
        if (tries)
            sleep(2);
        status = send_orbits(data, length);
    }
    pthread_mutex_unlock(&one_file);
    return status ? -1 : 0;
}

static const GpsXtraInterface xtra_interface = {
    sizeof(GpsXtraInterface), xtra_init, xtra_inject,
};

static const void *gps_get_extension(const char *name)
{
    return strcmp(name, GPS_XTRA_INTERFACE) ? NULL : &xtra_interface;
}

static const GpsInterface gps_interface = {
    sizeof(GpsInterface), gps_init, gps_start, gps_stop, gps_cleanup, gps_inject_time,
    gps_inject_location, gps_delete_aiding_data, gps_set_position_mode, gps_get_extension,
};

static const GpsInterface *get_interface(struct gps_device_t *dev)
{
    (void)dev;
    return &gps_interface;
}

static int close_gps(struct hw_device_t *dev)
{
    free(dev);
    return 0;
}

static int open_gps(const struct hw_module_t *module, const char *id, struct hw_device_t **out)
{
    struct gps_device_t *dev = calloc(1, sizeof(*dev));

    (void)id;
    if (!dev)
        return -ENOMEM;
    dev->common.tag = HARDWARE_DEVICE_TAG;
    dev->common.module = (struct hw_module_t *)module;
    dev->common.close = close_gps;
    dev->get_gps_interface = get_interface;
    *out = &dev->common;
    return 0;
}

static struct hw_module_methods_t methods = { .open = open_gps };

struct hw_module_t HAL_MODULE_INFO_SYM = {
    .tag = HARDWARE_MODULE_TAG,
    .module_api_version = 1,
    .hal_api_version = 0,
    .id = GPS_HARDWARE_MODULE_ID,
    .name = "Moto G4 GPS",
    .author = "loque036",
    .methods = &methods,
};
