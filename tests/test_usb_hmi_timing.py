"""Home USB timing: LCD wire time, IRQ reception and delayed IN/ZLP completion."""
from test_touch_calibration import fixture, run_test
extra = r'''
static unsigned started, acquire_at, jog_at, jog_reply_at, session, tx_until;
static uint8_t snapshot[64], *flight;
static unsigned check(const uint8_t*p,unsigned n){unsigned c=0;while(n--){c^=*p++;for(unsigned i=0;i<8;++i)c=((c<<1)^((c&128)?7:0))&255;}return c;}
bool DeskUSB_TxIdle(void){if(tick<tx_until){assert(!memcmp(flight,snapshot,64));return false;}return true;}
bool DeskUSB_Transmit(uint8_t*p,unsigned n){printf("reply op=%u result=%u tick=%u\n",p[3]&127,p[6],tick);fflush(stdout);assert(n==64&&DeskUSB_TxIdle());flight=p;memcpy(snapshot,p,64);tx_until=tick+2;
 if((p[3]&127)==DESK_ACQUIRE){assert(p[6]==DESK_OK);session=p[34]|p[35]<<8;acquire_at=tick;}
 if((p[3]&127)==DESK_JOG){assert(p[6]==DESK_OK);jog_reply_at=tick;printf("JOG ACK latency: %u ms\n",tick-jog_at);assert(tick-jog_at<75);}
 return true;}
static void send(unsigned op,unsigned seq,unsigned arg){uint8_t p[16]={'T','D',1,op,seq,seq>>8};memcpy(p+6,&arg,4);uint32_t token=op==DESK_ACQUIRE?0:session;memcpy(p+10,&token,4);p[15]=check(p,15);DeskUSB_Receive(p,16);}
static void schedule(void){
 if(!started&&ready_count&&tick-ready_at>500){started=tick;DeskUSB_Link(true);}
 if(started&&tick==started+20)send(DESK_ACQUIRE,10,0);
 if(acquire_at&&tick==acquire_at+10){jog_at=tick;send(DESK_JOG,11,MOTOR_RAISE);}
 if(jog_at&&!jog_reply_at&&tick-jog_at>=75){printf("MISSED JOG deadline: foreground blocked, PWM=%u\n",motor_output);fflush(stdout);assert(0);}
 if(jog_reply_at&&tick>jog_reply_at+30){assert(motor_output);longjmp(stop,1);}
}
static bool no_point(uint16_t*x,uint16_t*y){return false;}
int main(void){
 point_override=no_point;
 flash=mmap((void*)0x0800f000,4096,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_ANONYMOUS|MAP_FIXED,-1,0);assert(flash!=MAP_FAILED);flash+=2048;memset(flash,255,2048);
 uint16_t raw[3][2];TouchCalibration cal;for(unsigned i=0;i<3;++i)raw_for(0,target[i][0],target[i][1],raw[i]);assert(TouchCal_Build(&cal,raw,target));
 DeviceSettings cfg;Settings_Default(&cfg);cfg.saver_seconds=0;cfg.sound_muted=1;cfg.counts_configured=1;cfg.counts_per_cm_centi=10000;
 cfg.height_saved=1;cfg.saved_height_centi_cm=9000;cfg.raise_current_da=cfg.lower_current_da=50;
 for(unsigned i=0;i<INITIAL_RECORDS;++i){assert(TouchCal_SaveSettings(&cal,&cfg));}tick=ready_at=0;step=-1;ready_count=0;goal=999;
 if(setjmp(stop)==0)hmi_main();
 assert(jog_reply_at&&jog_reply_at-jog_at<75&&!Motor_GetFault());puts("PASS: ACQUIRE + 10 ms JOG within 75 ms with LCD wire time and IRQ-only reception during drawing");
}
'''
if __name__ == '__main__':
 source=fixture.replace('int main(void){','int calibration_suite_main(void){')
 source=source.replace('__attribute__((weak)) bool DeskUSB_TxIdle(void){return true;}','').replace('__attribute__((weak)) bool DeskUSB_Transmit(uint8_t *bytes,unsigned count){return false;}','')
 source=source.replace('void HAL_Delay(uint32_t ms){','static void schedule(void);\nvoid HAL_Delay(uint32_t ms){')
 source=source.replace('++tick;host_adc_tick();','++tick;schedule();host_adc_tick();')
 # Lower-bound SPI transfer time only; HAL_Delay services IRQs, never foreground USB.
 source=source.replace('void ILI9341_FillScreen(uint16_t c){}','void ILI9341_FillScreen(uint16_t c){HAL_Delay(132);}')
 source=source.replace('assert(x+w<=320 && y+h<=240);','assert(x+w<=320 && y+h<=240);HAL_Delay((w*h*16+9374)/9375);')
 source=source.replace('if(strcmp(s,"90 cm")==0)', 'HAL_Delay((strlen(s)*11*23*z*z*16+9374)/9375);if(strcmp(s,"90 cm")==0)')
 source=source.replace('assert(x+strlen(s)*11<=320 && y+23<=240);','assert(x+strlen(s)*11<=320 && y+23<=240);HAL_Delay((strlen(s)*11*23*16+9374)/9375);')
 # Flash latency is injected, not measured silicon timing or a simulation of
 # single-bank instruction/IRQ stalls. Outputs stay OFF throughout preparation.
 source=source.replace('memset(flash,255,2048);programs=0;++erases;', 'if(started_flash){HAL_Delay(40);}memset(flash,255,2048);programs=0;++erases;')
 source=source.replace('static unsigned erases;', 'static unsigned erases,started_flash;')
 source=source.replace('memcpy((void *)(uintptr_t)addr,&value,8);', 'if(started_flash && programs%7==6){HAL_Delay(1);}memcpy((void *)(uintptr_t)addr,&value,8);')
 # The schedule is in extra, so activate simulated flash timing there.
 timed_extra=extra.replace('started=tick;DeskUSB_Link(true);', 'started_flash=1;started=tick;DeskUSB_Link(true);')
 for records in (1,11):
  print(f'LCD + flash timing scenario: {records} occupied journal records',flush=True)
  run_test(f'#define INITIAL_RECORDS {records}\n'+source+timed_extra)
