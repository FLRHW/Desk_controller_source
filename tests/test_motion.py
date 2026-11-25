"""Run actual current protection, absolute reference and target control with timed I/O."""
from test_touch_calibration import fixture, run_test
extra=r'''
static DeviceSettings cfg;
static void setup(void){
 tick=0;current_adc_ok=true;current_adc_clipped=false;current_adc_raw=0;
 Motor_Init();Encoder_Init();Motor_CurrentInit();Settings_Default(&cfg);
 assert(Settings_Set(&cfg,SET_ENCODER_SCALE,40000));
 cfg.raise_current_da=20;cfg.lower_current_da=10;
 Motor_Configure(&cfg);
}
static void advance(unsigned ms,int counts,bool service){
 for(unsigned i=0;i<ms;++i){
  if(motor_output)encoder_counter=(uint16_t)(encoder_counter+counts);
  ++tick;Encoder_Tick1ms(tick);Motor_Tick1ms(tick);
  if(service && tick%10==0)Motor_Service();
 }
}
static void held(MotorDirection dir,unsigned ms){
 for(unsigned i=0;i<ms;++i){Motor_Service();Motor_Request(dir,50);advance(1,0,true);}
}
static void moving(unsigned cm){assert(Motor_MoveTo(cm));assert(Motor_MovingTo());}
int main(void){
 int32_t height;
 setup();assert(!Motor_GetHeight(&height)&&!Motor_MoveTo(100));
 assert(!Motor_SetHeight(181));assert(Motor_SetHeight(90));assert(Motor_GetHeight(&height)&&height==9000);
 moving(100);advance(1100,4,true);assert(!Motor_MovingTo()&&!motor_output&&!Motor_GetFault());
 assert(Motor_GetHeight(&height)&&height==10000);
 moving(70);advance(3400,-4,true);assert(!Motor_MovingTo()&&!motor_output&&!Motor_GetFault());
 assert(Motor_GetHeight(&height)&&height==7000);
 assert(Motor_MoveTo(70)&&!Motor_MovingTo()&&!motor_output);
 assert(!Motor_MoveTo(181));Motor_Stop();
 /* Soft limits apply to manual commands once a reference is known. */
 setup();assert(Motor_SetHeight(180));held(MOTOR_RAISE,100);assert(!motor_output&&!Motor_GetFault());
 held(MOTOR_LOWER,300);assert(motor_output);Motor_Stop();
 setup();assert(Motor_SetHeight(0));held(MOTOR_LOWER,100);assert(!motor_output);
 /* Reference cannot survive reset/zero/sign/scale changes. Cosmetic config can. */
 setup();assert(Motor_SetHeight(90));cfg.colour_index=1;Motor_Configure(&cfg);assert(Motor_GetHeight(&height));
 cfg.counts_per_cm_centi=80000;Motor_Configure(&cfg);assert(!Motor_GetHeight(&height)&&!Motor_MoveTo(100));
 setup();assert(Motor_SetHeight(90));Encoder_Zero();assert(!Motor_GetHeight(&height)&&!Motor_MoveTo(100));
 setup();assert(Motor_SetHeight(90));Encoder_SetReversed(true);assert(!Motor_MoveTo(100));
 setup();assert(Motor_SetHeight(90));Motor_SetReversed(true);moving(100);advance(1100,4,true);
 assert(!Motor_MovingTo()&&!Motor_GetFault());
 /* Raise/lower use independent current limits, even with physical flip. */
 setup();current_adc_raw=1000;held(MOTOR_RAISE,120);assert(motor_output&&!Motor_GetFault());
 Motor_Stop();held(MOTOR_LOWER,400);assert(!motor_output&&Motor_GetFault()==MOTOR_FAULT_CURRENT);
 Motor_Release();held(MOTOR_RAISE,200);assert(!motor_output); /* Latched. */
 setup();Motor_SetReversed(true);current_adc_raw=1000;held(MOTOR_RAISE,120);assert(motor_output);
 Motor_Stop();held(MOTOR_LOWER,400);assert(Motor_GetFault()==MOTOR_FAULT_CURRENT);
 /* Above limit for less than 40ms clears; sustained modest excess trips. */
 setup();current_adc_raw=1400;held(MOTOR_RAISE,30);assert(!Motor_GetFault());
 current_adc_raw=0;held(MOTOR_RAISE,50);assert(motor_output);
 current_adc_raw=1400;held(MOTOR_RAISE,80);assert(Motor_GetFault()==MOTOR_FAULT_CURRENT&&!motor_output);
 setup();current_adc_raw=3000;held(MOTOR_RAISE,25);assert(Motor_GetFault()==MOTOR_FAULT_CURRENT);
 setup();current_adc_clipped=true;held(MOTOR_RAISE,25);assert(Motor_GetFault()==MOTOR_FAULT_SENSE);
 setup();current_adc_ok=false;held(MOTOR_RAISE,120);assert(Motor_GetFault()==MOTOR_FAULT_SENSE);
 setup();Motor_Request(MOTOR_RAISE,50);advance(60,0,false);assert(!motor_output&&Motor_GetFault()==MOTOR_FAULT_TIMEOUT);
 /* Presets stop for UI stalls, touch cancellation, missing/wrong counts and changed epochs. */
 setup();assert(Motor_SetHeight(90));moving(100);advance(100,4,true);Motor_Stop();assert(!Motor_MovingTo()&&!motor_output);
 setup();assert(Motor_SetHeight(90));moving(100);advance(100,4,true);advance(60,4,false);
 assert(!Motor_MovingTo()&&!motor_output&&Motor_GetFault()==MOTOR_FAULT_TIMEOUT);
 setup();assert(Motor_SetHeight(90));moving(100);advance(1100,0,true);
 assert(!motor_output&&Motor_GetFault()==MOTOR_FAULT_STALL);
 setup();assert(Motor_SetHeight(90));moving(100);advance(100,-4,true);
 assert(!motor_output&&Motor_GetFault()==MOTOR_FAULT_WRONG_DIRECTION&&!Motor_GetHeight(&height));
 setup();assert(Motor_SetHeight(90));moving(100);advance(50,4,true);Encoder_Zero();advance(1,4,true);
 assert(!motor_output&&Motor_GetFault()==MOTOR_FAULT_ENCODER);
 /* Target/soft-limit crossings stop in SysTick before foreground returns. */
 setup();cfg.counts_per_cm_centi=10000;Motor_Configure(&cfg);assert(Motor_SetHeight(90));moving(91);
 advance(35,4,false);assert(!motor_output&&!Motor_MovingTo()&&!Motor_GetFault());
 /* Invalid/absent scale and zero speed do not start presets; boot loses reference. */
 setup();cfg.counts_configured=0;Motor_Configure(&cfg);assert(!Motor_SetHeight(90)&&!Motor_MoveTo(100));
 setup();cfg.raise_pct=0;Motor_Configure(&cfg);assert(Motor_SetHeight(90)&&!Motor_MoveTo(100));
 setup();assert(!Motor_GetHeight(&height));
 setup();assert(Motor_SetHeight(90));held(MOTOR_RAISE,30);Encoder_Zero();advance(1,0,true);
 assert(Motor_GetFault()==MOTOR_FAULT_ENCODER&&!motor_output);
 setup();cfg.counts_per_cm_centi=100000000;Motor_Configure(&cfg);assert(Motor_SetHeight(0));moving(180);
 advance(MOTOR_PRESET_MAX_MS+1,1,true);assert(Motor_GetFault()==MOTOR_FAULT_RUN_TIME&&!motor_output);
 setup();
 /* Small coasting outside either bound must permit a preset inward. */
 setup();cfg.min_cm=70;cfg.max_cm=120;Motor_Configure(&cfg);assert(Motor_SetHeight(70));
 encoder_counter=(uint16_t)(encoder_counter-2);++tick;Encoder_Tick1ms(tick);
 assert(!Motor_MoveError(100));moving(100);advance(3300,4,true);assert(!Motor_MovingTo()&&!Motor_GetFault());
 setup();cfg.min_cm=70;cfg.max_cm=120;Motor_Configure(&cfg);assert(Motor_SetHeight(120));
 encoder_counter=(uint16_t)(encoder_counter+2);++tick;Encoder_Tick1ms(tick);
 assert(!Motor_MoveError(100));moving(100);advance(2300,-4,true);assert(!Motor_MovingTo()&&!Motor_GetFault());
 setup();cfg.raise_pct=0;Motor_Configure(&cfg);assert(Motor_SetHeight(90));
 assert(!strcmp(Motor_MoveError(100),"RAISE SPEED IS ZERO"));
 setup();current_adc_ok=false;Motor_CurrentInit();assert(Motor_SetHeight(90));
 assert(!strcmp(Motor_MoveError(100),"ADC NOT READY"));
 assert(Motor_MoveTo(90)&&!Motor_MovingTo()); /* Already there never needs ADC. */
 setup();
 /* All unsigned deadlines survive millisecond wrap. */
 tick=UINT32_MAX-30;Motor_Configure(&cfg);cfg.raise_pct=50;Motor_Configure(&cfg);
 assert(Motor_SetHeight(90));moving(100);advance(1100,4,true);assert(!Motor_MovingTo()&&!Motor_GetFault());
 puts("PASS: targets/limits/reference epochs, both current limits and physical flips, debounce/latch, sensing failure, UI lease, stall/wrong sign and tick wrap");
}
'''
if __name__=='__main__':run_test(fixture.replace('int main(void){','int calibration_suite_main(void){')+extra)
