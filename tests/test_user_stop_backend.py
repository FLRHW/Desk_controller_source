"""Real controller/TIM2/TIM6/ADC50ms release, preset cancel and runtime stop."""
from test_fault_restart_backend import run_backend,test as baseline
helpers='static bool encoder_ok=true;static uint32_t encoder_epoch=1;\n'+baseline.split('int main(void){')[0].replace('.ready=true,.epoch=1','.ready=encoder_ok,.epoch=encoder_epoch')
extra=r'''
static DeviceSettings cfg;
static void setup(unsigned limit){
 tick=0;count=0;injected_raw=0;encoder_ok=true;encoder_epoch=1;
 ga.input=BOT_filt_Pin|TOP_filt_Pin;Motor_Init();Motor_CurrentInit();Settings_Default(&cfg);
 cfg.counts_configured=1;cfg.counts_per_cm_centi=10000;cfg.raise_pct=95;cfg.lower_pct=70;
 cfg.raise_current_da=cfg.lower_current_da=limit;cfg.min_pwm_pct=90;
 Motor_Configure(&cfg);assert(Motor_SetHeight(90));
}
static void manual(MotorDirection d){Motor_Request(d,d==MOTOR_RAISE?95:70);advance(3,false);assert(output()&&!Motor_GetFault());}
static unsigned phases;
static void quarter(void){
 tim6.CNT=0;tim6.update=true;MotorIO_CurrentTimerIRQ();
 if(adc.it&&adc.started)MotorIO_SoundADCIRQ();
 if(++phases%4==0){++tick;Motor_Service();Motor_Tick1ms(tick);}
}
int main(void){
 for(unsigned d=0;d<2;++d){
  setup(50);manual(d?MOTOR_LOWER:MOTOR_RAISE);unsigned initial=tim.CCR1,polarity=gb.latch,reads=sample_at;
  Motor_Release();assert(Motor_GetState()==MOTOR_STOPPING&&MotorIO_CurrentRampActive()&&cutoff_total==200);
  phases=0;
  for(unsigned q=1;q<=200;++q){
   Motor_UserStop();Motor_Release(); /* Polling must not reset deadline. */
   Motor_Request(d?MOTOR_RAISE:MOTOR_LOWER,100);assert(!Motor_MoveTo(120));
   quarter();assert(tim.CCR1==initial*(200-q)/200);
   if(q<200){assert(output()&&gb.latch==polarity&&sample_at==reads+q);}
  }
  assert(!output()&&!MotorIO_CurrentRampActive()&&!Motor_MovingTo()&&!Motor_GetFault());
  assert(Motor_GetState()==MOTOR_STOPPED&&!tim6.enabled);
 }
 /* Encoder counts through the taper remain part of measured height. */
 setup(50);manual(MOTOR_RAISE);Motor_UserStop();phases=0;
 for(unsigned q=0;q<200;++q){if(output())++count;quarter();}
 int32_t height;assert(Motor_GetHeight(&height)&&height==9200);
 /* Cancelled preset stops at its target if that is reached during50ms. */
 setup(50);assert(Motor_MoveTo(91));advance(3,false);Motor_UserStop();count=100;++tick;Motor_Tick1ms(tick);
 assert(!output()&&!Motor_GetFault()&&!Motor_TakeTargetReached());
 setup(50);assert(Motor_SetHeight(179));manual(MOTOR_RAISE);Motor_UserStop();count=100;++tick;Motor_Tick1ms(tick);
 assert(!output()&&!Motor_GetFault()); /* Configured Max=180. */
 /* Test-mode software overtravel must not truncate a50ms release taper. */
 setup(50);Motor_TestMode(true);assert(Motor_SetHeight(180));manual(MOTOR_RAISE);
 Motor_UserStop();count=100;phases=0;
 for(unsigned q=1;q<=200;++q){quarter();if(q<200)assert(output());}
 assert(!output()&&!Motor_GetFault());Motor_TestMode(false);
 /* Reversal guard begins at actual OFF, not at the user's initial release. */
 setup(50);manual(MOTOR_RAISE);Motor_UserStop();phases=0;for(unsigned q=0;q<200;++q)quarter();
 unsigned off_at=tick;for(unsigned i=0;i<249;++i){Motor_Request(MOTOR_LOWER,70);advance(1,false);}
 assert(!output());
 Motor_Request(MOTOR_LOWER,70);advance(4,false);assert(output()&&gb.latch==INb_Pin&&tick-off_at>=250);Motor_Stop();
 /* Max runtime latches now but tapers for50ms, including user-stop polling. */
 setup(50);cfg.max_run_seconds=1;Motor_Configure(&cfg);assert(Motor_SetHeight(90));assert(Motor_MoveTo(100));
 while(!Motor_GetFault()){advance(1,false);assert(tick<200);}
 assert(Motor_GetFault()==MOTOR_FAULT_RUN_TIME&&MotorIO_CurrentRampActive()&&cutoff_total==200);
 unsigned remaining=cutoff_steps;phases=0;
 for(unsigned q=0;q<remaining;++q){Motor_UserStop();Motor_Release();quarter();}
 assert(!output()&&Motor_GetFault()==MOTOR_FAULT_RUN_TIME);
 /* Overcurrent switches50ms release to1ms, starting at reduced duty. */
 setup(10);manual(MOTOR_RAISE);Motor_UserStop();phases=0;for(unsigned q=0;q<40;++q)quarter();
 unsigned reduced=tim.CCR1;injected_raw=1000;
 for(unsigned q=0;q<4&&!Motor_GetFault();++q)quarter();
 assert(Motor_GetFault()==MOTOR_FAULT_CURRENT&&cutoff_total==4&&cutoff_counts<=reduced);
 injected_raw=0;for(unsigned q=0;q<4&&MotorIO_CurrentRampActive();++q)quarter();assert(!output());
 /* A50ms user stop remains bounded across millisecond tick wrap. */
 setup(50);manual(MOTOR_RAISE);tick=UINT32_MAX-20;Motor_UserStop();phases=0;
 for(unsigned q=0;q<200;++q)quarter();assert(!output()&&!Motor_GetFault());
 /* Same escalation during runtime taper, preserving the first fault reason. */
 setup(10);cfg.max_run_seconds=1;Motor_Configure(&cfg);assert(Motor_SetHeight(90));assert(Motor_MoveTo(100));
 while(!Motor_GetFault())advance(1,false);
 assert(Motor_GetFault()==MOTOR_FAULT_RUN_TIME);injected_raw=1000;phases=0;
 for(unsigned q=0;q<4&&cutoff_total==200;++q)quarter();assert(cutoff_total==4);
 injected_raw=0;for(unsigned q=0;q<4&&MotorIO_CurrentRampActive();++q)quarter();assert(!output()&&Motor_GetFault()==MOTOR_FAULT_RUN_TIME);
 /* A completely lost timer/ADC path during runtime taper cuts off at2ms. */
 setup(50);cfg.max_run_seconds=1;Motor_Configure(&cfg);assert(Motor_SetHeight(90));assert(Motor_MoveTo(100));
 while(!Motor_GetFault())advance(1,false);
 tick+=2;Motor_Tick1ms(tick);assert(!output()&&Motor_GetFault()==MOTOR_FAULT_RUN_TIME);
 for(unsigned why=0;why<7;++why){
  setup(50);manual(MOTOR_RAISE);Motor_UserStop();phases=0;quarter();
  if(why==0)Motor_Stop();
  if(why==1)Motor_EmergencyStop();
  if(why==2){ga.input&=~TOP_filt_Pin;quarter();}
  if(why==3)Motor_CurrentSample(4095,true);
  if(why==4)Motor_CurrentError();
  if(why==5){encoder_epoch=2;++tick;Motor_Tick1ms(tick);}
  if(why==6){tick+=51;Motor_Service();Motor_Tick1ms(tick);}
  assert(!output()&&!MotorIO_CurrentRampActive());
 }
 puts("PASS: both-direction200-step50ms release/cancel/runtime taper, idempotent polling, no restart, continued ADC/height, target/bound caps, reversal deadtime,1ms overcurrent escalation and hard-fault overrides");
}
'''
if __name__=='__main__':run_backend(helpers+extra)
