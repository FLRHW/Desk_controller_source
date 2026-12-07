"""Execute the production scheduler with async ADC and exclusive hardware seams."""
from test_touch_calibration import fixture,run_test
sound_mock=r'''
static bool wave,adc_pending,adc_tag,adc_available=true,can_prepare=true,clip_after_stop,stall_timer;
static unsigned adc_mode,adc_tick,restore_count,prepare_count,starts,ends[20],freqs[20],durations[20],duties[20],start_times[20];
static unsigned wave_end,wave_result=3;
static bool prepare_sound(void){++prepare_count;assert(!wave&&!motor_output);return can_prepare;}
bool MotorIO_SoundAvailable(void){return adc_available;}
void MotorIO_SoundDirection(void){assert(!motor_output&&!wave);}
void MotorIO_SoundStart(unsigned f,unsigned ms,unsigned d){
 assert(!motor_output&&!wave&&MotorSound_Driving());assert(starts<20);
 freqs[starts]=f;durations[starts]=ms;duties[starts]=d;start_times[starts++]=tick;
 wave_end=tick+(((f*ms+999U)/1000U)*1000U+f-1U)/f;wave=true;wave_result=0;
}
unsigned MotorIO_SoundResult(void){if(wave&&!stall_timer&&(uint32_t)(tick-wave_end)<0x80000000U){wave=false;wave_result=1;ends[starts-1]=tick;}return wave_result;}
void MotorIO_SoundRestore(void){assert(!wave);++restore_count;}
int MotorIO_CurrentPoll(uint16_t*raw,bool*active,bool start){
 if(adc_mode==5&&starts==2&&!wave&&wave_result==1)return -1;
 if(adc_pending){
  if(adc_mode==3)return (uint32_t)(tick-adc_tick)>=2?-1:0;
  if(tick==adc_tick)return 0;
  adc_pending=false;*active=adc_tag;
  *raw=adc_mode==2&&adc_tag?4095:adc_mode==1&&!adc_tag?4095:
       clip_after_stop&&adc_tag&&!wave?4095:adc_mode==4&&adc_tag?2800:0;
  return 1;
 }
 if(!start)return 2;
 adc_pending=true;adc_tag=wave;adc_tick=tick;return 0;
 }
bool MotorIO_SoundSampleStart(void){
 uint16_t raw;bool active;int r=MotorIO_CurrentPoll(&raw,&active,true);
 if(r<0)return false;
 if(r==1){MotorSound_Sample(raw,active);if(MotorSound_Sampling())(void)MotorIO_CurrentPoll(&raw,&active,true);}
 return true;
}
'''
extra=r'''
static DeviceSettings cfg;static bool audio_edges;
static void setup(void){
 tick=0;current_adc_ok=true;current_adc_clipped=false;current_adc_raw=0;physical_limits=0;
 wave=adc_pending=clip_after_stop=stall_timer=audio_edges=false;adc_available=can_prepare=true;
 adc_mode=restore_count=prepare_count=starts=0;wave_result=3;
 Motor_Init();Encoder_Init();Motor_CurrentInit();Settings_Default(&cfg);
 assert(Settings_Set(&cfg,SET_ENCODER_SCALE,10000));cfg.raise_current_da=cfg.lower_current_da=50;
 Motor_Configure(&cfg);assert(Motor_SetHeight(90));MotorSound_Init(prepare_sound);
}
static void advance(unsigned n,bool service){for(unsigned i=0;i<n;++i){++tick;if(audio_edges&&wave)++encoder_counter;Encoder_Tick1ms(tick);host_adc_tick();Motor_Tick1ms(tick);if(service){MotorSound_Service(false);Motor_Service();}}}
static MotorSoundStatus stats(void){MotorSoundStatus s;MotorSound_ReadStatus(&s);return s;}
static void start(void){MotorSound_Service(false);advance(255,true);assert(wave);}
int main(void){
 const unsigned f[4][4]={{160,110},{0},{1200,1600},{900,1200,1600}};
 const unsigned ms[4][4]={{55,55},{0},{55,65},{90,90,180}};
 const unsigned counts[]={2,0,2,3};
 for(unsigned event=0;event<MOTOR_SOUND_COUNT;++event){
  if(!counts[event]){setup();MotorSound_Notify((MotorSoundEvent)event);advance(1300,true);assert(!starts&&!MotorSound_Busy()&&!stats().requested[event]);continue;}
  setup();adc_mode=1;MotorSound_Notify(event);MotorSound_Service(false);advance(1300,true);
  assert(starts==counts[event]&&!wave&&!MotorSound_Busy()&&!Motor_GetFault()&&restore_count==1);
  assert(stats().completed[event]==1&&stats().off_clipped&&stats().active_samples&&stats().last_event==event&&stats().last_reason==MOTOR_SOUND_DONE&&stats().notes_started==counts[event]);
  for(unsigned j=0;j<starts;++j){assert(freqs[j]==f[event][j]&&durations[j]==ms[event][j]&&duties[j]==cfg.sound_duty_pct);if(j)assert(start_times[j]-ends[j-1]==30);}
  advance(2000,true);assert(starts==counts[event]&&stats().completed[event]==1);
 }
 /* The one saved duty applies to every playable event at both range ends. */
 const unsigned shared[]={1,4,20,50};
 for(unsigned d=0;d<4;++d)for(unsigned event=0;event<MOTOR_SOUND_COUNT;++event)if(counts[event]){
  setup();cfg.sound_duty_pct=shared[d];Motor_Configure(&cfg);
  MotorSound_Notify((MotorSoundEvent)event);MotorSound_Service(false);advance(1300,true);
  assert(starts==counts[event]&&!Motor_GetFault()&&stats().completed[event]==1);
  for(unsigned j=0;j<starts;++j)assert(duties[j]==shared[d]);
 }
 setup();Motor_Request(MOTOR_RAISE,50);advance(5,true);MotorSound_Notify(MOTOR_SOUND_SAVED);advance(30,true);assert(motor_output&&!wave&&!starts&&stats().suppressed);Motor_Stop();
 setup();MotorSound_Notify(MOTOR_SOUND_INVALID);Motor_Request(MOTOR_RAISE,50);advance(10,true);assert(motor_output&&!starts&&!MotorSound_Busy());Motor_Stop();
 setup();MotorSound_Notify(MOTOR_SOUND_SAVED);MotorSound_Service(false);advance(315,true);assert(starts==1&&!wave);MotorSound_Service(true);advance(300,true);assert(starts==1&&!stats().completed[2]);
 setup();adc_mode=5;MotorSound_Notify(MOTOR_SOUND_SAVED);MotorSound_Service(false);advance(800,true);assert(starts==2&&Motor_GetFault()==MOTOR_FAULT_SENSE&&!stats().completed[2]);
 setup();MotorSound_Notify(MOTOR_SOUND_SAVED);start();MotorSound_Service(true);assert(!wave);advance(3,true);assert(!MotorSound_Busy()&&!stats().completed[2]);
 setup();MotorSound_Notify(MOTOR_SOUND_SAVED);start();unsigned off=tick;Motor_Request(MOTOR_LOWER,50);assert(!wave);advance(3,true);assert(!MotorSound_Driving()&&!motor_output);
 for(unsigned i=0;i<260;++i){Motor_Request(MOTOR_LOWER,50);advance(1,true);}assert(motor_output&&tick-off>=250);Motor_Stop();assert(!motor_output);
 setup();MotorSound_Notify(MOTOR_SOUND_SAVED);start();advance(50,false);assert(!wave&&Motor_GetFault()==MOTOR_FAULT_TIMEOUT);advance(3,true);assert(!stats().completed[2]);
 setup();stall_timer=true;MotorSound_Notify(MOTOR_SOUND_INVALID);MotorSound_Service(false);advance(500,true);assert(!wave&&Motor_GetFault()==MOTOR_FAULT_TIMEOUT&&!stats().completed[0]);
 setup();MotorSound_Notify(MOTOR_SOUND_SAVED);start();physical_limits=1;advance(1,true);assert(!wave&&!Motor_GetFault());advance(3,true);assert(!MotorSound_Busy());
 setup();MotorSound_Notify(MOTOR_SOUND_SAVED);start();Motor_EmergencyStop();assert(!wave&&Motor_GetFault()==MOTOR_FAULT_EMERGENCY);advance(3,true);assert(!MotorSound_Busy());
 for(unsigned mode=2;mode<=4;++mode){setup();adc_mode=mode;MotorSound_Notify(MOTOR_SOUND_SAVED);MotorSound_Service(false);advance(700,true);assert(!wave&&!stats().completed[2]&&Motor_GetFault()==(mode==4?MOTOR_FAULT_CURRENT:MOTOR_FAULT_SENSE));assert(stats().requested[1]==0);advance(1000,true);assert(stats().requested[1]==0);}
 /* A sample started in the last driven half-cycle still clips after normal end. */
 setup();clip_after_stop=true;MotorSound_Notify(MOTOR_SOUND_SAVED);MotorSound_Service(false);advance(700,true);assert(Motor_GetFault()==MOTOR_FAULT_SENSE&&!stats().completed[2]);
 /* A pending active conversion cannot disappear when a motion command preempts. */
 setup();MotorSound_Notify(MOTOR_SOUND_SAVED);start();while(!adc_pending)advance(1,true);clip_after_stop=true;Motor_Request(MOTOR_RAISE,50);advance(3,true);assert(Motor_GetFault()==MOTOR_FAULT_SENSE&&!motor_output);
 /* Tracking and absolute reference continue through audible excitation. */
 setup();audio_edges=true;MotorSound_Notify(MOTOR_SOUND_TARGET);MotorSound_Service(false);advance(1300,true);int32_t height;assert(Motor_GetHeight(&height)&&height>9000&&stats().completed[3]==1);
 setup();MotorSound_Notify(MOTOR_SOUND_TARGET);start();while(!adc_pending)advance(1,true);clip_after_stop=true;Motor_EmergencyStop();advance(4,true);assert(Motor_GetFault()==MOTOR_FAULT_EMERGENCY&&!wave);
 /* Every existing latched fault remains latched and cannot energise a melody. */
 setup();current_adc_raw=4095;current_adc_clipped=true;for(unsigned i=0;i<40;++i){Motor_Request(MOTOR_RAISE,50);advance(1,true);}assert(Motor_GetFault()==MOTOR_FAULT_SENSE);
 unsigned before=stats().requested[1];for(unsigned i=0;i<20;++i)Motor_Service();assert(stats().requested[1]==before);
 MotorSound_Notify(MOTOR_SOUND_SAVED);MotorSound_Service(false);advance(1000,true);assert(!starts&&!wave&&Motor_GetFault()==MOTOR_FAULT_SENSE&&!Motor_ResetFault());
 for(unsigned why=0;why<3;++why){setup();if(why==0)can_prepare=false;if(why==1)physical_limits=2;if(why==2)assert(Motor_BeginTeach());MotorSound_Notify(MOTOR_SOUND_SAVED);MotorSound_Service(false);advance(700,true);assert(!starts&&!wave&&!MotorSound_Busy());assert(stats().last_reason==(why==0?MOTOR_SOUND_HEIGHT_SAVE:why==1?MOTOR_SOUND_LIMIT_SWITCH:MOTOR_SOUND_TEACHING));}
 /* Motion startup exceptions must never weaken sound clipping protection. */
 setup();cfg.envelope[0].time_ms[0]=10;cfg.envelope[0].time_ms[1]=50;
 cfg.envelope[0].current_da[0]=0;cfg.startup_clip_flags=1;Motor_Configure(&cfg);
 adc_mode=2;MotorSound_Notify(MOTOR_SOUND_SAVED);MotorSound_Service(false);advance(700,true);
 assert(Motor_GetFault()==MOTOR_FAULT_SENSE&&!wave&&!stats().completed[2]);
 /* Operating endpoints allow notifications but still block outward travel. */
 for(unsigned end=0;end<2;++end){
  setup();assert(Motor_SetHeight(end?cfg.max_cm:cfg.min_cm));MotorSound_Notify(MOTOR_SOUND_SAVED);MotorSound_Service(false);advance(900,true);
  assert(stats().completed[2]==1&&starts==2&&!Motor_GetFault());
  for(unsigned i=0;i<300;++i){Motor_Request(end?MOTOR_RAISE:MOTOR_LOWER,50);advance(1,true);}
  assert(!motor_output&&!Motor_GetFault());
 }
 /* Encoder epoch loss cancels sound without zeroing counts or clearing its fault. */
 setup();MotorSound_Notify(MOTOR_SOUND_SAVED);start();Encoder_Init();advance(1,true);assert(!wave&&Motor_GetFault()==MOTOR_FAULT_ENCODER);
 setup();tick=UINT32_MAX-400;MotorSound_Notify(MOTOR_SOUND_TARGET);MotorSound_Service(false);advance(1300,true);assert(stats().completed[3]==1&&!Motor_GetFault());
 /* Completion flag only on actual target crossing, including configured bound. */
 setup();assert(Motor_SetHeight(179));assert(Motor_MoveTo(180));for(unsigned i=0;i<200;++i){if(motor_output)++encoder_counter;advance(1,true);}assert(Motor_TakeTargetReached()&&!Motor_TakeTargetReached()&&!motor_output);
 setup();assert(Motor_MoveTo(100));advance(10,true);Motor_Stop();assert(!Motor_TakeTargetReached());
 puts("PASS: exact three melodies/gaps/shared duty and ignored reserved Fault ID, once-only, nonblocking service, touch/motion/stop/emergency preemption, lease/timer/ADC/current/limit/epoch gates, active/off/final-conversion clipping, latched-fault suppression, prepare failure, tick wrap, target completion reasons");
}
'''
if __name__=='__main__':
 source=fixture.replace('int main(void){','int calibration_suite_main(void){')
 source=source.replace('static bool motor_output;', 'static bool wave;\nstatic unsigned wave_result;\nstatic bool motor_output;')
 source=source.replace('void MotorIO_Off(void){','void MotorIO_Off(void){wave=false;if(wave_result==0)wave_result=3;')
 source=source.replace('    assert(motor_direction!=MOTOR_STOP', '    assert(!wave);\n    assert(motor_direction!=MOTOR_STOP')
 backend=sound_mock.replace('static bool wave,','static bool ').replace('wave_result=3;','wave_result;')
 run_test(source+backend+extra, diagnostics=True)
