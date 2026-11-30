"""Exact ordinary-motion trip evidence, retention/replacement and 8 A ceilings."""
from test_touch_calibration import fixture,run_test
from test_current_envelope import extra
helpers=extra[:extra.index('int main(void){')]
main=r'''
static MotorFaultDetail detail(void){MotorFaultDetail d;Motor_ReadFaultDetail(&d);return d;}
static unsigned ma(unsigned raw){return ((uint64_t)raw*3300*1540+(4095*620)/2)/(4095*620);}
int main(void){
 for(unsigned dir=0;dir<2;++dir)for(unsigned point=1;point<=3;++point){
  setup();assert(!detail().reason);Motor_ReadFaultDetail(NULL);
  start(dir?MOTOR_LOWER:MOTOR_RAISE);
  unsigned elapsed=point==1?1:cfg.envelope[dir].time_ms[point-2];
  if(elapsed>1)sample_ms(elapsed-1,0);
  sample_ms(1,3000);
  MotorFaultDetail d=detail();assert(d.reason==MOTOR_FAULT_CURRENT&&d.point==point&&d.elapsed_ms==elapsed);
  assert(d.direction==(dir?MOTOR_LOWER:MOTOR_RAISE)&&d.milliamps==ma(3000)&&!d.clipped);
  assert(d.limit_milliamps==(point==3?10:cfg.envelope[dir].current_da[point-1])*100);
  /* Stopped samples, release, reset, reconfigure and new movement do not rewrite evidence. */
  Motor_CurrentSample(0,false);Motor_Release();assert(Motor_ResetFault());
  Motor_Configure(&cfg);MotorFaultDetail same=detail();assert(!memcmp(&d,&same,sizeof d));
  start(dir?MOTOR_LOWER:MOTOR_RAISE);sample_ms(1,0);same=detail();assert(!memcmp(&d,&same,sizeof d));
  Motor_CurrentError();assert(Motor_GetFault()==MOTOR_FAULT_SENSE&&!detail().reason);
 }
 setup();start(MOTOR_RAISE);sample_ms(1,3000);assert(detail().reason);
 Motor_EmergencyStop();assert(Motor_GetFault()==MOTOR_FAULT_EMERGENCY&&!detail().reason);
 /* Mean is the actual triggering window, not peak/latest/off-state current. */
 setup();cfg.envelope[0].current_da[0]=10;Motor_Configure(&cfg);start(MOTOR_RAISE);
 Motor_CurrentSample(0,true);for(unsigned i=0;i<3;++i)Motor_CurrentSample(1000,true);
 assert(detail().milliamps==ma(750)&&detail().limit_milliamps==1000);
 /* Saturation has stage/time/limit but no fabricated current estimate. */
 for(unsigned point=1;point<=3;++point){setup();start(MOTOR_RAISE);
  unsigned elapsed=point==1?0:cfg.envelope[0].time_ms[point-2];
  if(elapsed)sample_ms(elapsed,0);
  Motor_CurrentSample(4095,true);assert(detail().reason==MOTOR_FAULT_SENSE&&detail().clipped&&detail().point==point);
  assert(detail().elapsed_ms==elapsed&&!detail().milliamps);
 }
 setup();cfg.envelope[0].current_da[0]=0;Motor_Configure(&cfg);start(MOTOR_RAISE);
 Motor_CurrentSample(4095,true);assert(detail().clipped&&!detail().limit_milliamps);
 /* Allowed clipping + finite limit can trip current, but its current is indeterminate. */
 setup();cfg.startup_clip_flags=1;Motor_Configure(&cfg);start(MOTOR_RAISE);sample_ms(1,4095);
 assert(detail().reason==MOTOR_FAULT_CURRENT&&detail().clipped&&!detail().milliamps);
 /* Tick wrap does not distort elapsed evidence. */
 setup();tick=UINT32_MAX-8;Motor_Configure(&cfg);start(MOTOR_RAISE);sample_ms(9,0);sample_ms(1,3000);
 assert(detail().point==2&&detail().elapsed_ms==10);
 setup();assert(!detail().reason);
 uint32_t v;
 SettingField fields[]={SET_RAISE_CURRENT,SET_LOWER_CURRENT,SET_RAISE_I1,SET_RAISE_I2,SET_LOWER_I1,SET_LOWER_I2};
 for(unsigned i=0;i<6;++i){Settings_Default(&cfg);
  assert(Settings_Parse(fields[i],"8.0",&v)&&v==80&&Settings_Set(&cfg,fields[i],80));
  assert(Settings_InputAllowed(fields[i],"8.0")&&!Settings_InputAllowed(fields[i],"8.1"));
  assert(!Settings_Parse(fields[i],"8.1",&v)&&!Settings_Set(&cfg,fields[i],81));
 }
 /* Full-scale change does not bypass clipping or change the real 8 A comparator. */
 setup();cfg.raise_current_da=cfg.lower_current_da=80;
 cfg.envelope[0]=(CurrentEnvelope){.current_da={80,80},.time_ms={10,50}};
 Motor_Configure(&cfg);start(MOTOR_RAISE);sample_ms(1,3950);assert(!Motor_GetFault());
 sample_ms(1,4050);assert(detail().reason==MOTOR_FAULT_CURRENT&&detail().limit_milliamps==8000&&!detail().clipped);
 puts("PASS: exact all-point/direction elapsed/mean/limit snapshots, reset retention, new-fault replacement, ADC clipping/Unlimited, wrap and 8 A ceilings");
}
'''
if __name__=='__main__':run_test(fixture.replace('int main(void){','int calibration_suite_main(void){')+helpers+main)
