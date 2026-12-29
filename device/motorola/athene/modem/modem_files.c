/*
 * Copyright (C) 2026 loque036
 * SPDX-License-Identifier: Apache-2.0
 *
 * The files of the modem: a TFTP server on the kernel's message router (service 4096).
 * The modem stops its own start-up when nobody answers there.
 *
 * Motorola's originals in /persist are only read. What the modem writes goes to a copy
 * in /data, which is used from then on.
 */
#include <errno.h>
#include <fcntl.h>
#include <limits.h>
#include <pthread.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <strings.h>
#include <sys/socket.h>
#include <sys/stat.h>
#include <sys/time.h>
#include <unistd.h>

#include <linux/msm_ipc.h>

#define LOG_TAG "modem_files"
#include <cutils/log.h>

#include "modem.h"

#define SERVICE_TFTP    4096
#define COPIES          "/data/misc/modem"
#define MAX_BLOCK       (32 * 1024)

enum { OP_READ = 1, OP_WRITE, OP_DATA, OP_ACK, OP_ERROR, OP_OPTIONS_ACK };
enum { ERR_NOT_FOUND = 1, ERR_ACCESS, ERR_NO_SPACE, ERR_BAD_OP };

static const struct {
    const char *prefix;
    const char *original;
    const char *copy;           /* NULL: read only */
} places[] = {
    { "/readwrite/", "/persist/rfs/msm/mpss/", COPIES "/readwrite/" },
    { "/shared/", "/persist/rfs/shared/", COPIES "/shared/" },
    { "/hlos/", "/persist/hlos_rfs/shared/", COPIES "/hlos/" },
    { "/readonly/firmware/", "/firmware/", NULL },
    { "/readonly/fsg/", "/fsg/", NULL },
};

struct request {
    struct sockaddr_msm_ipc from;
    int len;
    uint8_t data[1024];
};

static int check_path(const char *p)
{
    return *p == '/' && !strstr(p, "/../") && !strstr(p, "//")
            && (strlen(p) < 3 || strcmp(p + strlen(p) - 3, "/.."));
}

static void make_folders(char *path)
{
    char *p;
    for (p = path + sizeof("/data/misc"); (p = strchr(p, '/')); p++) {
        *p = 0;
        mkdir(path, 0700);
        *p = '/';
    }
}

static int open_file(const char *name, int write)
{
    char original[PATH_MAX], copy[PATH_MAX], buf[4096];
    unsigned i;
    int in, out;
    ssize_t n;

    while (name[0] == '/' && name[1] == '/')
        name++;
    if (!check_path(name))
        return -1;
    for (i = 0; i < sizeof(places) / sizeof(places[0]); i++)
        if (!strncmp(name, places[i].prefix, strlen(places[i].prefix)))
            break;
    if (i == sizeof(places) / sizeof(places[0]))
        return -1;
    name += strlen(places[i].prefix);
    snprintf(original, sizeof(original), "%s%s", places[i].original, name);
    if (!places[i].copy)
        return write ? -1 : open(original, O_RDONLY);
    snprintf(copy, sizeof(copy), "%s%s", places[i].copy, name);
    if (!write) {
        in = open(copy, O_RDONLY);
        return in >= 0 ? in : open(original, O_RDONLY);
    }
    if (access(copy, F_OK)) {
        make_folders(copy);
        out = open(copy, O_WRONLY | O_CREAT | O_TRUNC, 0600);
        if (out < 0)
            return -1;
        in = open(original, O_RDONLY);
        while (in >= 0 && (n = read(in, buf, sizeof(buf))) > 0)
            if (write_all(out, buf, n))
                break;
        if (in >= 0)
            close(in);
        close(out);
    }
    return open(copy, O_WRONLY);
}

static void send_error(int s, struct sockaddr_msm_ipc *to, int code, const char *text)
{
    uint8_t m[64] = { 0, OP_ERROR, 0, code };
    int len = 5 + snprintf((char *)m + 4, sizeof(m) - 4, "%s", text);
    sendto(s, m, len, 0, (struct sockaddr *)to, sizeof(*to));
}

/* Waits for a packet of the same transfer; returns its length, or -1 */
static int receive(int s, struct sockaddr_msm_ipc *peer, uint8_t *m, int size)
{
    struct sockaddr_msm_ipc from;
    socklen_t fromlen;
    int len;

    for (;;) {
        fromlen = sizeof(from);
        len = recvfrom(s, m, size, 0, (struct sockaddr *)&from, &fromlen);
        if (len < 0 && errno == EINTR)
            continue;
        if (len < 4)
            return -1;
        if (from.address.addr.port_addr.node_id == peer->address.addr.port_addr.node_id
                && from.address.addr.port_addr.port_id == peer->address.addr.port_addr.port_id)
            return len;
    }
}

static void send_file(int s, struct sockaddr_msm_ipc *peer, int fd, uint8_t *m,
        int options, long block, long window, long long seek, long long total)
{
    uint8_t in[256];
    long long next = 0, sent, n;
    long i;

    for (;;) {
        if (next || options) {
            uint16_t acked;
            if (receive(s, peer, in, sizeof(in)) < 0 || in[1] != OP_ACK)
                return;
            acked = in[2] << 8 | in[3];
            next += (int16_t)(acked - (uint16_t)next);
            if (next < 0 || (next && next * block > total))
                return;         /* the last, short block has arrived */
        }
        for (i = 0; i < window; i++) {
            sent = (next + i) * block;
            n = total - sent < block ? total - sent : block;
            if (n < 0)
                break;
            m[0] = 0;
            m[1] = OP_DATA;
            m[2] = (next + i + 1) >> 8;
            m[3] = next + i + 1;
            if (n && pread(fd, m + 4, n, seek + sent) != n) {
                send_error(s, peer, 0, "read error");
                return;
            }
            if (sendto(s, m, n + 4, 0, (struct sockaddr *)peer, sizeof(*peer)) < 0)
                return;
        }
        if (!next && !options)
            options = 1;        /* from now on every round starts with an ack */
    }
}

static void receive_file(int s, struct sockaddr_msm_ipc *peer, int fd, uint8_t *m,
        long block, long window, long long seek)
{
    long long done = 0;
    int len;

    for (;;) {
        len = receive(s, peer, m, block + 4);
        if (len < 0 || m[1] != OP_DATA)
            return;
        if ((uint16_t)(m[2] << 8 | m[3]) != (uint16_t)(done + 1)) {
            send_error(s, peer, ERR_BAD_OP, "block out of order");
            return;
        }
        len -= 4;
        if (lseek(fd, seek + done * block, SEEK_SET) < 0 || write_all(fd, m + 4, len)) {
            send_error(s, peer, ERR_NO_SPACE, "write error");
            return;
        }
        done++;
        if (done % window == 0 || len < block) {
            uint8_t ack[4] = { 0, OP_ACK, done >> 8, done };
            sendto(s, ack, 4, 0, (struct sockaddr *)peer, sizeof(*peer));
        }
        if (len < block)
            return;
    }
}

static void *transfer(void *arg)
{
    struct request *r = arg;
    char *p = (char *)r->data + 2, *end = (char *)r->data + r->len, *name, *mode;
    char reply[512] = { 0, OP_OPTIONS_ACK };
    int replylen = 2, options = 0, write = r->data[1] == OP_WRITE, s, fd = -1;
    long block = 512, window = 1, timeout = 1000;
    long long seek = 0, limit = -1, total = 0;
    struct timeval tv;
    struct stat st;
    uint8_t *m = NULL;

    r->data[r->len] = 0;        /* the buffer has one byte to spare */
    s = socket(AF_MSM_IPC, SOCK_DGRAM, 0);
    if (s < 0)
        goto out;
    name = p;
    p += strlen(p) + 1;
    mode = p < end ? p : "";
    if (p < end)
        p += strlen(p) + 1;
    if (strcasecmp(mode, "octet")) {
        send_error(s, &r->from, ERR_BAD_OP, "octet only");
        goto out;
    }
    fd = open_file(name, write);
    ALOGI("%s %s: %s", write ? "write" : "read", name, fd < 0 ? "no" : "ok");
    if (fd < 0 || fstat(fd, &st)) {
        send_error(s, &r->from, write ? ERR_ACCESS : ERR_NOT_FOUND, "not available");
        goto out;
    }
    while (p < end) {
        char *option = p, *value;
        long long v;

        p += strlen(p) + 1;
        if (p >= end)
            break;
        value = p;
        p += strlen(p) + 1;
        v = strtoll(value, NULL, 10);
        if (!strcmp(option, "blksize")) {
            if (v < 8)
                continue;
            block = v = v > MAX_BLOCK ? MAX_BLOCK : v;
        } else if (!strcmp(option, "wsize")) {
            if (v < 1)
                continue;
            window = v = v > 64 ? 64 : v;
        } else if (!strcmp(option, "timeoutms")) {
            if (v < 1 || v > 255000)
                continue;
            timeout = v;
        } else if (!strcmp(option, "rsize")) {
            if (v < 0)
                continue;
            limit = v;
        } else if (!strcmp(option, "seek")) {
            if (v < 0)
                continue;
            seek = v;
        } else if (!strcmp(option, "tsize")) {
            if (!write)
                v = st.st_size;
        } else {
            ALOGI("option %s=%s is not known", option, value);
            continue;
        }
        if (replylen + strlen(option) + 24 < sizeof(reply))
            replylen += sprintf(reply + replylen, "%s%c%lld", option, 0, v) + 1;
        options = 1;
    }
    total = st.st_size - seek;
    if (total < 0)
        total = 0;
    if (limit >= 0 && limit < total)
        total = limit;
    m = malloc(block + 4);
    if (!m)
        goto out;
    timeout *= 5;
    tv.tv_sec = timeout / 1000;
    tv.tv_usec = timeout % 1000 * 1000;
    setsockopt(s, SOL_SOCKET, SO_RCVTIMEO, &tv, sizeof(tv));

    if (options) {
        sendto(s, reply, replylen, 0, (struct sockaddr *)&r->from, sizeof(r->from));
    } else if (write) {
        uint8_t ack[4] = { 0, OP_ACK, 0, 0 };
        sendto(s, ack, 4, 0, (struct sockaddr *)&r->from, sizeof(r->from));
    }
    if (write)
        receive_file(s, &r->from, fd, m, block, window, seek);
    else
        send_file(s, &r->from, fd, m, options, block, window, seek, total);
out:
    free(m);
    if (fd >= 0)
        close(fd);
    if (s >= 0)
        close(s);
    free(r);
    return NULL;
}

void serve_files(void)
{
    int s = offer_service(SERVICE_TFTP, 1);
    socklen_t fromlen;
    struct request *r;
    pthread_t t;

    while (s >= 0) {
        r = calloc(1, sizeof(*r));
        if (!r) {
            sleep(1);
            continue;
        }
        fromlen = sizeof(r->from);
        r->len = recvfrom(s, r->data, sizeof(r->data) - 1, 0,
                (struct sockaddr *)&r->from, &fromlen);
        if (r->len > 3 && !r->data[0]
                && (r->data[1] == OP_READ || r->data[1] == OP_WRITE)
                && !pthread_create(&t, NULL, transfer, r)) {
            pthread_detach(t);
            continue;
        }
        if (r->len > 1)
            ALOGI("packet with operation %d", r->data[1]);
        free(r);
    }
}
