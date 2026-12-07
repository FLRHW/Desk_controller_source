"""Real controller/USB protocol:ownership, stream framing, leases, reset and protections."""
from test_touch_calibration import fixture,run_test
extra=r'''
static DeviceSettings cfg;
static uint8_t *flight,received[64];static bool busy,blocked,save_ok=true,home=true,touched;
static unsigned prepares,prepare_delay,prepare_abort;
static uint8_t check(const uint8_t *p,unsigned n){uint8_t c=0;while(n--){c^=*p++;for(unsigned i=0;i<8;++i)c=(c<<1)^((c&128)?7:0);}return c;}
bool DeskUSB_TxIdle(void){return !busy;}
bool DeskUSB_Transmit(uint8_t *p,unsigned n){assert(n==64);if(blocked)return false;assert(!busy);flight=p;memcpy(received,p,64);busy=true;assert(check(received,63)==received[63]);return true;}
static bool prepare(void){++prepares;HAL_Delay(prepare_delay);
 if(prepare_abort==1)DeskUSB_Link(false);
 if(prepare_abort==2){uint8_t p[16]={'T','D',1,DESK_STOP};p[15]=check(p,15);DeskUSB_Receive(p,16);}
 return save_ok;}
static void poll(void){if(busy)assert(!memcmp(flight,received,64));DeskUSB_Poll(home,touched,&cfg,prepare);}
static void cycle(unsigned ms){while(ms--){if(motor_output)encoder_counter+=(motor_direction==MOTOR_RAISE?1:-1);HAL_Delay(1);poll();}}
static void frame(uint8_t p[16],unsigned op,unsigned seq,uint32_t arg,uint32_t token){
 memset(p,0,16);p[0]='T';p[1]='D';p[2]=1;p[3]=op;p[4]=seq;p[5]=seq>>8;
 memcpy(p+6,&arg,4);memcpy(p+10,&token,4);p[15]=check(p,15);
}
static unsigned request(unsigned op,unsigned seq,uint32_t arg,uint32_t token){
 busy=false;poll();poll();uint8_t p[16];frame(p,op,seq,arg,token);
 DeskUSB_Receive(p,3);poll();DeskUSB_Receive(p+3,13);poll();
 assert(busy&&received[3]==(op|128)&&received[4]==(uint8_t)seq);return received[6];
}
static unsigned acquire(void){
 busy=false;poll();DeskUSB_Link(true);poll();assert(!DeskUSB_Active());
 assert(request(DESK_ACQUIRE,10,0,0)==DESK_OK);return received[34]|received[35]<<8;
}
static void stopped(void){cycle(60);assert(!motor_output&&!Motor_MovingTo());}
int main(void){
 step=-1;goal=999;tick=0;Settings_Default(&cfg);cfg.saver_seconds=0;cfg.sound_muted=1;
 cfg.counts_configured=1;cfg.counts_per_cm_centi=10000;cfg.min_cm=70;cfg.max_cm=120;
 cfg.memory_cm[0]=91;cfg.memory_cm[1]=92;cfg.memory_cm[2]=93;cfg.raise_current_da=cfg.lower_current_da=50;
 Motor_Init();Encoder_Init();Motor_CurrentInit();Motor_Configure(&cfg);MotorSound_Init(prepare);assert(Motor_SetHeight(90));
 unsigned session=acquire();assert(session&&DeskUSB_Active());
 assert(request(DESK_FIELD,42,SET_SOUND_CURRENT,0)==DESK_OK&&received[48]==30);
 assert(request(DESK_FIELD,43,SET_SOUND_DUTY,0)==DESK_OK&&received[48]==4);
 assert(request(DESK_JOG,11,MOTOR_RAISE,session)==DESK_OK&&prepares==1);cycle(20);assert(motor_output);
 assert(request(DESK_KEEPALIVE,11,0,session)==DESK_SEQUENCE); /* Replays do not renew. */
 cycle(200);assert(motor_output);assert(request(DESK_KEEPALIVE,12,0,session)==DESK_OK);
 cycle(299);assert(DeskUSB_Active());cycle(1);assert(!DeskUSB_Active());stopped();
 assert(request(DESK_JOG,13,MOTOR_RAISE,session)==DESK_SESSION&&!motor_output);
 /* A raw local touch or modal entry revokes ownership before another motion request. */
 session=acquire();assert(request(DESK_JOG,11,MOTOR_RAISE,session)==DESK_OK);cycle(5);
 touched=true;poll();assert(!DeskUSB_Active());touched=false;stopped();
 session=acquire();assert(request(DESK_JOG,11,MOTOR_RAISE,session)==DESK_OK);cycle(5);home=false;poll();assert(!DeskUSB_Active());stopped();
 assert(request(DESK_ACQUIRE,10,0,0)==DESK_BUSY);home=true;
 /* STOP preempts an occupied IN endpoint, independent of session/sequence. */
 session=acquire();assert(request(DESK_JOG,11,MOTOR_RAISE,session)==DESK_OK);cycle(5);
 uint8_t p[16];frame(p,DESK_STOP,99,0,0);DeskUSB_Receive(p,16);poll();assert(!DeskUSB_Active());stopped();busy=false;poll();poll();assert(received[3]==(DESK_STOP|128));
 /* Invalid CRC/noise is inert; parsing resynchronizes and USB packets need not be frames. */
 frame(p,DESK_ACQUIRE,10,0,0);p[15]^=1;unsigned before=prepares;DeskUSB_Receive(p,16);poll();assert(!DeskUSB_Active()&&prepares==before);
 frame(p,DESK_STATUS,77,0,0);DeskUSB_Receive(p,16);busy=false;poll();poll();assert(received[3]==128&&received[4]==77);
 /* Queued overflow aborts active control; heartbeat cannot conceal slow USB transmission. */
 session=acquire();assert(request(DESK_JOG,11,MOTOR_RAISE,session)==DESK_OK);cycle(5);
 frame(p,DESK_KEEPALIVE,12,0,session);for(unsigned i=0;i<5;++i)DeskUSB_Receive(p,16);poll();assert(!DeskUSB_Active());stopped();
 session=acquire();assert(request(DESK_JOG,11,MOTOR_RAISE,session)==DESK_OK);cycle(5);
 DeskUSB_Link(false);poll();assert(!DeskUSB_Active());stopped();
 /* Flash failure cannot enable PWM; arbitrary target bounds and preset validation stay on board. */
 session=acquire();save_ok=false;assert(request(DESK_JOG,11,MOTOR_RAISE,session)==DESK_SAVE_FAILED&&!motor_output);save_ok=true;
 assert(request(DESK_TARGET,12,181,session)==DESK_RANGE&&!motor_output);
 assert(request(DESK_TARGET,13,60,session)==DESK_NOT_READY&&!motor_output);
 assert(request(DESK_PRESET,14,3,session)==DESK_RANGE);
 for(unsigned i=0;i<3;++i){
  unsigned move_seq=i?11:15;
  assert(request(DESK_PRESET,move_seq++, i,session)==DESK_OK);
  for(unsigned j=0;j<2000&&Motor_MovingTo();++j){cycle(1);if(j%100==0)assert(request(DESK_KEEPALIVE,move_seq++,0,session)==DESK_OK);}
  /* New sessions simplify command sequence accounting between independent moves. */
  assert(!Motor_GetFault());request(DESK_STOP,99,0,0);stopped();session=acquire();
 }
 /* Latched overcurrent is never bypassed; Reset requires a continuously renewed3-second hold. */
 assert(request(DESK_JOG,11,MOTOR_RAISE,session)==DESK_OK);cycle(5);for(unsigned i=0;i<4;++i)Motor_CurrentSample(3000,true);cycle(5);
 assert(Motor_GetFault()==MOTOR_FAULT_CURRENT);stopped();
 session=acquire();unsigned seq=11;assert(request(DESK_RESET,seq++,0,session)==DESK_RESET_WAIT);
 for(unsigned i=0;i<29;++i){cycle(100);assert(request(DESK_RESET,seq++,0,session)==DESK_RESET_WAIT);assert(Motor_GetFault());}
 cycle(100);assert(request(DESK_RESET,seq++,0,session)==DESK_OK&&!Motor_GetFault()&&!DeskUSB_Active());
 /* Timed mode uses the same on-board validity gates and motion model. */
 cfg.timed.mode=1;cfg.timed.status=2;cfg.timed.low_cm=70;cfg.timed.high_cm=120;
 cfg.timed.area[0]=cfg.timed.area[1]=250000;cfg.timed.lower_pct=cfg.lower_pct;cfg.timed.raise_pct=cfg.raise_pct;
 cfg.timed.ramp_ds=cfg.ramp_up_ds;cfg.timed.decel_mm=cfg.decel_distance_mm;cfg.timed.min_pwm=cfg.min_pwm_pct;
 Motor_Configure(&cfg);assert(Motor_RestoreHeight(9000));session=acquire();
 assert(request(DESK_PRESET,11,0,session)==DESK_NOT_READY&&!motor_output);request(DESK_STOP,99,0,0);stopped();
 cfg.timed.status=1;Motor_Configure(&cfg);assert(Motor_RestoreHeight(9000));session=acquire();
 assert(request(DESK_PRESET,11,0,session)==DESK_OK);seq=12;
 for(unsigned j=0;j<1500&&Motor_MovingTo();++j){cycle(1);if(j%100==0)assert(request(DESK_KEEPALIVE,seq++,0,session)==DESK_OK);}
 assert(!Motor_MovingTo()&&!Motor_GetFault());int32_t height;assert(Motor_GetHeight(&height)&&height>=9100&&height<9200);
 request(DESK_STOP,99,0,0);stopped();
 session=acquire();physical_limits=2;cycle(1);assert(request(DESK_JOG,11,MOTOR_RAISE,session)==DESK_RANGE&&!motor_output);physical_limits=0;cycle(30);
 request(DESK_STOP,99,0,0);stopped();
 /* Slow persistence can exceed the GUI deadline; cancellation must win.
    No early ACK, drive or retry is allowed while preparation is unfinished. */
 prepare_delay=80;prepare_abort=1;session=acquire();
 frame(p,DESK_JOG,11,MOTOR_LOWER,session);DeskUSB_Receive(p,16);busy=false;poll();poll();
 assert(!motor_output&&!DeskUSB_Active());
 prepare_abort=2;session=acquire();
 assert(request(DESK_JOG,11,MOTOR_LOWER,session)==DESK_SESSION&&!motor_output);
 busy=false;poll();poll();prepare_abort=0;prepare_delay=300;session=acquire();
 assert(request(DESK_JOG,11,MOTOR_LOWER,session)==DESK_SESSION&&!motor_output);
 prepare_delay=0;request(DESK_STOP,99,0,0);stopped();
 /* Once-per-request invalid melody and once-per-completion target melody. */
 cfg.sound_muted=0;Motor_Configure(&cfg);session=acquire();MotorSoundStatus before_sound,after_sound;
 MotorSound_ReadStatus(&before_sound);assert(request(DESK_TARGET,11,0,session)==DESK_NOT_READY);
 MotorSound_ReadStatus(&after_sound);assert(after_sound.requested[MOTOR_SOUND_INVALID]==before_sound.requested[MOTOR_SOUND_INVALID]+1);
 assert(request(DESK_TARGET,11,0,session)==DESK_SEQUENCE);MotorSound_ReadStatus(&before_sound);
 assert(before_sound.requested[MOTOR_SOUND_INVALID]==after_sound.requested[MOTOR_SOUND_INVALID]);
 request(DESK_STOP,99,0,0);stopped();session=acquire();
 MotorSound_ReadStatus(&before_sound);assert(request(DESK_TARGET,11,119,session)==DESK_OK);seq=12;
 for(unsigned j=0;j<1500&&Motor_MovingTo();++j){cycle(1);if(j%100==0)assert(request(DESK_KEEPALIVE,seq++,0,session)==DESK_OK);}
 assert(!Motor_MovingTo()&&!Motor_GetFault());cycle(10);MotorSound_ReadStatus(&after_sound);
 assert(after_sound.requested[MOTOR_SOUND_TARGET]==before_sound.requested[MOTOR_SOUND_TARGET]+1);
 request(DESK_STOP,99,0,0);stopped();
 /* GUI jogs share the manual direction guard, including motor-flip errors. */
 for(unsigned dir=MOTOR_RAISE;dir<=MOTOR_LOWER;++dir){
  DeskUSB_Link(false);poll();Motor_Init();Encoder_Init();Motor_CurrentInit();
  cfg.timed.mode=0;cfg.sound_muted=1;
  Motor_Configure(&cfg);Motor_SetReversed(true);assert(Motor_SetHeight(90));
  session=acquire();assert(request(DESK_JOG,11,dir,session)==DESK_OK);
  cycle(30);assert(Motor_GetFault()==MOTOR_FAULT_WRONG_DIRECTION&&!motor_output);
  cycle(10);assert(!motor_output);request(DESK_STOP,99,0,0);
  assert(Motor_ResetFault());cycle(10);assert(!motor_output);
 }
 /* A connected/renewed GUI jog cannot hide loss of encoder progress. */
 DeskUSB_Link(false);poll();Motor_Init();Encoder_Init();Motor_CurrentInit();
 Motor_Configure(&cfg);assert(Motor_SetHeight(90));session=acquire();
 assert(request(DESK_JOG,11,MOTOR_RAISE,session)==DESK_OK);seq=12;
 for(unsigned i=0;i<1100&&!Motor_GetFault();++i){
  HAL_Delay(1);poll();if(i%100==0)assert(request(DESK_KEEPALIVE,seq++,0,session)==DESK_OK);
 }
 assert(Motor_GetFault()==MOTOR_FAULT_STALL&&!motor_output);
 puts("PASS: USB framing/CRC, settings/status, sessions/sequences, heartbeat expiry, local priority, STOP under backpressure, overflow/disconnect, bounds, dirty-save gate, presets and held fault reset");
}
'''
if __name__=='__main__':
 source=fixture.replace('int main(void){','int calibration_suite_main(void){')
 source=source.replace('__attribute__((weak)) bool DeskUSB_TxIdle(void){return true;}','')
 source=source.replace('__attribute__((weak)) bool DeskUSB_Transmit(uint8_t *bytes,unsigned count){return false;}','')
 run_test(source+extra,diagnostics=True)
