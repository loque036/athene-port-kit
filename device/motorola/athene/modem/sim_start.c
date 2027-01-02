/*
 * Copyright (C) 2027 loque036
 * SPDX-License-Identifier: Apache-2.0
 *
 * Tells the modem to use the SIM card.
 *
 * The modem of the Moto G4 is made for two SIM slots: it finds a card, but waits until it
 * is told which one to use for calls. The radio library does that only on phones with two
 * SIM cards. This service does it for a card that was found and is not in use yet, when
 * the phone starts and each time the card changes.
 *
 * It uses the card service of the modem (QMI "UIM"); the message layout is the one
 * documented by the libqmi project. It never sends a PIN: Android asks for that.
 */
#include <errno.h>
#include <stdint.h>
#include <string.h>
#include <sys/ioctl.h>
#include <sys/socket.h>
#include <unistd.h>

#include <linux/msm_ipc.h>

#define LOG_TAG "sim_start"
#include <cutils/log.h>

#define SERVICE_UIM             11
#define REGISTER_EVENTS         0x002e
#define GET_CARD_STATUS         0x002f
#define CARD_STATUS_CHANGED     0x0032
#define CHANGE_SESSION          0x0038

enum { REQUEST = 0, RESPONSE = 2, INDICATION = 4 };
enum { APP_SIM = 1, APP_USIM = 2 };
#define CARD_PRESENT    1
#define APP_DETECTED    1
#define NO_SESSION      0xffff
#define TRIES           5

static struct sockaddr_msm_ipc modem;
static uint16_t transaction;
static int tries;

static unsigned u16(const uint8_t *p)
{
    return p[0] | p[1] << 8;
}

static uint8_t *put_tlv(uint8_t *p, int type, const void *data, int len)
{
    *p++ = type;
    *p++ = len;
    *p++ = len >> 8;
    memcpy(p, data, len);
    return p + len;
}

static int send_request(int s, unsigned id, const uint8_t *tlvs, int len)
{
    uint8_t m[256];

    transaction++;
    m[0] = REQUEST;
    m[1] = transaction; m[2] = transaction >> 8;
    m[3] = id; m[4] = id >> 8;
    m[5] = len; m[6] = len >> 8;
    memcpy(m + 7, tlvs, len);
    return sendto(s, m, 7 + len, 0, (struct sockaddr *)&modem, sizeof(modem)) < 0 ? -1 : 0;
}

static int find_modem(int s)
{
    union {
        struct server_lookup_args a;
        uint8_t room[sizeof(struct server_lookup_args) + sizeof(struct msm_ipc_server_info)];
    } u;

    memset(&u, 0, sizeof(u));
    u.a.port_name.service = SERVICE_UIM;
    u.a.num_entries_in_array = 1;
    if (ioctl(s, IPC_ROUTER_IOCTL_LOOKUP_SERVER, &u) < 0 || u.a.num_entries_found < 1)
        return -1;
    memset(&modem, 0, sizeof(modem));
    modem.family = AF_MSM_IPC;
    modem.address.addrtype = MSM_IPC_ADDR_ID;
    modem.address.addr.port_addr.node_id = u.a.srv_info[0].node_id;
    modem.address.addr.port_addr.port_id = u.a.srv_info[0].port_id;
    return 0;
}

static void use_card(int s, int slot, const uint8_t *app, int app_len)
{
    static const uint8_t calls_on[2] = { 0 /* main session for calls */, 1 /* on */ };
    uint8_t tlvs[128], info[2 + 32], *p = tlvs;

    if (app_len > 32 || tries >= TRIES)
        return;
    if (tries++)
        sleep(2);
    info[0] = slot;
    info[1] = app_len;
    memcpy(info + 2, app, app_len);
    p = put_tlv(p, 0x01, calls_on, sizeof(calls_on));
    p = put_tlv(p, 0x10, info, 2 + app_len);
    ALOGI("using the card in slot %d", slot);
    if (send_request(s, CHANGE_SESSION, tlvs, p - tlvs) < 0)
        ALOGE("cannot send: %s", strerror(errno));
}

/* The state of all cards. Every read stays inside the message, whatever the modem sends. */
static void card_status(int s, const uint8_t *p, int len)
{
    const uint8_t *end = p + len, *found = NULL;
    int cards, apps, c, a, found_len = 0, found_slot = 0;

    if (len < 9)
        return;
    if (u16(p) != NO_SESSION) {     /* a card is in use */
        tries = 0;
        return;
    }
    cards = p[8];
    p += 9;
    for (c = 0; c < cards; c++) {
        int present;

        if (end - p < 6)
            return;
        present = p[0] == CARD_PRESENT;
        apps = p[5];
        p += 6;
        for (a = 0; a < apps; a++) {
            int id_len;

            if (end - p < 7)
                return;
            id_len = p[6];
            if (end - p < 7 + id_len + 7)
                return;
            if (present && !found && p[1] == APP_DETECTED && (p[0] == APP_USIM || p[0] == APP_SIM)) {
                found = p + 7;
                found_len = id_len;
                found_slot = c + 1;
            }
            p += 7 + id_len + 7;
        }
    }
    if (found)
        use_card(s, found_slot, found, found_len);
    else
        tries = 0;
}

static const uint8_t *find_tlv(const uint8_t *p, int len, int type, int *tlv_len)
{
    while (len >= 3) {
        int l = u16(p + 1);

        if (l > len - 3)
            return NULL;
        if (p[0] == type) {
            *tlv_len = l;
            return p + 3;
        }
        p += 3 + l;
        len -= 3 + l;
    }
    return NULL;
}

static void message(int s, const uint8_t *m, int len)
{
    const uint8_t *t;
    unsigned id;
    int l;

    if (len < 7)
        return;
    id = u16(m + 3);
    if (id == CHANGE_SESSION && m[0] == RESPONSE) {
        t = find_tlv(m + 7, len - 7, 0x02, &l);
        if (t && l >= 4 && u16(t))
            ALOGE("the modem refused the card: error %u", u16(t + 2));
        send_request(s, GET_CARD_STATUS, NULL, 0);
    } else if ((id == GET_CARD_STATUS && m[0] == RESPONSE)
            || (id == CARD_STATUS_CHANGED && m[0] == INDICATION)) {
        t = find_tlv(m + 7, len - 7, 0x10, &l);
        if (t)
            card_status(s, t, l);
    }
}

int main(void)
{
    static uint8_t m[8192];
    static const uint8_t cards[4] = { 1 };      /* tell us when a card changes */
    uint8_t tlv[7];
    int s, n;

    for (;; sleep(1)) {
        s = socket(AF_MSM_IPC, SOCK_DGRAM, 0);
        if (s < 0) {
            ALOGE("no message router: %s", strerror(errno));
            return 1;
        }
        tries = 0;
        if (!find_modem(s)) {
            put_tlv(tlv, 0x01, cards, sizeof(cards));
            if (!send_request(s, REGISTER_EVENTS, tlv, sizeof(tlv))
                    && !send_request(s, GET_CARD_STATUS, NULL, 0)) {
                while ((n = recv(s, m, sizeof(m), 0)) > 0 || (n < 0 && errno == EINTR))
                    if (n > 0)
                        message(s, m, n);
                ALOGE("the modem is gone: %s", strerror(errno));
            }
        }
        close(s);
    }
}
