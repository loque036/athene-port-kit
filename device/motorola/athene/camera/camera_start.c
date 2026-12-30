/* Starts a program of the stock Android 8.1 camera in a small Android 8.1 tree.
 *
 * The libraries of Android 8.1 need their own linker and libc in /system. This
 * program makes its own view of the file system, in which the tree is the root,
 * so nothing else on the phone sees it. It then runs as the user camera. */
#define LOG_TAG "camera_start"
#include <errno.h>
#include <sched.h>
#include <stdlib.h>
#include <string.h>
#include <sys/mount.h>
#include <sys/syscall.h>
#include <unistd.h>
#include <cutils/log.h>
#include <private/android_filesystem_config.h>

#define ROOT "/system/camera81"
#ifndef CLONE_NEWNS
#define CLONE_NEWNS 0x00020000
#endif

static const char *g_bind[][2] = {
    { "/dev", ROOT "/dev" },
    { "/proc", ROOT "/proc" },
    { "/sys", ROOT "/sys" },
    { "/data/camera81", ROOT "/data" },
    /* only files in a bin folder are executable in the system image */
    { "/system/vendor/bin/camera81", ROOT "/system/bin" },
};

int main(int argc, char **argv)
{
    gid_t groups[] = { AID_SYSTEM, AID_CAMERA, AID_GRAPHICS, AID_INPUT, AID_MEDIA };
    size_t i;
    if (argc < 2) return 1;
    if (syscall(__NR_unshare, CLONE_NEWNS) || mount("none", "/", NULL, MS_REC | MS_SLAVE, NULL)) goto fail;
    for (i = 0; i < sizeof(g_bind) / sizeof(g_bind[0]); i++)
        if (mount(g_bind[i][0], g_bind[i][1], NULL, MS_BIND, NULL)) { ALOGE("%s", g_bind[i][0]); goto fail; }
    if (chroot(ROOT) || chdir("/")) goto fail;
    if (setgroups(sizeof(groups) / sizeof(groups[0]), groups) || setgid(AID_CAMERA) || setuid(AID_CAMERA)) goto fail;
    setenv("LD_LIBRARY_PATH", "/system/lib:/vendor/lib:/vendor/lib/hw", 1);
    setenv("LD_PRELOAD", "/system/lib/libnohidl.so", 1);
    execv(argv[1], argv + 1);
fail:
    ALOGE("cannot start %s: %s", argv[1], strerror(errno));
    sleep(5);   /* init starts it again */
    return 1;
}
