/* Keeps the time while the phone is off. The clock chip goes on running then, but it
 * belongs to the modem and Android may only read it: it counts seconds from an
 * unknown start. This program stores the difference between that count and the real
 * time whenever the clock is set, and adds it at boot. */
#define LOG_TAG "clock_keeper"
#include <errno.h>
#include <fcntl.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/time.h>
#include <sys/timerfd.h>
#include <time.h>
#include <unistd.h>
#include <cutils/log.h>
#include <cutils/properties.h>

#define FILE_NAME "/data/misc/clock/offset"
#ifndef TFD_TIMER_CANCEL_ON_SET
#define TFD_TIMER_CANCEL_ON_SET 2
#endif

static long long chip(void)
{
    char b[24] = "";
    int fd = open("/sys/class/rtc/rtc0/since_epoch", O_RDONLY), n;
    if (fd < 0) return -1;
    n = read(fd, b, sizeof(b) - 1);
    close(fd);
    return n > 0 ? atoll(b) : -1;
}

static void save(long long now, long long rtc)
{
    char b[64];
    int n = snprintf(b, sizeof(b), "%lld %lld\n", now - rtc, rtc);
    int fd = open(FILE_NAME ".new", O_WRONLY | O_CREAT | O_TRUNC, 0600);
    if (fd < 0) { ALOGE("cannot save: %s", strerror(errno)); return; }
    if (write(fd, b, n) == n && !fsync(fd)) rename(FILE_NAME ".new", FILE_NAME);
    close(fd);
}

int main(void)
{
    char v[PROPERTY_VALUE_MAX];
    long long offset = 0, seen = 0, rtc = chip(), now = time(NULL), built;
    FILE *f = fopen(FILE_NAME, "r");
    int t;
    if (rtc < 0) { ALOGE("no clock chip"); return 1; }
    if (f) {
        if (fscanf(f, "%lld %lld", &offset, &seen) != 2) offset = seen = 0;
        fclose(f);
    }
    property_get("ro.build.date.utc", v, "0");
    built = atoll(v);
    /* A lower count than before means that the chip lost its power: go on from the last known time */
    if (offset) now = rtc >= seen ? rtc + offset : seen + offset;
    if (now < built) now = built;
    if (llabs(now - time(NULL)) > 1) {
        struct timeval tv = { now, 0 };
        if (settimeofday(&tv, NULL)) ALOGE("cannot set the clock: %s", strerror(errno));
        else ALOGI("clock set, chip %lld offset %lld", rtc, now - rtc);
    }
    t = timerfd_create(CLOCK_REALTIME, 0);
    if (t < 0) { ALOGE("timerfd: %s", strerror(errno)); return 1; }
    for (;;) {
        /* never expires; read() returns ECANCELED when somebody sets the clock */
        struct itimerspec far = { { 0, 0 }, { 0x7fffffff, 0 } };
        uint64_t x;
        if (timerfd_settime(t, TFD_TIMER_ABSTIME | TFD_TIMER_CANCEL_ON_SET, &far, NULL)) return 1;
        rtc = chip();
        now = time(NULL);
        if (rtc >= 0 && now > built && llabs(now - rtc - offset) > 1) {
            offset = now - rtc;
            save(now, rtc);
        }
        if (read(t, &x, sizeof(x)) < 0 && errno != ECANCELED && errno != EINTR) return 1;
    }
}
