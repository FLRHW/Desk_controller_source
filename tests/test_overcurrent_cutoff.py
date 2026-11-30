"""Full backend1ms taper waveform,620ohm conversion and hard-stop priority."""
from test_fault_restart_backend import run_backend,test as baseline
helpers=baseline.split('int main(void){')[0]
extra=r'''
static DeviceSettings cfg;
static void setup(bool permission){
 tick=0;count=0;injected_raw=0;ga.input=BOT_filt_Pin|TOP_filt_Pin;
 Motor_Init();Motor_CurrentInit();Settings_Default(&cfg);
 cfg.counts_configured=1;cfg.counts_per_cm_centi=10000;cfg.raise_pct=95;
 cfg.raise_current_da=cfg.lower_current_da=10;
 if(permission){cfg.envelope[0].time_ms[0]=10;cfg.envelope[0].time_ms[1]=50;cfg.startup_clip_flags=1;}
 Motor_Configure(&cfg);assert(Motor_SetHeight(90));
}
static void fault(void){
 injected_raw=1000;assert(Motor_MoveTo(100));advance(3,false);
 assert(Motor_GetFault()==MOTOR_FAULT_CURRENT&&MotorIO_CurrentRampActive());
 assert(output()&&tim.CCR1==9500&&tim.preload&&tim6.enabled&&adc.it);
 assert(Motor_MovingTo()); /* Preset cleanup must wait, not truncate the taper. */
 injected_raw=0;
}
static void quarter(void){
 tim6.CNT=0;tim6.update=true;MotorIO_CurrentTimerIRQ();
 if(adc.it&&adc.started)MotorIO_SoundADCIRQ();
}
int main(void){
 setup(false);fault();unsigned direction=gb.latch,reads=sample_at;
 const unsigned compare[]={7125,4750,2375,0};
 for(unsigned q=0;q<4;++q){
  /* New requests cannot resurrect or extend the faulted drive. */
  Motor_Request(MOTOR_LOWER,100);assert(!Motor_MoveTo(120));
  quarter();assert(tim.CCR1==compare[q]);
  if(q<3){assert(output()&&gb.latch==direction&&sample_at==reads+q+1&&MotorIO_CurrentRampActive());}
 }
 assert(!output()&&!gb.latch&&!tim6.enabled&&!MotorIO_CurrentRampActive()&&!Motor_MovingTo());
 assert(Motor_GetFault()==MOTOR_FAULT_CURRENT);
 injected_raw=0;assert(Motor_ResetFault());advance(300,false);
 assert(Motor_MoveTo(100));advance(3,true);assert(output()&&tim.preload&&tim.CCR1==9500);
 MotorCurrent current;Motor_ReadCurrent(&current);assert(current.state==MOTOR_CURRENT_VALID&&!current.milliamps);
 Motor_Stop();
 /* Each path is immediate, except release preserves the existing shorter fault taper. */
 for(unsigned why=0;why<9;++why){
  setup(why==8);fault();quarter();assert(output());
  switch(why){
  case 0:Motor_Stop();break;
  case 1:Motor_Release();assert(MotorIO_CurrentRampActive());quarter();quarter();quarter();break;
  case 2:Motor_EmergencyStop();break;
  case 3:ga.input&=~TOP_filt_Pin;quarter();break;
  case 4:tim6.CNT=60;tim6.update=true;MotorIO_CurrentTimerIRQ();break;
  case 5:Motor_CurrentSample(4095,true);break;
  case 6:Motor_CurrentError();break;
  case 7:tick+=2;Motor_Tick1ms(tick);break;
  case 8:Motor_CurrentSample(4095,true);break; /* Even with startup permission. */
  }
  assert(!output()&&!tim6.enabled&&!MotorIO_CurrentRampActive());
 }
 /* Stalled acquisition and ADC overrun abort rather than continue the taper. */
 setup(false);fault();tim6.CNT=0;tim6.update=true;MotorIO_CurrentTimerIRQ();assert(adc_pending);
 tim6.update=true;MotorIO_CurrentTimerIRQ();assert(!output());MotorIO_SoundADCIRQ();
 setup(false);fault();tim6.CNT=0;tim6.update=true;MotorIO_CurrentTimerIRQ();adc.over=true;
 MotorIO_SoundADCIRQ();assert(!output()&&!MotorIO_CurrentRampActive());
 /* Primary clipping never initiates the controlled ramp. */
 setup(false);injected_raw=4095;assert(Motor_MoveTo(100));advance(3,false);
 assert(Motor_GetFault()==MOTOR_FAULT_SENSE&&!output()&&!MotorIO_CurrentRampActive());
 /* Conversion is shared with sound and is numerically620ohm. */
 setup(false);cfg.raise_current_da=cfg.lower_current_da=50;Motor_Configure(&cfg);
 injected_raw=1000;assert(Motor_MoveTo(100));advance(3,false);Motor_ReadCurrent(&current);
 assert(current.state==MOTOR_CURRENT_VALID&&current.adc_raw==1000&&current.milliamps==2002);
 puts("PASS:620ohm current scaling, exact95->71.25->47.5->23.75->0% four-step taper, ADC during taper, fault latch/no resurrection, preset wait, reset/preload restoration and immediate hard-stop/emergency/limit/clip/acquisition/watchdog overrides and release preserves the shorter fault taper");
}
'''
if __name__=='__main__':run_backend(helpers+extra)
