"""Exercise real tick-level PWM ramps, approach interaction and protection guards."""
from test_touch_calibration import fixture, run_test
extra=r'''
static DeviceSettings cfg;
static void setup(unsigned ds){
 tick=0;current_adc_ok=true;current_adc_clipped=false;current_adc_raw=0;
 Motor_Init();Encoder_Init();Motor_CurrentInit();Settings_Default(&cfg);
 Settings_Set(&cfg,SET_ENCODER_SCALE,10000);cfg.raise_pct=80;cfg.lower_pct=60;
 cfg.raise_current_da=cfg.lower_current_da=50;cfg.ramp_up_ds=ds;
 Motor_Configure(&cfg);assert(Motor_SetHeight(20));
}
static unsigned applied(void){MotorStatus s;Motor_ReadStatus(&s);return s.duty_percent;}
static void step_ticks(unsigned ms,MotorDirection held){while(ms--){
 if(held!=MOTOR_STOP)Motor_Request(held,held==MOTOR_RAISE?80:60);
 ++tick;Encoder_Tick1ms(tick);host_adc_tick();Motor_Tick1ms(tick);Motor_Service();
}}
int main(void){
 uint32_t v;char text[SETTINGS_TEXT_CAPACITY];
 assert(Settings_Parse(SET_RAMP_UP,"0",&v)&&!v);
 assert(Settings_Parse(SET_RAMP_UP,"5.0",&v)&&v==50);
 assert(Settings_Parse(SET_RAMP_UP,"0.1",&v)&&v==1);
 assert(!Settings_Parse(SET_RAMP_UP,"5.1",&v));
 assert(!Settings_InputAllowed(SET_RAMP_UP,"5.01"));
 Settings_Format(SET_RAMP_UP,25,text);assert(!strcmp(text,"2.5"));
 setup(20);cfg.min_pwm_pct=70;Motor_Configure(&cfg);
 step_ticks(3,MOTOR_RAISE);assert(!applied()&&!motor_output);
 step_ticks(500,MOTOR_RAISE);assert(applied()==20); /* Approach floor is not a startup floor. */
 step_ticks(500,MOTOR_RAISE);assert(applied()==40);
 step_ticks(1000,MOTOR_RAISE);assert(applied()==80&&!Motor_GetFault());
 Motor_Release();assert(!motor_output);step_ticks(3,MOTOR_RAISE);assert(!applied());
 step_ticks(500,MOTOR_RAISE);assert(applied()==20);
 /* Direct reversal retains the 250-ms dead time and starts a new zero-based ramp. */
 step_ticks(1,MOTOR_LOWER);assert(!motor_output);
 step_ticks(249,MOTOR_LOWER);assert(!motor_output);
 step_ticks(3,MOTOR_LOWER);assert(!applied());
 step_ticks(1000,MOTOR_LOWER);assert(applied()==30);
 setup(0);step_ticks(3,MOTOR_RAISE);assert(applied()==80);
 Motor_Release();Motor_Request(MOTOR_RAISE,0);step_ticks(10,MOTOR_STOP);assert(!motor_output);
 /* Automatic move: time ramp and position deceleration both constrain duty. */
 setup(20);cfg.min_pwm_pct=30;cfg.decel_distance_mm=50;Motor_Configure(&cfg);
 assert(Motor_MoveTo(50));step_ticks(3,MOTOR_STOP);assert(!applied());
 step_ticks(1000,MOTOR_STOP);assert(applied()==40);
 encoder_counter=2750;step_ticks(1,MOTOR_STOP);assert(applied()==40);
 step_ticks(999,MOTOR_STOP);assert(applied()==55);
 encoder_counter=3000;step_ticks(1,MOTOR_STOP);assert(!Motor_MovingTo()&&!motor_output&&!Motor_GetFault());
 /* A deliberate five-second ramp cannot fail the one-second progress guard
    before reaching its requested speed. It still must make progress afterwards. */
 setup(50);assert(Motor_MoveTo(50));step_ticks(5900,MOTOR_STOP);assert(!Motor_GetFault());
 step_ticks(200,MOTOR_STOP);assert(Motor_GetFault()==MOTOR_FAULT_STALL&&!motor_output);
 /* Ramp-up never suppresses overcurrent, current freshness or command lease. */
 setup(50);cfg.raise_current_da=5;Motor_Configure(&cfg);current_adc_raw=1000;
 step_ticks(200,MOTOR_RAISE);assert(Motor_GetFault()==MOTOR_FAULT_CURRENT&&!motor_output);
 setup(20);step_ticks(100,MOTOR_RAISE);current_adc_ok=false;
 step_ticks(120,MOTOR_RAISE);assert(Motor_GetFault()==MOTOR_FAULT_SENSE&&!motor_output);
 setup(20);step_ticks(100,MOTOR_RAISE);
 for(unsigned i=0;i<50;++i){Motor_Request(MOTOR_RAISE,80);++tick;host_adc_tick();Motor_Tick1ms(tick);}
 assert(Motor_GetFault()==MOTOR_FAULT_TIMEOUT&&!motor_output);
 /* Unsigned elapsed time handles SysTick rollover without a jump in duty. */
 setup(20);Motor_Stop();tick=UINT32_MAX-400;Motor_Init();Motor_CurrentInit();Motor_Configure(&cfg);assert(Motor_SetHeight(20));
 step_ticks(3,MOTOR_RAISE);step_ticks(1000,MOTOR_RAISE);assert(applied()==40&&!Motor_GetFault());
 puts("PASS: 0/0.1..5s ramp, manual/restart/reverse/preset, minimum-PWM separation, deceleration, stall grace, current/lease and tick rollover");
}
'''
if __name__=='__main__':
 run_test(fixture.replace('int main(void){','int calibration_suite_main(void){')+extra)
