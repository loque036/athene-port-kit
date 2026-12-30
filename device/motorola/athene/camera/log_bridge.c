/* Receives the log lines that libraries of Android 8.1 send to
 * /dev/socket/logdw and writes them to the log of Android 4.4. */
#include <fcntl.h>
#include <stdio.h>
#include <string.h>
#include <sys/socket.h>
#include <sys/uio.h>
#include <unistd.h>
#include <cutils/sockets.h>

int main(void)
{
    char buf[5120], tag[64];
    int s = android_get_control_socket("logdw"), out = open("/dev/log/main", O_WRONLY);
    if (s < 0 || out < 0) return 1;
    for (;;) {
        /* log number (1), thread (2), time (8), then priority, tag and text */
        int n = recv(s, buf, sizeof(buf) - 1, 0);
        char *t, *m;
        struct iovec v[3];
        if (n < 14 || buf[0] == 2 || buf[0] == 6) continue; /* 2, 6: binary logs */
        buf[n] = 0;
        t = buf + 12;
        m = t + strlen(t) + 1;
        if (m > buf + n) continue;
        snprintf(tag, sizeof(tag), "%s", t);
        v[0].iov_base = buf + 11; v[0].iov_len = 1;
        v[1].iov_base = tag;      v[1].iov_len = strlen(tag) + 1;
        v[2].iov_base = m;        v[2].iov_len = strlen(m) + 1;
        writev(out, v, 3);
    }
}
