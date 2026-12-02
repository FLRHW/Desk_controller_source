"""Run real Home, USB service, flash dirty/checkpoint and raw-touch stop together."""
from test_touch_calibration import fixture,run_test
extra=r'''
static unsigned usb_titles,session;
static uint8_t check(const uint8_t*p,unsigned n){uint8_t c=0;while(n--){c^=*p++;for(unsigned i=0;i<8;++i)c=(c<<1)^((c&128)?7:0);}return c;}
bool DeskUSB_TxIdle(void){return true;}
bool DeskUSB_Transmit(uint8_t*p,unsigned n){assert(n==64&&check(p,63)==p[63]);if((p[3]&127)==DESK_ACQUIRE){assert(p[6]==DESK_OK);session=p[34]|p[35]<<8;}return true;}
static void send(unsigned op,unsigned seq,unsigned arg){uint8_t p[16]={'T','D',1,op,seq,seq>>8};memcpy(p+6,&arg,4);uint32_t token=(op==DESK_ACQUIRE||op==DESK_STOP)?0:session;memcpy(p+10,&token,4);p[15]=check(p,15);DeskUSB_Receive(p,16);}
static void schedule(void){
 if(tick==90)DeskUSB_Link(true);
 if(tick==100||tick==700)send(DESK_ACQUIRE,10,0);
 if(tick==200)send(DESK_JOG,11,MOTOR_RAISE);
 if(tick==300||tick==400)send(DESK_KEEPALIVE,12+(tick-300)/100,0);
 if(tick==500)send(DESK_STOP,99,0);
 if(tick==800)send(DESK_PRESET,11,1);
 if(tick>=900&&tick<=1300&&tick%100==0)send(DESK_KEEPALIVE,12+(tick-900)/100,0);
}
static bool pressed(void){return tick>=1350&&tick<1450;}
static bool point(uint16_t*x,uint16_t*y){if(!pressed())return false;*x=280;*y=170;return true;}
static void label(const char*s){if(!strcmp(s,"USB"))++usb_titles;}
int main(void){
 flash=mmap((void*)0x0800f000,4096,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_ANONYMOUS|MAP_FIXED,-1,0);assert(flash!=MAP_FAILED);flash+=2048;memset(flash,255,2048);
 uint16_t raw[3][2];TouchCalibration cal;for(unsigned i=0;i<3;++i)raw_for(0,target[i][0],target[i][1],raw[i]);assert(TouchCal_Build(&cal,raw,target));
 DeviceSettings cfg,saved;Settings_Default(&cfg);cfg.saver_seconds=0;cfg.sound_muted=1;cfg.counts_configured=1;cfg.counts_per_cm_centi=10000;
 cfg.memory_cm[1]=110;cfg.height_saved=1;cfg.saved_height_centi_cm=9000;cfg.raise_current_da=cfg.lower_current_da=50;
 assert(TouchCal_SaveSettings(&cal,&cfg));tick=ready_at=0;step=-1;ready_count=0;goal=999;
 point_override=point;pressed_override=pressed;label_override=label;
 if(setjmp(stop)==0)hmi_main();
 assert(usb_titles==2&&motor_raises&&!motor_lowers&&!motor_output&&!Motor_GetFault()&&!DeskUSB_Active());
 assert(TouchCal_LoadSettings(&saved)&&saved.height_saved&&!saved.height_dirty&&saved.saved_height_centi_cm>9000);
 puts("PASS: USB Home ownership/jog/preset, real dirty marker and stopped checkpoint, status painting and consumption of local stop-touch without a Lower restart");
}
'''
if __name__=='__main__':
 source=fixture.replace('int main(void){','int calibration_suite_main(void){')
 source=source.replace('__attribute__((weak)) bool DeskUSB_TxIdle(void){return true;}','').replace('__attribute__((weak)) bool DeskUSB_Transmit(uint8_t *bytes,unsigned count){return false;}','')
 source=source.replace('void HAL_Delay(uint32_t ms){','static void schedule(void);\nvoid HAL_Delay(uint32_t ms){')
 source=source.replace('++tick;host_adc_tick();','++tick;schedule();if(motor_output)encoder_counter+=(motor_direction==MOTOR_RAISE?1:-1);host_adc_tick();')
 source=source.replace('    assert(tick<120000);','    if(tick>=2200)longjmp(stop,1);\n    assert(tick<120000);')
 run_test(source+extra)
