/*
 * local (192): open-source libperipheral_client for the Moto G4 (athene).
 *
 * The stock library talks to pm-service over binder with android::Parcel objects allocated on
 * its own stack at the 2016 size. Android 17's Parcel is larger, so every call corrupts the
 * stack and aborts ("stack corruption detected"); pm-proxy never voted and the modem was never
 * started.
 *
 * This replacement keeps the C API and drops the server: a client's vote is an open file
 * descriptor on /dev/subsys_<peripheral>. The kernel counts the openers, boots the subsystem
 * on the first open (loading its firmware) and shuts it down after the last close, which is
 * what pm-service did on behalf of its clients. Opening blocks until the subsystem is up, so
 * it runs on a thread and the client is told EVENT_PERIPH_IS_ONLINE afterwards, like the
 * stock server's callback. Subsystem restart notifications are not reported.
 */
#define LOG_TAG "PerMgrLib"

#include <dirent.h>
#include <errno.h>
#include <fcntl.h>
#include <pthread.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>

#include <log/log.h>

#include "pm-service.h"

#define MAGIC 0x504d434cu /* "PMCL" */

struct pm_client {
    unsigned magic;
    char peripheral[64];
    char name[64];
    pm_client_notif_cb cb;
    void *data;
    pthread_mutex_t lock;
    int fd;          /* vote: open /dev/subsys_<peripheral>, -1 if none */
    int connecting;  /* a vote thread is running */
    int wanted;      /* connect requested and not disconnected since */
    int refs;        /* client + running vote thread */
};

static int read_line(const char *path, char *buf, size_t len) {
    FILE *f = fopen(path, "re");
    if (!f) return -1;
    if (!fgets(buf, (int)len, f)) {
        fclose(f);
        return -1;
    }
    fclose(f);
    buf[strcspn(buf, "\r\n")] = 0;
    return 0;
}

/* EVENT_PERIPH_IS_ONLINE / IS_OFFLINE from /sys/bus/msm_subsys/devices/subsysN/{name,state} */
static enum pm_event subsys_state(const char *peripheral) {
    enum pm_event ev = EVENT_PERIPH_IS_OFFLINE;
    DIR *d = opendir("/sys/bus/msm_subsys/devices");
    struct dirent *e;
    char path[256], buf[64];
    if (!d) return ev;
    while ((e = readdir(d)) != NULL) {
        if (e->d_name[0] == '.') continue;
        snprintf(path, sizeof(path), "/sys/bus/msm_subsys/devices/%s/name", e->d_name);
        if (read_line(path, buf, sizeof(buf)) || strcmp(buf, peripheral)) continue;
        snprintf(path, sizeof(path), "/sys/bus/msm_subsys/devices/%s/state", e->d_name);
        if (!read_line(path, buf, sizeof(buf)) && !strcmp(buf, "ONLINE"))
            ev = EVENT_PERIPH_IS_ONLINE;
        break;
    }
    closedir(d);
    return ev;
}

static void put_client(struct pm_client *c) {
    int last;
    pthread_mutex_lock(&c->lock);
    last = (--c->refs == 0);
    pthread_mutex_unlock(&c->lock);
    if (last) {
        pthread_mutex_destroy(&c->lock);
        c->magic = 0;
        free(c);
    }
}

static void *vote_thread(void *arg) {
    struct pm_client *c = arg;
    char dev[96];
    int fd;
    pm_client_notif_cb cb = NULL;
    void *data = NULL;

    snprintf(dev, sizeof(dev), "/dev/subsys_%s", c->peripheral);
    fd = open(dev, O_RDONLY | O_CLOEXEC); /* blocks until the subsystem is up */
    if (fd < 0)
        ALOGE("%s: vote for %s failed: open %s: %s", c->name, c->peripheral, dev, strerror(errno));

    pthread_mutex_lock(&c->lock);
    c->connecting = 0;
    if (fd >= 0 && c->wanted && c->fd < 0) {
        c->fd = fd;
        cb = c->cb;
        data = c->data;
        ALOGI("%s: %s is on-line (voted)", c->name, c->peripheral);
    } else if (fd >= 0) {
        close(fd); /* disconnected or unregistered meanwhile */
    }
    pthread_mutex_unlock(&c->lock);

    if (cb) cb(data, EVENT_PERIPH_IS_ONLINE);
    put_client(c);
    return NULL;
}

static struct pm_client *get(void *handle) {
    struct pm_client *c = handle;
    return (c && c->magic == MAGIC) ? c : NULL;
}

int pm_client_register(pm_client_notif_cb cb, void *client_data, const char *peripheral,
                       const char *client_name, enum pm_event *state, void **handle) {
    struct pm_client *c;
    if (!peripheral || !client_name || !handle) {
        ALOGE("Peripheral/Client name not specified");
        return PM_RET_FAILED;
    }
    c = calloc(1, sizeof(*c));
    if (!c) return PM_RET_FAILED;
    c->magic = MAGIC;
    snprintf(c->peripheral, sizeof(c->peripheral), "%s", peripheral);
    snprintf(c->name, sizeof(c->name), "%s", client_name);
    c->cb = cb;
    c->data = client_data;
    c->fd = -1;
    c->refs = 1;
    pthread_mutex_init(&c->lock, NULL);
    if (state) *state = subsys_state(peripheral);
    *handle = c;
    ALOGD("%s successfully registered for %s", client_name, peripheral);
    return PM_RET_SUCCESS;
}

int pm_client_connect(void *handle) {
    struct pm_client *c = get(handle);
    pthread_t t;
    pthread_attr_t attr;
    int ret = PM_RET_SUCCESS;
    if (!c) return PM_RET_FAILED;

    pthread_mutex_lock(&c->lock);
    ALOGD("%s voting for %s", c->name, c->peripheral);
    c->wanted = 1;
    if (c->fd < 0 && !c->connecting) {
        c->connecting = 1;
        c->refs++;
        pthread_attr_init(&attr);
        pthread_attr_setdetachstate(&attr, PTHREAD_CREATE_DETACHED);
        if (pthread_create(&t, &attr, vote_thread, c)) {
            c->connecting = 0;
            c->refs--;
            ret = PM_RET_FAILED;
        }
        pthread_attr_destroy(&attr);
    }
    pthread_mutex_unlock(&c->lock);
    return ret;
}

int pm_client_disconnect(void *handle) {
    struct pm_client *c = get(handle);
    if (!c) return PM_RET_FAILED;
    pthread_mutex_lock(&c->lock);
    ALOGD("%s unvoting for %s", c->name, c->peripheral);
    c->wanted = 0;
    if (c->fd >= 0) {
        close(c->fd);
        c->fd = -1;
    }
    pthread_mutex_unlock(&c->lock);
    return PM_RET_SUCCESS;
}

int pm_client_unregister(void *handle) {
    struct pm_client *c = get(handle);
    if (!c) return PM_RET_FAILED;
    pm_client_disconnect(c);
    ALOGD("%s unregistering from peripheral manager", c->name);
    pthread_mutex_lock(&c->lock);
    c->cb = NULL;
    pthread_mutex_unlock(&c->lock);
    put_client(c);
    return PM_RET_SUCCESS;
}

int pm_client_event_acknowledge(void *handle, enum pm_event event) {
    (void)event;
    return get(handle) ? PM_RET_SUCCESS : PM_RET_FAILED;
}

int pm_show_peripherals(void) {
    return PM_RET_SUCCESS;
}

int pm_service_shutdown(void) {
    return PM_RET_SUCCESS;
}
