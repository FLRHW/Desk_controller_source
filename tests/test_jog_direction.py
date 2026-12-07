"""Manual direction inference, reset, diagnostic isolation and retained protection."""
from test_touch_calibration import fixture, run_test
extra = r'''
static DeviceSettings cfg;
static void setup(bool reference){
 tick=0;physical_limits=0;host_adc_enabled=true;current_adc_ok=true;current_adc_clipped=false;current_adc_raw=0;
 Motor_Init();Encoder_Init();Motor_CurrentInit();Settings_Default(&cfg);
 assert(Settings_Set(&cfg,SET_ENCODER_SCALE,40000));cfg.raise_current_da=cfg.lower_current_da=50;
 Motor_Configure(&cfg);if(reference)assert(Motor_SetHeight(90));
}
static void jog(MotorDirection dir,unsigned ms,int delta){
 while(ms--){Motor_Service();Motor_Request(dir,50);
  if(motor_output)encoder_counter=(uint16_t)(encoder_counter+delta);
  ++tick;Encoder_Tick1ms(tick);host_adc_tick();Motor_Tick1ms(tick);
 }
}
static void mismatch(void){
 assert(Motor_GetFault()==MOTOR_FAULT_WRONG_DIRECTION&&!motor_output);
 int32_t h;assert(!Motor_GetHeight(&h));
 Motor_Release();jog(MOTOR_RAISE,20,4);assert(!motor_output&&Motor_GetFault()==MOTOR_FAULT_WRONG_DIRECTION);
 assert(Motor_ResetFault());++tick;host_adc_tick();Motor_Tick1ms(tick);assert(!motor_output);
}
int main(void){
 /* Both signs, referenced and unreferenced, with repeated command renewals. */
 for(unsigned ref=0;ref<2;++ref){
  setup(ref);jog(MOTOR_RAISE,30,-4);mismatch();
  setup(ref);jog(MOTOR_LOWER,30,4);mismatch();
  setup(ref);jog(MOTOR_RAISE,40,4);assert(motor_output&&!Motor_GetFault());
  Motor_Stop();jog(MOTOR_LOWER,300,-4);assert(motor_output&&!Motor_GetFault());Motor_Stop();
 }
 /* Match the existing preset threshold: exactly0.1cm tolerated, then trip. */
 setup(true);jog(MOTOR_RAISE,5,0);jog(MOTOR_RAISE,1,-40);assert(!Motor_GetFault());
 jog(MOTOR_RAISE,1,-1);mismatch();
 /* Use the best count, so forward motion cannot disguise subsequent reversal. */
 setup(true);jog(MOTOR_RAISE,30,4);jog(MOTOR_RAISE,11,-4);mismatch();
 /* A release/reversal must establish a new baseline, not inherit the old sign. */
 setup(false);jog(MOTOR_RAISE,40,4);Motor_Release();
 jog(MOTOR_LOWER,300,-4);assert(motor_output&&!Motor_GetFault());Motor_Stop();
 /* Minimum4-count threshold even with a small scale; check while ramping. */
 setup(false);cfg.counts_per_cm_centi=10;Motor_Configure(&cfg);
 jog(MOTOR_RAISE,5,0);jog(MOTOR_RAISE,1,-4);assert(!Motor_GetFault());jog(MOTOR_RAISE,1,-1);mismatch();
 setup(true);cfg.ramp_up_ds=50;Motor_Configure(&cfg);jog(MOTOR_RAISE,180,-4);mismatch();
 /* Missing pulses trip after ramp-up, with or without an absolute reference. */
 for(unsigned ref=0;ref<2;++ref)for(unsigned dir=MOTOR_RAISE;dir<=MOTOR_LOWER;++dir){
  setup(ref);jog(dir,990,0);assert(motor_output&&!Motor_GetFault());
  jog(dir,20,0);assert(Motor_GetFault()==MOTOR_FAULT_STALL&&!motor_output);
  Motor_Release();assert(Motor_GetFault()==MOTOR_FAULT_STALL);assert(Motor_ResetFault());
  ++tick;host_adc_tick();Motor_Tick1ms(tick);assert(!motor_output);
 }
 setup(true);cfg.ramp_up_ds=20;Motor_Configure(&cfg);
 jog(MOTOR_RAISE,2990,0);assert(motor_output&&!Motor_GetFault());
 jog(MOTOR_RAISE,30,0);assert(Motor_GetFault()==MOTOR_FAULT_STALL&&!motor_output);
 setup(true);jog(MOTOR_RAISE,800,1);jog(MOTOR_RAISE,990,0);assert(!Motor_GetFault());
 jog(MOTOR_RAISE,20,0);assert(Motor_GetFault()==MOTOR_FAULT_STALL&&!motor_output);
 setup(true);Motor_TestMode(true);jog(MOTOR_RAISE,1400,0);assert(motor_output&&!Motor_GetFault());
 Motor_TestMode(false);jog(MOTOR_RAISE,1020,0);assert(Motor_GetFault()==MOTOR_FAULT_STALL&&!motor_output);
 /* A counter/sign epoch change invalidates even an unreferenced jog. */
 setup(false);jog(MOTOR_RAISE,10,4);Encoder_Zero();jog(MOTOR_RAISE,1,4);
 assert(Motor_GetFault()==MOTOR_FAULT_ENCODER&&!motor_output);
 /* Diagnostic mode keeps sign visible without latching a mismatch. Exit and
    configuration both remove the exemption, and transitions stop the motor. */
 setup(true);Motor_TestMode(true);jog(MOTOR_RAISE,100,-4);assert(motor_output&&!Motor_GetFault());
 Motor_TestMode(false);assert(!motor_output);jog(MOTOR_RAISE,30,-4);mismatch();
 setup(true);Motor_TestMode(true);Motor_Configure(&cfg);jog(MOTOR_RAISE,30,-4);mismatch();
 /* The exemption never applies to preset direction supervision. */
 setup(true);Motor_TestMode(true);assert(Motor_MoveTo(100));
 for(unsigned i=0;i<40;++i){Motor_Service();if(motor_output)encoder_counter-=4;++tick;host_adc_tick();Motor_Tick1ms(tick);}
 mismatch();
 /* Diagnostic commands can cross either software bound in both directions,
    without a zero approach duty blocking retreat. Home bounds return on exit. */
 for(unsigned upper=0;upper<2;++upper){
  setup(true);cfg.min_cm=74;cfg.max_cm=84;cfg.memory_cm[0]=74;cfg.memory_cm[1]=79;cfg.memory_cm[2]=84;cfg.decel_distance_mm=100;cfg.min_pwm_pct=0;
  Motor_Configure(&cfg);assert(Motor_SetHeight(upper?84:74));Motor_TestMode(true);
  jog(upper?MOTOR_LOWER:MOTOR_RAISE,100,upper?4:-4);assert(motor_output&&!Motor_GetFault());
  Motor_Stop();jog(upper?MOTOR_RAISE:MOTOR_LOWER,300,upper?-4:4);assert(motor_output&&!Motor_GetFault());
  Motor_TestMode(false);assert(!motor_output);
  assert(Motor_SetHeight(upper?84:74));jog(upper?MOTOR_RAISE:MOTOR_LOWER,30,0);
  assert(!motor_output&&!Motor_GetFault());
 }
 /* Current, clipping, switches, command freshness and emergency stay active. */
 setup(true);Motor_TestMode(true);current_adc_raw=3000;jog(MOTOR_RAISE,20,-4);
 assert(Motor_GetFault()==MOTOR_FAULT_CURRENT&&!motor_output);
 setup(true);Motor_TestMode(true);current_adc_clipped=true;jog(MOTOR_RAISE,20,-4);
 assert(Motor_GetFault()==MOTOR_FAULT_SENSE&&!motor_output);
 setup(true);Motor_TestMode(true);physical_limits=2;jog(MOTOR_RAISE,20,-4);assert(!motor_output);
 Motor_Release();jog(MOTOR_LOWER,300,4);assert(motor_output&&!Motor_GetFault());Motor_Stop();
 setup(true);Motor_TestMode(true);jog(MOTOR_RAISE,10,-4);
 for(unsigned i=0;i<60;++i){++tick;host_adc_tick();Motor_Tick1ms(tick);}
 assert(Motor_GetFault()==MOTOR_FAULT_TIMEOUT&&!motor_output);
 setup(true);Motor_TestMode(true);jog(MOTOR_RAISE,10,-4);Motor_EmergencyStop();
 assert(Motor_GetFault()==MOTOR_FAULT_EMERGENCY&&!motor_output&&!Motor_ResetFault());
 /* Teaching and timed estimates cannot infer this encoder sign relationship. */
 setup(true);assert(Motor_BeginTeach());jog(MOTOR_RAISE,40,-4);assert(motor_output&&!Motor_GetFault());Motor_EndTeach();
 setup(false);cfg.timed.mode=1;Motor_Configure(&cfg);jog(MOTOR_RAISE,40,-4);assert(motor_output&&!Motor_GetFault());Motor_Stop();
 puts("PASS: jog signs/reference/threshold/ramp/renewal/epoch/reset; diagnostic scope and preserved protection");
}
'''
if __name__ == '__main__':
    run_test(fixture.replace('int main(void){', 'int calibration_suite_main(void){') + extra)
