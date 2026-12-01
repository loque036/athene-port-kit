/*
 * local (166): vendor shim for the Motorola camera blobs (Android 7 era) on Android 17.
 *
 * 1. android::Fence with the old layout. camera.msm8952.so creates fences with an inlined
 *    "new Fence(fd)" (8 bytes) and its own sp<Fence> code counts references at offset 0:
 *        struct { int32_t mCount; int mFenceFd; }   (LightRefBase, no vtable)
 *    Android 17's Fence has a virtual destructor, so its vtable pointer sits at offset 0 and
 *    the fd at 8; the blob would bump the vtable pointer and never free the fence. libui also
 *    no longer exports ~Fence(). fix166.py renames the blob's three Fence imports (same length,
 *    in place) to the functions below, which keep the old layout.
 *    ARM C++ ABI: constructors and destructors return `this`; the blob passes the destructor's
 *    return value straight to operator delete.
 *
 * 2. pthread_mutex_destroy on an already destroyed mutex. libmmcamera2_isp_modules.so does that
 *    when a session stops. Android 7 returned EBUSY; Android 17 aborts (FORTIFY) for target SDK
 *    >= 28, which every native process is. Its import is renamed to athene_mutex_destroy_.
 */
#include <errno.h>
#include <poll.h>
#include <pthread.h>
#include <stdint.h>
#include <unistd.h>

#define EXPORT __attribute__((visibility("default")))

struct OldFence {
    volatile int32_t mCount;
    int mFenceFd;
};

/* android::Fence::Fence(int) */
EXPORT struct OldFence* athene_OldFence_ctor_(struct OldFence* f, int fd) {
    f->mCount = 0;
    f->mFenceFd = fd;
    return f;
}

/* android::Fence::~Fence() */
EXPORT struct OldFence* athene_OldFence_dtor_(struct OldFence* f) {
    if (f->mFenceFd >= 0) close(f->mFenceFd);
    f->mFenceFd = -1;
    return f;
}

/* status_t android::Fence::wait(int timeout): sync_wait() semantics, 0 or -errno (-ETIME) */
EXPORT int athene_OldFence_wait____(struct OldFence* f, int timeout) {
    struct pollfd p;
    int ret;
    if (f->mFenceFd == -1) return 0;
    p.fd = f->mFenceFd;
    p.events = POLLIN;
    do {
        p.revents = 0;
        ret = poll(&p, 1, timeout);
        if (ret > 0) {
            if (p.revents & (POLLERR | POLLNVAL)) return -EINVAL;
            return 0;
        }
        if (ret == 0) return -ETIME;
    } while (errno == EINTR || errno == EAGAIN);
    return -errno;
}

/* bionic marks a destroyed mutex with state 0xffff in its first 16 bits */
EXPORT int athene_mutex_destroy_(pthread_mutex_t* mutex) {
    if (*(volatile uint16_t*)mutex == 0xffff) return 0;
    return pthread_mutex_destroy(mutex);
}
