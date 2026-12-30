/* Messages between the camera HAL of Android 4.4 (camera_hal.c) and the helper
 * that runs the camera HAL of Android 8.1 (camera_server.c).
 *
 * Each open camera has three sockets, so that a slow one never blocks another:
 *   CMD  4.4 -> 8.1  calls to the camera
 *   WIN  8.1 -> 4.4  preview window and picture memory
 *   CB   8.1 -> 4.4  notifications and pictures
 * Every message gets exactly one reply. */
#ifndef CAMERA_BRIDGE_PROTO_H
#define CAMERA_BRIDGE_PROTO_H
#include <errno.h>
#include <stdint.h>
#include <string.h>
#include <sys/socket.h>
#include <sys/types.h>
#include <sys/uio.h>
#include <sys/un.h>
#include <unistd.h>

#define BRIDGE_SOCKET "/dev/socket/camera_bridge"
#define BRIDGE_DATA 49152
#define BRIDGE_BUFS 64

enum {
    /* CMD; the numbers of the first ones follow camera_device_ops */
    C_OPEN = 1, C_WINDOW, C_ENABLE_MSG, C_DISABLE_MSG, C_MSG_ENABLED,
    C_START_PREVIEW, C_STOP_PREVIEW, C_PREVIEW_ENABLED, C_STORE_META,
    C_START_REC, C_STOP_REC, C_REC_ENABLED, C_RELEASE_FRAME, C_AF, C_CANCEL_AF,
    C_PICTURE, C_CANCEL_PICTURE, C_SET_PARAMS, C_GET_PARAMS, C_COMMAND,
    C_RELEASE, C_CLOSE,
    /* WIN */
    W_DEQUEUE = 40, W_ENQUEUE, W_CANCEL, W_COUNT, W_GEOMETRY, W_CROP, W_USAGE,
    W_SWAP, W_MIN, W_LOCK, W_TIMESTAMP, W_MEM_NEW, W_MEM_FREE,
    /* CB */
    N_NOTIFY = 60, N_DATA, N_VIDEO, N_META,
};

struct msg {
    int32_t op;
    int32_t a[12];
    int32_t len;            /* bytes used in data */
    int64_t t;
    char data[BRIDGE_DATA];
};
#define MSG_HEAD ((size_t)&((struct msg *)0)->data)

static int msg_send(int s, struct msg *m, const int *fds, int nfds)
{
    struct iovec v = { m, MSG_HEAD + m->len };
    char c[CMSG_SPACE(4 * sizeof(int))];
    struct msghdr h;
    int r;
    memset(&h, 0, sizeof(h));
    h.msg_iov = &v;
    h.msg_iovlen = 1;
    if (nfds > 0) {
        struct cmsghdr *x;
        memset(c, 0, sizeof(c));
        h.msg_control = c;
        h.msg_controllen = CMSG_SPACE(nfds * sizeof(int));
        x = CMSG_FIRSTHDR(&h);
        x->cmsg_level = SOL_SOCKET;
        x->cmsg_type = SCM_RIGHTS;
        x->cmsg_len = CMSG_LEN(nfds * sizeof(int));
        memcpy(CMSG_DATA(x), fds, nfds * sizeof(int));
    }
    do r = sendmsg(s, &h, MSG_NOSIGNAL); while (r < 0 && errno == EINTR);
    return r == (int)v.iov_len ? 0 : -1;
}

/* fds has room for 4 and is filled with -1 where nothing came */
static int msg_recv(int s, struct msg *m, int *fds)
{
    struct iovec v = { m, sizeof(*m) };
    char c[CMSG_SPACE(4 * sizeof(int))];
    struct msghdr h;
    struct cmsghdr *x;
    int r, i, n = 0, got[4];
    memset(&h, 0, sizeof(h));
    h.msg_iov = &v;
    h.msg_iovlen = 1;
    h.msg_control = c;
    h.msg_controllen = sizeof(c);
    do r = recvmsg(s, &h, 0); while (r < 0 && errno == EINTR);
    if (fds) for (i = 0; i < 4; i++) fds[i] = -1;
    if (r <= 0) return -1;
    for (x = CMSG_FIRSTHDR(&h); x; x = CMSG_NXTHDR(&h, x)) {
        if (x->cmsg_level != SOL_SOCKET || x->cmsg_type != SCM_RIGHTS) continue;
        n = (x->cmsg_len - CMSG_LEN(0)) / sizeof(int);
        if (n > 4) n = 4;
        memcpy(got, CMSG_DATA(x), n * sizeof(int));
        for (i = 0; i < n; i++) { if (fds) fds[i] = got[i]; else close(got[i]); }
    }
    if (r < (int)MSG_HEAD || m->len < 0 || m->len > r - (int)MSG_HEAD) return -1;
    return 0;
}
#endif
