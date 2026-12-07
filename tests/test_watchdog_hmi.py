"""Watchdog reboot notice: foreground service, modal USB gate and dirty position."""
from test_touch_calibration import fixture,run_test
extra=r'''
static unsigned notice_at,last_service,services,status_replies,busy_replies;
static bool injected_reset=true;
void Watchdog_Service(void){last_service=tick;++services;}
bool Watchdog_WasReset(void){return injected_reset;}
static uint8_t check(const uint8_t*p,unsigned n){uint8_t c=0;while(n--){c^=*p++;for(unsigned i=0;i<8;++i)c=(c<<1)^((c&128)?7:0);}return c;}
bool DeskUSB_TxIdle(void){return true;}
bool DeskUSB_Transmit(uint8_t*p,unsigned n){
 assert(n==64&&check(p,63)==p[63]);
 if((p[3]&127)==DESK_STATUS){assert(!(p[7]&1));++status_replies;}
 if((p[3]&127)==DESK_ACQUIRE){assert(p[6]==DESK_BUSY&&!(p[7]&2));++busy_replies;}
 return true;
}
static void send(unsigned op){uint8_t p[16]={'T','D',1,op,1};p[15]=check(p,15);DeskUSB_Receive(p,16);}
static void schedule(void){
 if(notice_at && tick==notice_at+100){DeskUSB_Link(true);}
 if(notice_at && tick==notice_at+200)send(DESK_STATUS);
 if(notice_at && tick==notice_at+300)send(DESK_ACQUIRE);
 if(notice_at && tick>notice_at+300 && tick<notice_at+3100)assert(tick-last_service<20);
 if(notice_at && tick>=notice_at+4000)longjmp(stop,1);
}
static bool pressed(void){return notice_at&&tick>=notice_at+3200&&tick<notice_at+3300;}
static bool point(uint16_t*x,uint16_t*y){if(!pressed())return false;*x=40;*y=215;return true;}
static void label(const char*s){if(!strcmp(s,"WATCHDOG RESET")){assert(!motor_output);notice_at=tick?tick:1;}}
int main(void){
 flash=mmap((void*)0x0800f000,4096,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_ANONYMOUS|MAP_FIXED,-1,0);assert(flash!=MAP_FAILED);flash+=2048;memset(flash,255,2048);
 uint16_t raw[3][2];TouchCalibration cal;for(unsigned i=0;i<3;++i)raw_for(0,target[i][0],target[i][1],raw[i]);assert(TouchCal_Build(&cal,raw,target));
 DeviceSettings cfg;Settings_Default(&cfg);cfg.saver_seconds=0;cfg.sound_muted=1;cfg.counts_configured=1;cfg.counts_per_cm_centi=10000;cfg.height_saved=1;cfg.saved_height_centi_cm=9000;
 for(unsigned dirty=0;dirty<2;++dirty){
  cfg.height_dirty=dirty;assert(TouchCal_SaveSettings(&cal,&cfg));uint8_t saved[2048];memcpy(saved,flash,2048);
  DeskUSB_Link(false);tick=ready_at=0;step=-1;ready_count=0;goal=999;notice_at=services=status_replies=busy_replies=last_service=0;
  point_override=point;pressed_override=pressed;label_override=label;
  if(setjmp(stop)==0)hmi_main();
  int32_t h;assert(Motor_GetHeight(&h)==!dirty);if(!dirty)assert(h==9000);
  assert(notice_at&&services>3000&&status_replies==1&&busy_replies==1&&ready_count==1);
  assert(ready_at>=notice_at+3300&&!motor_output&&!Motor_MovingTo()&&!DeskUSB_Active());
  assert(!memcmp(saved,flash,2048));
 }
 puts("PASS: watchdog startup notice requires local acknowledgement, USB cannot acquire during recovery, foreground stays serviced, clean height restores and dirty height stays unreferenced without NVM churn or motion");
}
'''
if __name__=='__main__':
 source=fixture.replace('int main(void){','int calibration_suite_main(void){')
 for stub in ('__attribute__((weak)) void Watchdog_Service(void){}','__attribute__((weak)) bool Watchdog_WasReset(void){return false;}','__attribute__((weak)) bool DeskUSB_TxIdle(void){return true;}','__attribute__((weak)) bool DeskUSB_Transmit(uint8_t *bytes,unsigned count){return false;}'):
  source=source.replace(stub,'')
 source=source.replace('void HAL_Delay(uint32_t ms){','static void schedule(void);\nvoid HAL_Delay(uint32_t ms){')
 source=source.replace('++tick;host_adc_tick();','++tick;schedule();host_adc_tick();')
 run_test(source+extra)
