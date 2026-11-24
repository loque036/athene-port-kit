// local debug helper: reboot via syscall, bypassing init. usage: athene_rebootf [target]
#include <linux/reboot.h>
#include <sys/syscall.h>
#include <unistd.h>
#include <stdio.h>
int main(int argc, char** argv) {
    sync();
    const char* t = argc > 1 ? argv[1] : "";
    long r = syscall(__NR_reboot, LINUX_REBOOT_MAGIC1, LINUX_REBOOT_MAGIC2,
                     LINUX_REBOOT_CMD_RESTART2, t);
    perror("reboot");
    return (int)r;
}
