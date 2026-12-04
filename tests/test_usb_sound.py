"""Real USB/motion/sound scheduler: completion/rejection replies and STOP cancellation."""
from test_touch_calibration import fixture, run_test
from test_motor_sound import sound_mock
extra=r'''
static DeviceSettings cfg;
static uint8_t snapshot[64];static unsigned session,sequence;
static uint8_t check(const uint8_t*p,unsigned n){uint8_t c=0;while(n--){c^=*p++;for(unsigned i=0;i<8;++i)c=(c<<1)^((c&128)?7:0);}return c;}
bool DeskUSB_TxIdle(void){return true;}
bool DeskUSB_Transmit(uint8_t*p,unsigned n){assert(n==64&&check(p,63)==p[63]);memcpy(snapshot,p,64);return true;}
static void poll(void){DeskUSB_Poll(true,false,&cfg,prepare_sound);MotorSound_Service(false);}
static void advance(unsigned ms){while(ms--){if(motor_output)encoder_counter+=(motor_direction==MOTOR_RAISE?1:-1);HAL_Delay(1);poll();}}
static unsigned request(unsigned op,unsigned arg){
 poll();++sequence;uint8_t p[16]={'T','D',1,op,sequence,sequence>>8};
 uint32_t token=(op==DESK_ACQUIRE||op==DESK_STOP)?0:session;
 memcpy(p+6,&arg,4);memcpy(p+10,&token,4);p[15]=check(p,15);DeskUSB_Receive(p,16);poll();
 assert(snapshot[3]==(op|128)&&snapshot[4]==(uint8_t)sequence);return snapshot[6];
}
static MotorSoundStatus stats(void){MotorSoundStatus s;MotorSound_ReadStatus(&s);return s;}
static void setup(unsigned height){
 DeskUSB_Link(false);poll();Motor_Stop();
 tick=0;step=-1;goal=999;current_adc_raw=0;current_adc_clipped=false;current_adc_ok=true;physical_limits=0;
 wave=adc_pending=clip_after_stop=stall_timer=false;adc_available=can_prepare=true;adc_mode=starts=restore_count=prepare_count=0;wave_result=3;
 Motor_Init();Encoder_Init();Motor_CurrentInit();Settings_Default(&cfg);assert(Settings_Set(&cfg,SET_ENCODER_SCALE,10000));
 cfg.min_cm=70;cfg.max_cm=120;cfg.memory_cm[0]=91;cfg.raise_current_da=cfg.lower_current_da=50;
 Motor_Configure(&cfg);assert(Motor_SetHeight(height));MotorSound_Init(prepare_sound);
 DeskUSB_Link(true);poll();assert(request(DESK_ACQUIRE,0)==DESK_OK);session=snapshot[34]|snapshot[35]<<8;
}
int main(void){
 for(unsigned fixed=0;fixed<2;++fixed){
  setup(90);assert(request(DESK_PRESET,0)==DESK_OK);bool observed=false;
  for(unsigned i=0;i<2000;++i){
   advance(1);
   if(i%95==94){
    assert(request(DESK_KEEPALIVE,0)==DESK_OK);
    if(snapshot[28]==MOTOR_STOPPED){
     if(snapshot[7]&128)observed=true;
     if(!fixed || !(snapshot[7]&128)){assert(request(DESK_STOP,0)==DESK_OK);break;}
    }
   }
  }
  advance(100);assert(observed&&!Motor_GetFault()&&!motor_output&&!wave);
  assert(stats().requested[MOTOR_SOUND_TARGET]==1);
  if(fixed)assert(stats().completed[MOTOR_SOUND_TARGET]==1&&starts==3);
  else assert(!stats().completed[MOTOR_SOUND_TARGET]&&!starts); /* Old GUI cancels the 250ms guard. */
 }
 for(unsigned fixed=0;fixed<2;++fixed){
  setup(70);assert(request(DESK_JOG,MOTOR_LOWER)==DESK_RANGE);
  assert((snapshot[7]&128)&&snapshot[28]==MOTOR_STOPPED&&!motor_output);
  if(fixed){
   for(unsigned i=0;i<1200&&(snapshot[7]&128);i+=95){advance(95);assert(request(DESK_KEEPALIVE,0)==DESK_OK);}
   assert(!(snapshot[7]&128)&&stats().completed[MOTOR_SOUND_INVALID]==1&&starts==2);
  }
  assert(request(DESK_STOP,0)==DESK_OK);advance(100);
  assert(!MotorSound_Busy()&&!Motor_GetFault()&&!motor_output&&!wave);
  assert(stats().requested[MOTOR_SOUND_INVALID]==1);
  if(!fixed)assert(!stats().completed[MOTOR_SOUND_INVALID]&&!starts);
 }
 /* Explicit STOP must still cancel a note already playing. */
 setup(70);assert(request(DESK_JOG,MOTOR_LOWER)==DESK_RANGE);
 advance(95);assert(request(DESK_KEEPALIVE,0)==DESK_OK);advance(95);assert(request(DESK_KEEPALIVE,0)==DESK_OK);advance(70);assert(wave);
 assert(request(DESK_STOP,0)==DESK_OK);advance(100);assert(!wave&&!MotorSound_Busy()&&!stats().completed[MOTOR_SOUND_INVALID]);
 /* Muted prohibited actions don't advertise a notification to wait for. */
 setup(70);cfg.sound_muted=1;Motor_Configure(&cfg);assert(request(DESK_JOG,MOTOR_LOWER)==DESK_RANGE);assert(!(snapshot[7]&128)&&!starts);
 puts("PASS: real USB sound-busy snapshot, old STOP reproduces both missing melodies, wait-for-quiet completes once, explicit STOP cancels active note and muted action is immediate");
}
'''
if __name__=='__main__':
 source=fixture.replace('int main(void){','int calibration_suite_main(void){')
 source=source.replace('__attribute__((weak)) bool DeskUSB_TxIdle(void){return true;}','').replace('__attribute__((weak)) bool DeskUSB_Transmit(uint8_t *bytes,unsigned count){return false;}','')
 source=source.replace('static bool motor_output;','static bool wave;static unsigned wave_result;\nstatic bool motor_output;')
 source=source.replace('void MotorIO_Off(void){','void MotorIO_Off(void){wave=false;if(wave_result==0)wave_result=3;')
 backend=sound_mock.replace('static bool wave,','static bool ').replace('wave_result=3;','wave_result;')
 run_test(source+backend+extra,diagnostics=True)
