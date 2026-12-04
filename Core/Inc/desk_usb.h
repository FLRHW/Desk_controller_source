#ifndef DESK_USB_H
#define DESK_USB_H
#include <stdbool.h>
#include <stdint.h>
#include "device_settings.h"
/* DT protocol v1:16-byte requests,64-byte replies. See docs/USB_PROTOCOL.md. */
enum { DESK_STATUS, DESK_FIELD, DESK_ACQUIRE, DESK_KEEPALIVE, DESK_JOG,
       DESK_PRESET, DESK_TARGET, DESK_STOP, DESK_RESET };
enum { DESK_OK, DESK_BAD_COMMAND, DESK_BUSY, DESK_SESSION, DESK_SEQUENCE,
       DESK_RANGE, DESK_NOT_READY, DESK_SAVE_FAILED, DESK_RESET_WAIT };
void DeskUSB_Link(bool dtr); /* USB ISR:drop session on close/reset/suspend. */
void DeskUSB_Receive(const uint8_t *bytes,unsigned count); /* USB ISR; no motion/flash. */
void DeskUSB_Poll(bool home,bool touched,const DeviceSettings *settings,bool (*prepare)(void));
bool DeskUSB_Active(void);
bool DeskUSB_Connected(void); /* DTR only; never authorizes or renews motion. */
/* CDC transport, buffers retained until completion; implemented in usbd_cdc_if.c. */
bool DeskUSB_TxIdle(void);
bool DeskUSB_Transmit(uint8_t *bytes,unsigned count);
#endif
