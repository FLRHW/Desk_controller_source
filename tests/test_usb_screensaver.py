"""Real HMI: connect during saver clear, bounded queries, acquire/jog, idle and close."""
from test_touch_calibration import fixture, run_test
extra=r'''
static unsigned clear_count,saver_at,reentered_at,connect_at,next_at,request_at,tx_until;
static unsigned op,seq,session,stage,stop_at,closed_at,max_latency,status_count;
static bool outstanding,moved;
static uint8_t *flight,snapshot[64];
static uint8_t check(const uint8_t*p,unsigned n){uint8_t c=0;while(n--){c^=*p++;for(unsigned i=0;i<8;++i)c=(c<<1)^((c&128)?7:0);}return c;}
bool DeskUSB_TxIdle(void){if(tick<tx_until){assert(!memcmp(flight,snapshot,64));return false;}return true;}
bool DeskUSB_Transmit(uint8_t*p,unsigned n){
 assert(n==64&&outstanding&&DeskUSB_TxIdle()&&check(p,63)==p[63]);
 assert((p[3]&127)==op&&p[4]==(uint8_t)seq&&p[6]==DESK_OK);
 unsigned latency=tick-request_at;if(latency>max_latency)max_latency=latency;assert(latency<75);
 flight=p;memcpy(snapshot,p,64);tx_until=tick+2;outstanding=false;
 if(op==DESK_STATUS){++status_count;if(stage==0 && (p[7]&1)){stage=1;next_at=tick+10;}else next_at=tick+95;}
 else if(op==DESK_ACQUIRE){assert(p[7]&2);session=p[34]|p[35]<<8;stage=2;next_at=tick+10;}
 else if(op==DESK_JOG){stage=3;next_at=tick+30;}
 else if(op==DESK_STOP){stage=4;stop_at=tick;next_at=tick+95;}
 return true;
}
static void clear_band(void){
 ++clear_count;
 if(clear_count==2){saver_at=tick;connect_at=tick+20;}
 if(clear_count==4){reentered_at=tick;longjmp(stop,1);}
}
static void schedule(void){
 if(motor_output)moved=true;
 if(connect_at&&tick==connect_at){DeskUSB_Link(true);next_at=tick+10;}
 if(stop_at && tick==stop_at+11000){DeskUSB_Link(false);closed_at=tick;next_at=0;}
 if(outstanding)assert(tick-request_at<75);
 if(next_at&&tick>=next_at&&!outstanding){
  op=stage==1?DESK_ACQUIRE:stage==2?DESK_JOG:stage==3?DESK_STOP:DESK_STATUS;
  uint32_t arg=op==DESK_JOG?MOTOR_RAISE:0,token=op==DESK_JOG?session:0;
  ++seq;uint8_t p[16]={'T','D',1,op,seq,seq>>8};memcpy(p+6,&arg,4);memcpy(p+10,&token,4);p[15]=check(p,15);
  next_at=0;request_at=tick;outstanding=true;DeskUSB_Receive(p,16);
 }
 if(tick>40000)assert(0);
}
static bool no_point(uint16_t*x,uint16_t*y){return false;}
int main(void){
 point_override=no_point;
 flash=mmap((void*)0x0800f000,4096,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_ANONYMOUS|MAP_FIXED,-1,0);assert(flash!=MAP_FAILED);flash+=2048;memset(flash,255,2048);
 uint16_t raw[3][2];TouchCalibration cal;for(unsigned i=0;i<3;++i)raw_for(0,target[i][0],target[i][1],raw[i]);assert(TouchCal_Build(&cal,raw,target));
 DeviceSettings cfg;Settings_Default(&cfg);cfg.saver_seconds=10;cfg.sound_muted=1;cfg.counts_configured=1;cfg.counts_per_cm_centi=10000;
 cfg.height_saved=1;cfg.saved_height_centi_cm=9000;cfg.raise_current_da=cfg.lower_current_da=50;
 assert(TouchCal_SaveSettings(&cal,&cfg));tick=ready_at=0;step=-1;ready_count=0;goal=999;
 if(setjmp(stop)==0)hmi_main();
 assert(saver_at&&stop_at&&closed_at&&reentered_at>=closed_at+9990&&reentered_at<closed_at+10100);
 assert(moved&&status_count>100&&!motor_output&&!Motor_GetFault()&&!DeskUSB_Active());
 assert(clear_count==4&&max_latency<75);
 printf("PASS: USB wakes saver during clear, STATUS max %u ms, Home control/jog/stop, idle keep-awake and saver resumes after DTR close\n",max_latency);
}
'''
if __name__=='__main__':
 source=fixture.replace('int main(void){','int calibration_suite_main(void){')
 source=source.replace('__attribute__((weak)) bool DeskUSB_TxIdle(void){return true;}','').replace('__attribute__((weak)) bool DeskUSB_Transmit(uint8_t *bytes,unsigned count){return false;}','')
 source=source.replace('void HAL_Delay(uint32_t ms){','static void schedule(void);\nstatic void clear_band(void);\nvoid HAL_Delay(uint32_t ms){')
 source=source.replace('++tick;host_adc_tick();','++tick;schedule();if(motor_output)encoder_counter+=(motor_direction==MOTOR_RAISE?1:-1);host_adc_tick();')
 source=source.replace('void ILI9341_FillScreen(uint16_t c){}','void ILI9341_FillScreen(uint16_t c){clear_band();HAL_Delay(132);}')
 source=source.replace('assert(x+w<=320 && y+h<=240);','assert(x+w<=320 && y+h<=240);if(x==0&&y==0&&w==320&&h==8)clear_band();HAL_Delay((w*h*16+9374)/9375);')
 source=source.replace('if(strcmp(s,"90 cm")==0)','HAL_Delay((strlen(s)*11*23*z*z*16+9374)/9375);if(strcmp(s,"90 cm")==0)')
 source=source.replace('assert(x+strlen(s)*11<=320 && y+23<=240);','assert(x+strlen(s)*11<=320 && y+23<=240);HAL_Delay((strlen(s)*11*23*16+9374)/9375);')
 run_test(source+extra)
