/*
 * Starts the STML0 sensor hub of the Moto G4. The chip stays in reset until it is told to run its
 * own firmware. It also watches the headphone jack, so without this no headphones are detected.
 */
#define LOG_TAG "sensorhub_start"
#include <errno.h>
#include <fcntl.h>
#include <string.h>
#include <sys/ioctl.h>
#include <unistd.h>
#include <cutils/log.h>

/* from the kernel's include/uapi/linux/stml0xx.h */
#define STML0XX_IOCTL_NORMALMODE _IOW(77, 1, unsigned char)
#define STML0XX_IOCTL_GET_BOOTED _IOR(77, 53, unsigned char)

int main(void)
{
    unsigned char arg = 0, booted = 0;
    int i, fd = open("/dev/stml0xx", O_RDWR);

    if (fd < 0) {
        ALOGE("cannot open the sensor hub: %s", strerror(errno));
        return 1;
    }
    if (ioctl(fd, STML0XX_IOCTL_NORMALMODE, &arg) < 0)
        ALOGE("start command failed: %s", strerror(errno));
    for (i = 0; i < 50 && !booted; i++) {
        usleep(100000);
        if (ioctl(fd, STML0XX_IOCTL_GET_BOOTED, &booted) < 0)
            break;
    }
    ALOGI("sensor hub %s", booted ? "running" : "did not start");
    close(fd);
    return booted ? 0 : 2;
}
