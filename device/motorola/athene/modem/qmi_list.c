/* Test tool: lists the services that answer on the modem's message bus */
#include <stdio.h>
#include <string.h>
#include <stdint.h>
#include <sys/types.h>
#include <sys/ioctl.h>
#include <sys/socket.h>
#include <linux/msm_ipc.h>
int main(void)
{
    int s = socket(AF_MSM_IPC, SOCK_DGRAM, 0), i, svc;
    union { struct server_lookup_args a; uint8_t b[sizeof(struct server_lookup_args) + 8 * 16]; } u;
    if (s < 0) { perror("socket"); return 1; }
    for (svc = 0; svc < 256; svc++) {
        memset(&u, 0, sizeof(u));
        u.a.port_name.service = svc;
        u.a.num_entries_in_array = 8;
        u.a.lookup_mask = 0;
        if (ioctl(s, IPC_ROUTER_IOCTL_LOOKUP_SERVER, &u) < 0) continue;
        for (i = 0; i < u.a.num_entries_found && i < 8; i++)
            printf("service %d instance %#x node %u port %u\n", svc, u.a.srv_info[i].instance, u.a.srv_info[i].node_id, u.a.srv_info[i].port_id);
    }
    return 0;
}
