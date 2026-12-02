"""Execute actual CDC callbacks against a host USB-class stub; never touch hardware."""
from pathlib import Path
import subprocess,tempfile
root=Path(__file__).resolve().parents[1]
mock=r'''
#ifndef TEST_CDC_H
#define TEST_CDC_H
#include <stdint.h>
#include <stdbool.h>
#define USBD_OK 0
#define USBD_BUSY 1
#define USBD_FAIL 2
#define USBD_STATE_CONFIGURED 3
#define UNUSED(x) ((void)(x))
enum {CDC_SEND_ENCAPSULATED_COMMAND,CDC_GET_ENCAPSULATED_RESPONSE,CDC_SET_COMM_FEATURE,CDC_GET_COMM_FEATURE,CDC_CLEAR_COMM_FEATURE,CDC_SET_LINE_CODING,CDC_GET_LINE_CODING,CDC_SET_CONTROL_LINE_STATE,CDC_SEND_BREAK};
typedef struct{unsigned TxState;uint8_t *tx,*rx;unsigned length;} USBD_CDC_HandleTypeDef;
typedef struct{void *pClassData;unsigned dev_state;} USBD_HandleTypeDef;
typedef struct{uint8_t bmRequest,bRequest;uint16_t wValue,wIndex,wLength;} USBD_SetupReqTypedef;
typedef struct{int8_t(*Init)(void),(*DeInit)(void),(*Control)(uint8_t,uint8_t*,uint16_t),(*Receive)(uint8_t*,uint32_t*),(*TransmitCplt)(uint8_t*,uint32_t*,uint8_t);}USBD_CDC_ItfTypeDef;
extern unsigned masked;
static inline unsigned __get_PRIMASK(void){return masked;}
static inline void __disable_irq(void){masked=1;}
static inline void __enable_irq(void){masked=0;}
uint8_t USBD_CDC_SetTxBuffer(USBD_HandleTypeDef*,uint8_t*,uint32_t);
uint8_t USBD_CDC_SetRxBuffer(USBD_HandleTypeDef*,uint8_t*);
uint8_t USBD_CDC_ReceivePacket(USBD_HandleTypeDef*);
uint8_t USBD_CDC_TransmitPacket(USBD_HandleTypeDef*);
#endif
'''
fixture=r'''
#include <assert.h>
#include <stdio.h>
#include "usbd_cdc_if.h"
#include "desk_usb.h"
USBD_HandleTypeDef hUsbDeviceFS;unsigned masked,rearmed,received;static bool linked;
extern USBD_CDC_ItfTypeDef USBD_Interface_fops_FS;
void DeskUSB_Link(bool state){linked=state;}
void DeskUSB_Receive(const uint8_t *p,unsigned n){assert(p[0]==42);received=n;}
uint8_t USBD_CDC_SetTxBuffer(USBD_HandleTypeDef*h,uint8_t*p,uint32_t n){USBD_CDC_HandleTypeDef*c=h->pClassData;c->tx=p;c->length=n;return 0;}
uint8_t USBD_CDC_SetRxBuffer(USBD_HandleTypeDef*h,uint8_t*p){((USBD_CDC_HandleTypeDef*)h->pClassData)->rx=p;return 0;}
uint8_t USBD_CDC_ReceivePacket(USBD_HandleTypeDef*h){++rearmed;return 0;}
uint8_t USBD_CDC_TransmitPacket(USBD_HandleTypeDef*h){assert(masked);((USBD_CDC_HandleTypeDef*)h->pClassData)->TxState=1;return 0;}
int main(void){
 uint8_t bytes[64]={42};assert(DeskUSB_TxIdle()&&!DeskUSB_Transmit(bytes,64)&&!masked);
 USBD_CDC_HandleTypeDef c={0};hUsbDeviceFS.pClassData=&c;hUsbDeviceFS.dev_state=USBD_STATE_CONFIGURED;
 assert(!USBD_Interface_fops_FS.Init()&&!linked);
 USBD_SetupReqTypedef request={.wValue=1};assert(!USBD_Interface_fops_FS.Control(CDC_SET_CONTROL_LINE_STATE,(uint8_t*)&request,0)&&linked);
 uint8_t coding[7];USBD_Interface_fops_FS.Control(CDC_GET_LINE_CODING,coding,7);assert(coding[0]==0&&coding[1]==0xc2&&coding[2]==1&&coding[6]==8);
 uint32_t n=64;assert(!USBD_Interface_fops_FS.Receive(bytes,&n)&&received==64&&rearmed==1&&c.rx==bytes);
 assert(DeskUSB_Transmit(bytes,64)&&c.tx==bytes&&!DeskUSB_TxIdle()&&!masked);
 assert(!DeskUSB_Transmit(bytes,64)&&c.tx==bytes);c.TxState=0;assert(DeskUSB_TxIdle());
 masked=1;assert(DeskUSB_Transmit(bytes,64)&&masked);masked=0;c.TxState=0;
 request.wValue=0;USBD_Interface_fops_FS.Control(CDC_SET_CONTROL_LINE_STATE,(uint8_t*)&request,0);assert(!linked);
 USBD_Interface_fops_FS.DeInit();hUsbDeviceFS.pClassData=0;assert(DeskUSB_TxIdle()&&!DeskUSB_Transmit(bytes,64));
 puts("PASS: real CDC init/DTR/RX rearm/close callbacks, null/disconnected handle, busy IN buffer and IRQ-mask preservation");
}
'''
with tempfile.TemporaryDirectory() as d:
 p=Path(d);(p/'usbd_cdc.h').write_text(mock);(p/'test.c').write_text(fixture)
 subprocess.run(['gcc','-std=gnu11','-Wall','-I'+d,'-I'+str(root/'USB_Device/App'),'-I'+str(root/'Core/Inc'),str(p/'test.c'),str(root/'USB_Device/App/usbd_cdc_if.c'),'-o',str(p/'test')],check=True)
 subprocess.run([str(p/'test')],check=True)
conf=(root/'USB_Device/Target/usbd_conf.c').read_text()
for callback in ('Reset','Suspend','Disconnect'):
 assert 'USER CODE BEGIN HAL_PCD_'+callback+'Callback_PreTreatment */\n  DeskUSB_Link(false);' in conf
assert '#define APP_RX_DATA_SIZE  64' in (root/'USB_Device/App/usbd_cdc_if.h').read_text()
