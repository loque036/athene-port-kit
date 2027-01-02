/*
 * Copyright (C) 2027 loque036
 * SPDX-License-Identifier: Apache-2.0
 *
 * Who may send messages to the modem: root, and the groups "radio" and "net_raw".
 * The kernel allows only root and "net_raw" until it is told otherwise, and the radio
 * service of Android 4.4 is not in that group.
 */
#include <errno.h>
#include <stdint.h>
#include <string.h>
#include <sys/ioctl.h>
#include <sys/socket.h>
#include <unistd.h>

#include <linux/msm_ipc.h>
#include <private/android_filesystem_config.h>

#define LOG_TAG "modem_access"
#include <cutils/log.h>

#define ALL 0xffffffffu

int main(void)
{
    struct {
        struct config_sec_rules_args rule;
        gid_t groups[2];
    } r;
    int s;

    memset(&r, 0, sizeof(r));
    r.rule.num_group_info = 2;
    r.rule.service_id = ALL;
    r.rule.instance_id = ALL;
    r.groups[0] = AID_NET_RAW;
    r.groups[1] = AID_RADIO;

    s = socket(AF_MSM_IPC, SOCK_DGRAM, 0);
    if (s < 0 || ioctl(s, IPC_ROUTER_IOCTL_CONFIG_SEC_RULES, &r) < 0) {
        ALOGE("cannot set the groups: %s", strerror(errno));
        return 1;
    }
    close(s);
    return 0;
}
