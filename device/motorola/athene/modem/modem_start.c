/*
 * Copyright (C) 2026 loque036
 * SPDX-License-Identifier: Apache-2.0
 *
 * Starts the modem of the Moto G4 and serves its storage requests.
 *
 * GPS runs inside the modem, and the modem does not start before it can read its
 * settings through the "remote storage" service (QMI service 14). Motorola's helper
 * for this is a 64-bit program, which Android 4.4 cannot run.
 *
 * The partitions hold the calibration and the identity of this one phone. They are
 * opened read-only and never written: what the modem writes stays in memory until
 * the next start.
 */
#include <errno.h>
#include <fcntl.h>
#include <poll.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/ioctl.h>
#include <sys/mman.h>
#include <sys/socket.h>
#include <unistd.h>

#include <linux/msm_ipc.h>

#define LOG_TAG "modem_start"
#include <cutils/log.h>

#include "modem.h"

#define SERVICE_RMTFS   14
#define SECTOR          512
#define BY_NAME         "/dev/block/platform/soc.0/7824900.sdhci/by-name/"

enum { MSG_OPEN = 1, MSG_CLOSE, MSG_IOVEC, MSG_ALLOC, MSG_DEV_ERROR };
enum { ERR_NONE = 0, ERR_INTERNAL = 1, ERR_MALFORMED = 2 };

static struct {
    const char *path;
    const char *partition;
    uint8_t *data;
    uint32_t size;
} files[] = {
    { "/boot/modem_fs1", "modemst1", NULL, 0 },
    { "/boot/modem_fs2", "modemst2", NULL, 0 },
    { "/boot/modem_fsg", "fsg", NULL, 0 },
    { "/boot/modem_fsc", "fsc", NULL, 0 },
};
#define FILES (sizeof(files) / sizeof(files[0]))

static int verbose;
static uint8_t *shared;
static uint64_t shared_addr;
static uint32_t shared_size;

static uint32_t get32(const uint8_t *p)
{
    return p[0] | p[1] << 8 | p[2] << 16 | (uint32_t)p[3] << 24;
}

static uint64_t read_number(const char *path)
{
    char text[32] = "";
    int fd = open(path, O_RDONLY);
    if (fd < 0)
        return 0;
    if (read(fd, text, sizeof(text) - 1) < 0)
        text[0] = 0;
    close(fd);
    return strtoull(text, NULL, 0);
}

/* The memory that Android and the modem share for storage */
static int map_shared(void)
{
    char path[64], name[32];
    int i, fd;

    for (i = 0; i < 8; i++) {
        snprintf(path, sizeof(path), "/sys/class/uio/uio%d/name", i);
        fd = open(path, O_RDONLY);
        if (fd < 0)
            continue;
        memset(name, 0, sizeof(name));
        if (read(fd, name, sizeof(name) - 1) < 0)
            name[0] = 0;
        close(fd);
        if (strcmp(name, "rmtfs\n"))
            continue;
        snprintf(path, sizeof(path), "/sys/class/uio/uio%d/maps/map0/addr", i);
        shared_addr = read_number(path);
        snprintf(path, sizeof(path), "/sys/class/uio/uio%d/maps/map0/size", i);
        shared_size = read_number(path);
        snprintf(path, sizeof(path), "/dev/uio%d", i);
        fd = open(path, O_RDWR);
        if (fd < 0 || !shared_addr || !shared_size)
            break;
        shared = mmap(NULL, shared_size, PROT_READ | PROT_WRITE, MAP_SHARED, fd, 0);
        close(fd);
        if (shared == MAP_FAILED)
            break;
        return 0;
    }
    ALOGE("no shared memory: %s", strerror(errno));
    return -1;
}

static int load(unsigned n)
{
    char path[128];
    off_t size;
    uint32_t done = 0;
    int fd;

    if (files[n].data)
        return 0;
    snprintf(path, sizeof(path), BY_NAME "%s", files[n].partition);
    fd = open(path, O_RDONLY);
    if (fd < 0) {
        ALOGE("%s: %s", files[n].partition, strerror(errno));
        return -1;
    }
    size = lseek(fd, 0, SEEK_END);
    lseek(fd, 0, SEEK_SET);
    if (size > 0 && size <= 16 * 1024 * 1024)
        files[n].data = malloc(size);
    while (files[n].data && done < (uint32_t)size) {
        ssize_t r = read(fd, files[n].data + done, size - done);
        if (r <= 0) {
            ALOGE("%s: cannot read: %s", files[n].partition, strerror(errno));
            free(files[n].data);
            files[n].data = NULL;
            break;
        }
        done += r;
    }
    close(fd);
    files[n].size = size;
    return files[n].data ? 0 : -1;
}

/* Finds a TLV; returns its length, or -1 */
static int find(const uint8_t *p, int len, uint8_t type, const uint8_t **value)
{
    while (len >= 3) {
        int l = p[1] | p[2] << 8;
        if (l > len - 3)
            return -1;
        if (p[0] == type) {
            *value = p + 3;
            return l;
        }
        p += 3 + l;
        len -= 3 + l;
    }
    return -1;
}

static int do_iovec(unsigned n, int write, const uint8_t *v, int len)
{
    int i, count = len > 0 ? v[0] : 0;

    if (len < 1 + count * 12)
        return ERR_MALFORMED;
    for (i = 0; i < count; i++) {
        uint64_t at = (uint64_t)get32(v + 1 + i * 12) * SECTOR;
        uint64_t mem = get32(v + 5 + i * 12);
        uint64_t bytes = (uint64_t)get32(v + 9 + i * 12) * SECTOR;

        if (mem >= shared_addr)
            mem -= shared_addr;
        if (mem > shared_size || bytes > shared_size - mem
                || at > files[n].size || bytes > files[n].size - at) {
            ALOGE("%s: request outside the partition", files[n].partition);
            return ERR_INTERNAL;
        }
        if (write)
            memcpy(files[n].data + at, shared + mem, bytes);
        else
            memcpy(shared + mem, files[n].data + at, bytes);
    }
    return ERR_NONE;
}

static void serve(int sock)
{
    uint8_t in[4096], out[64];
    const uint8_t *v, *body = in + 7;
    struct sockaddr_msm_ipc from;
    socklen_t fromlen = sizeof(from);
    int msg, len, l, o = 0, error = ERR_NONE;
    uint32_t id = 0;

    len = recvfrom(sock, in, sizeof(in), 0, (struct sockaddr *)&from, &fromlen);
    if (len < 7 || in[0] != 0)      /* only requests */
        return;
    msg = in[3] | in[4] << 8;
    len -= 7;

    out[o++] = 2;                   /* response */
    memcpy(out + o, in + 1, 4);     /* same transaction and message */
    o += 6;                         /* the length follows at the end */
    memcpy(out + o, "\x02\x04\x00\x00\x00\x00\x00", 7);
    o += 7;

    if (msg != MSG_OPEN) {
        if (find(body, len, 1, &v) != 4)
            error = ERR_MALFORMED;
        else if ((id = get32(v)) >= FILES || !files[id].data)
            error = ERR_INTERNAL;
    }
    switch (error ? 0 : msg) {
    case MSG_OPEN:
        l = find(body, len, 1, &v);
        for (id = 0; id < FILES; id++)
            if (l == (int)strlen(files[id].path) && !memcmp(files[id].path, v, l))
                break;
        ALOGI("open %.*s", l > 0 ? l : 0, l > 0 ? (const char *)v : "");
        if (id == FILES || load(id)) {
            error = ERR_INTERNAL;
            break;
        }
        memcpy(out + o, "\x10\x04\x00", 3);
        memcpy(out + o + 3, &id, 4);
        o += 7;
        break;
    case MSG_IOVEC: {
        int write;
        if (find(body, len, 2, &v) != 1) {
            error = ERR_MALFORMED;
            break;
        }
        write = v[0];
        l = find(body, len, 3, &v);
        error = do_iovec(id, write, v, l);
        if (verbose)
            ALOGI("%s %s: %d", write ? "write" : "read", files[id].partition, error);
        break;
    }
    case MSG_ALLOC:
        if (find(body, len, 2, &v) != 4 || get32(v) > shared_size) {
            error = ERR_INTERNAL;
            break;
        }
        memcpy(out + o, "\x10\x08\x00", 3);
        memcpy(out + o + 3, &shared_addr, 8);
        o += 11;
        break;
    case MSG_DEV_ERROR:
        memcpy(out + o, "\x10\x01\x00\x00", 4);
        o += 4;
        break;
    case MSG_CLOSE:
        break;
    }
    if (error) {
        ALOGE("message %d: error %d", msg, error);
        out[10] = 1;
        out[12] = error;
    }
    out[5] = (o - 7) & 0xff;
    out[6] = (o - 7) >> 8;
    if (sendto(sock, out, o, 0, (struct sockaddr *)&from, sizeof(from)) < 0)
        ALOGE("cannot answer: %s", strerror(errno));
}

/*
 * The kernel holds back programs that talk to the modem until the access rules are
 * set. One rule is enough: the location service is for the gps group and the system.
 */
static void set_rules(int sock)
{
    union {
        struct config_sec_rules_args args;
        uint8_t space[sizeof(struct config_sec_rules_args) + 2 * sizeof(gid_t)];
    } rule;

    memset(&rule, 0, sizeof(rule));
    rule.args.num_group_info = 2;
    rule.args.service_id = 16;
    rule.args.instance_id = 0xffffffff;
    rule.args.group_id[0] = 1021;   /* gps */
    rule.args.group_id[1] = 1000;   /* system */
    if (ioctl(sock, IPC_ROUTER_IOCTL_CONFIG_SEC_RULES, &rule) < 0)
        ALOGE("cannot set the access rules: %s", strerror(errno));
}

int write_all(int fd, const void *data, int len)
{
    const char *p = data;
    while (len > 0) {
        ssize_t n = write(fd, p, len);
        if (n <= 0)
            return -1;
        p += n;
        len -= n;
    }
    return 0;
}

int offer_service(unsigned service, unsigned instance)
{
    struct sockaddr_msm_ipc addr;
    int s = socket(AF_MSM_IPC, SOCK_DGRAM, 0);

    memset(&addr, 0, sizeof(addr));
    addr.family = AF_MSM_IPC;
    addr.address.addrtype = MSM_IPC_ADDR_NAME;
    addr.address.addr.port_name.service = service;
    addr.address.addr.port_name.instance = instance;
    if (s < 0 || bind(s, (struct sockaddr *)&addr, sizeof(addr)) < 0) {
        ALOGE("cannot offer service %u: %s", service, strerror(errno));
        if (s >= 0)
            close(s);
        return -1;
    }
    return s;
}

/* Without this, a crash of the modem restarts the whole phone */
static void restart_alone(void)
{
    char path[96], name[16];
    int i, fd;

    for (i = 0; i < 8; i++) {
        snprintf(path, sizeof(path), "/sys/bus/msm_subsys/devices/subsys%d/name", i);
        fd = open(path, O_RDONLY);
        if (fd < 0)
            continue;
        memset(name, 0, sizeof(name));
        if (read(fd, name, sizeof(name) - 1) < 0)
            name[0] = 0;
        close(fd);
        if (strncmp(name, "modem", 5))
            continue;
        snprintf(path, sizeof(path), "/sys/bus/msm_subsys/devices/subsys%d/restart_level", i);
        fd = open(path, O_WRONLY);
        if (fd < 0 || write_all(fd, "related", 7))
            ALOGE("cannot set the restart level: %s", strerror(errno));
        if (fd >= 0)
            close(fd);
        return;
    }
}

int main(int argc, char **argv)
{
    int sock, rules, modem;
    pid_t pid;

    (void)argv;
    verbose = argc > 1;
    rules = socket(AF_MSM_IPC, SOCK_DGRAM, 0);
    if (rules >= 0) {
        set_rules(rules);
        close(rules);
    }

    restart_alone();
    if (map_shared())
        return 1;
    sock = offer_service(SERVICE_RMTFS, 1);
    if (sock < 0)
        return 1;

    if (fork() == 0) {
        close(sock);
        serve_files();
        _exit(1);
    }

    /* Opening this file starts the modem and returns when it runs; it stays on
     * for as long as the file is open. */
    pid = fork();
    if (pid == 0) {
        close(sock);
        sleep(1);               /* let both services start */
        modem = open("/dev/subsys_modem", O_RDONLY);
        if (modem < 0) {
            ALOGE("the modem does not start: %s", strerror(errno));
            _exit(1);
        }
        ALOGI("the modem is running");
        for (;;)
            pause();
    }

    for (;;)
        serve(sock);
}
