"""Real controller timed motion, applied-duty integration, profile invalidation and protection."""
from test_touch_calibration import fixture,run_test
extra=r'''
static DeviceSettings cfg;
static int32_t height(void){int32_t h;assert(Motor_GetHeight(&h));return h;}
static void setup(void){
 tick=0;physical_limits=0;current_adc_ok=true;current_adc_clipped=false;current_adc_raw=0;host_adc_enabled=true;
 Motor_Init();Motor_CurrentInit();Settings_Default(&cfg);cfg.timed.mode=1;
 cfg.timed.area[0]=900000;cfg.timed.area[1]=1800000;cfg.timed.low_cm=0;cfg.timed.high_cm=180;
 Settings_TimedProfile(&cfg,true);Motor_Configure(&cfg);assert(Motor_SetHeight(90));
}
static void advance(unsigned n,MotorDirection d){while(n--){if(d)Motor_Request(d,d==MOTOR_RAISE?cfg.raise_pct:cfg.lower_pct);
 ++tick;host_adc_tick();Motor_Tick1ms(tick);Motor_Service();}}
int main(void){
 /* Encoder is deliberately never initialised. */
 setup();EncoderSnapshot e;Encoder_Read(&e);assert(!e.ready);
 assert(height()==9000);advance(1000,MOTOR_RAISE);Motor_Stop();int32_t up=height();assert(up>=9990&&up<=10000);
 advance(300,MOTOR_STOP);assert(height()==up);
 advance(1000,MOTOR_LOWER);Motor_Stop();assert(height()<=up-495&&height()>=up-500); /* Previous300ms idle already satisfied reversal wait. */
 /* Presets, distinct directional rates and normal target completion. */
 setup();assert(Motor_MoveTo(100));advance(1600,MOTOR_STOP);assert(!Motor_MovingTo()&&Motor_TakeTargetReached()&&!motor_output&&!Motor_GetFault());
 assert(height()>=10000&&height()<=10002);
 assert(Motor_MoveTo(90));advance(2600,MOTOR_STOP);assert(!Motor_MovingTo()&&Motor_TakeTargetReached());assert(height()>=8998&&height()<=9000);
 /* Applied ramp/duty rather than command time governs height. */
 setup();cfg.ramp_up_ds=10;Settings_TimedProfile(&cfg,true);Motor_Configure(&cfg);advance(1000,MOTOR_RAISE);Motor_Stop();
 assert(height()>9400&&height()<9550);
 /* Five profile fields invalidate only a local draft until applied; old values
    restored do not silently clear the latch. UI-only edits leave calibration valid. */
 SettingField fields[]={SET_LOWER,SET_RAISE,SET_RAMP_UP,SET_DECEL_DISTANCE,SET_MIN_PWM};
 for(unsigned i=0;i<5;++i){setup();DeviceSettings draft=cfg;
  assert(Settings_Set(&draft,fields[i],Settings_Get(&draft,fields[i])+1));assert(draft.timed.status==2&&cfg.timed.status==1);
  assert(Settings_Set(&draft,fields[i],Settings_Get(&cfg,fields[i]))&&draft.timed.status==2);
  Motor_Configure(&draft);assert(Motor_MoveError(100)&&!Motor_MoveTo(100));advance(50,MOTOR_RAISE);assert(motor_output);Motor_Stop();
 }
 setup();cfg.colour_index=1;Settings_TimedProfile(&cfg,false);assert(cfg.timed.status==1);
 /* Raw end switches anchor physical endpoints, even outside operating bounds. */
 setup();cfg.min_cm=20;cfg.max_cm=160;cfg.memory_cm[0]=70;Motor_Configure(&cfg);
 physical_limits=1;advance(1,MOTOR_STOP);assert(height()==0);advance(10,MOTOR_LOWER);assert(!motor_output);
 physical_limits=0;advance(30,MOTOR_STOP);advance(20,MOTOR_RAISE);assert(motor_output);Motor_Stop();
 physical_limits=2;advance(1,MOTOR_STOP);assert(height()==18000);
 physical_limits=3;advance(1,MOTOR_STOP);assert(Motor_GetFault()==MOTOR_FAULT_SWITCH&&!Motor_ResetFault());
 physical_limits=0;assert(Motor_ResetFault());
 /* Electrical/foreground protections remain active without an encoder. */
 setup();advance(20,MOTOR_RAISE);current_adc_clipped=true;advance(1,MOTOR_RAISE);assert(Motor_GetFault()==MOTOR_FAULT_SENSE&&!motor_output);
 current_adc_clipped=false;assert(Motor_ResetFault());advance(20,MOTOR_RAISE);assert(motor_output);Motor_Stop();
 setup();advance(20,MOTOR_RAISE);tick+=51;Motor_Tick1ms(tick);assert(Motor_GetFault()&&!motor_output);
 /* Calibrating keeps a bounded acquisition/drive integral and has a watchdog,
    including zero-PWM time. No model and no height are required to seek. */
 setup();cfg.timed.status=0;cfg.max_run_seconds=1;Motor_Configure(&cfg);assert(!Motor_MoveTo(100));
 assert(Motor_BeginTimed(false,0));advance(100,MOTOR_RAISE);assert(Motor_TimedArea()>4500);advance(7000,MOTOR_RAISE);
 assert(Motor_GetFault()==MOTOR_FAULT_RUN_TIME&&!motor_output);Motor_EndTeach();
 setup();tick=UINT32_MAX-100;Motor_Configure(&cfg);advance(1000,MOTOR_RAISE);Motor_Stop();assert(height()>9900&&!Motor_GetFault());
 puts("PASS: no-encoder timed holds/presets/rates/ramps, profile latch, limits/reference/retreat, ADC/lease/reset, teaching watchdog and wrap");
}
'''
if __name__=='__main__':run_test(fixture.replace('int main(void){','int calibration_suite_main(void){')+extra)
