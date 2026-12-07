"""Execute the vendored ST CDC class, including its real two-completion ZLP path."""
from pathlib import Path
import subprocess, tempfile
root = Path(__file__).resolve().parents[1]
conf = r'''
#include <stdint.h>
#include <stdlib.h>
#include <string.h>
#define __IO volatile
#define __STATIC_INLINE static inline
#define __ALIGN_BEGIN
#define __ALIGN_END
#define USBD_malloc malloc
#define USBD_free free
#define USBD_memset memset
#define UNUSED(x) ((void)(x))
typedef struct {struct {unsigned maxpacket;} IN_ep[16];} PCD_HandleTypeDef;
extern unsigned masked;
static inline unsigned __get_PRIMASK(void){return masked;}
static inline void __disable_irq(void){masked=1;}
static inline void __enable_irq(void){masked=0;}
'''
fixture = r'''
#include <assert.h>
#include <stdio.h>
#include "usbd_cdc_if.h"
#include "usbd_core.h"
#include "desk_usb.h"
USBD_HandleTypeDef hUsbDeviceFS;
extern USBD_CDC_ItfTypeDef USBD_Interface_fops_FS;
unsigned masked,transfers,last_length,rearmed,received;
static bool linked;
void DeskUSB_Link(bool s){linked=s;}
void DeskUSB_Receive(const uint8_t*p,unsigned n){assert(p[0]==42);received=n;}
USBD_StatusTypeDef USBD_LL_Transmit(USBD_HandleTypeDef*h,uint8_t ep,uint8_t*p,uint32_t n){++transfers;last_length=n;return USBD_OK;}
USBD_StatusTypeDef USBD_LL_PrepareReceive(USBD_HandleTypeDef*h,uint8_t e,uint8_t*p,uint32_t n){++rearmed;return USBD_OK;}
USBD_StatusTypeDef USBD_LL_OpenEP(USBD_HandleTypeDef*h,uint8_t e,uint8_t t,uint16_t n){return USBD_OK;}
USBD_StatusTypeDef USBD_LL_CloseEP(USBD_HandleTypeDef*h,uint8_t e){return USBD_OK;}
uint32_t USBD_LL_GetRxDataSize(USBD_HandleTypeDef*h,uint8_t ep){return 16;}
USBD_StatusTypeDef USBD_CtlSendData(USBD_HandleTypeDef*h,uint8_t*p,uint32_t n){return USBD_OK;}
USBD_StatusTypeDef USBD_CtlPrepareRx(USBD_HandleTypeDef*h,uint8_t*p,uint32_t n){return USBD_OK;}
void USBD_CtlError(USBD_HandleTypeDef*h,USBD_SetupReqTypedef*r){}
int main(void){
 PCD_HandleTypeDef pcd={0};pcd.IN_ep[1].maxpacket=64;
 hUsbDeviceFS.pData=&pcd;hUsbDeviceFS.dev_state=USBD_STATE_CONFIGURED;hUsbDeviceFS.dev_speed=USBD_SPEED_FULL;
 USBD_CDC_RegisterInterface(&hUsbDeviceFS,&USBD_Interface_fops_FS);
 assert(USBD_CDC.Init(&hUsbDeviceFS,0)==USBD_OK);
 USBD_SetupReqTypedef req={.wValue=1};USBD_Interface_fops_FS.Control(CDC_SET_CONTROL_LINE_STATE,(uint8_t*)&req,0);assert(linked);
 uint8_t bytes[64]={42},copy[64];memcpy(copy,bytes,64);
 assert(DeskUSB_Transmit(bytes,64)&&!DeskUSB_TxIdle()&&last_length==64);
 /* Host sees 64 data bytes, but the endpoint still owns them through the ZLP. */
 assert(!USBD_CDC.DataIn(&hUsbDeviceFS,1)&&last_length==0&&transfers==2&&!DeskUSB_TxIdle());
 assert(!DeskUSB_Transmit(bytes,64)&&!memcmp(bytes,copy,64));
 assert(!USBD_CDC.DataIn(&hUsbDeviceFS,1)&&DeskUSB_TxIdle());
 assert(DeskUSB_Transmit(bytes,64));
 assert(!USBD_CDC.DataIn(&hUsbDeviceFS,1)&&!DeskUSB_TxIdle());
 assert(!USBD_CDC.DataIn(&hUsbDeviceFS,1)&&DeskUSB_TxIdle());
 USBD_CDC_HandleTypeDef*c=hUsbDeviceFS.pClassData;memcpy(c->RxBuffer,bytes,16);
 unsigned before=rearmed;assert(!USBD_CDC.DataOut(&hUsbDeviceFS,1)&&received==16&&rearmed==before+1);
 assert(!USBD_CDC.DeInit(&hUsbDeviceFS,0)&&!linked&&DeskUSB_TxIdle());
 puts("PASS: actual ST CDC data/ZLP completions, buffer ownership, second reply and OUT rearm");
}
'''
with tempfile.TemporaryDirectory() as d:
 p=Path(d);(p/'usbd_conf.h').write_text('#ifndef HOST_USB_CONF\n#define HOST_USB_CONF\n'+conf+'\n#endif\n');(p/'test.c').write_text(fixture)
 inc=[d,root/'Core/Inc',root/'USB_Device/App',root/'Middlewares/ST/STM32_USB_Device_Library/Core/Inc',root/'Middlewares/ST/STM32_USB_Device_Library/Class/CDC/Inc']
 subprocess.run(['gcc','-std=gnu11','-O2','-Wall',*['-I'+str(x) for x in inc],str(p/'test.c'),str(root/'USB_Device/App/usbd_cdc_if.c'),str(root/'Middlewares/ST/STM32_USB_Device_Library/Class/CDC/Src/usbd_cdc.c'),'-o',str(p/'test')],check=True)
 subprocess.run([str(p/'test')],check=True)
