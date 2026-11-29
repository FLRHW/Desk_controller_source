"""Real controller directional interlocks, polarity/mapping, bounce and boundary deceleration."""
from test_touch_calibration import fixture,run_test
extra=r'''
static DeviceSettings cfg;
static void setup(unsigned nc,unsigned swap,unsigned cm){
 tick=0;physical_limits=nc?3:0;current_adc_ok=true;current_adc_clipped=false;current_adc_raw=0;
 Motor_Init();Encoder_Init();Motor_CurrentInit();Settings_Default(&cfg);Settings_Set(&cfg,SET_ENCODER_SCALE,10000);
 cfg.limits_nc=nc;cfg.limits_swapped=swap;cfg.raise_current_da=cfg.lower_current_da=50;
 cfg.raise_pct=50;cfg.lower_pct=75;Motor_Configure(&cfg);assert(Motor_SetHeight(cm));
}
static unsigned applied(void){MotorStatus s;Motor_ReadStatus(&s);return s.duty_percent;}
static void ticks(unsigned ms,MotorDirection held){while(ms--){
 if(held!=MOTOR_STOP)Motor_Request(held,held==MOTOR_RAISE?cfg.raise_pct:cfg.lower_pct);
 ++tick;Encoder_Tick1ms(tick);host_adc_tick();Motor_Tick1ms(tick);Motor_Service();
}}
static void at(int64_t count){EncoderSnapshot e;Encoder_Read(&e);int64_t d=count-e.counts;assert(d>-32768&&d<32768);encoder_counter=(uint16_t)(encoder_counter+d);ticks(1,MOTOR_STOP);}
static void logical_switch(unsigned mask){
 unsigned raw=cfg.limits_swapped?((mask&1)<<1)|((mask&2)>>1):mask;
 physical_limits=cfg.limits_nc?(raw^3):raw;
}
int main(void){
 /* All NO/NC and normal/swapped combinations: independent logical direction. */
 for(unsigned nc=0;nc<2;++nc)for(unsigned swap=0;swap<2;++swap){
  setup(nc,swap,90);assert(!Motor_Limits());logical_switch(1);assert(Motor_Limits()==1);
  ticks(5,MOTOR_LOWER);assert(!motor_output&&!Motor_GetFault());
  ticks(255,MOTOR_RAISE);assert(motor_output); /* Retreat from Lower is allowed. */
  logical_switch(2);++tick;host_adc_tick();Motor_Tick1ms(tick);assert(!motor_output&&!Motor_GetFault());
  ticks(20,MOTOR_RAISE);assert(!motor_output);logical_switch(0);
  ticks(40,MOTOR_RAISE);assert(!motor_output); /* Bounced/deasserted switch cannot restart same hold. */
  Motor_Release();ticks(4,MOTOR_RAISE);assert(motor_output);
  logical_switch(3);++tick;host_adc_tick();Motor_Tick1ms(tick);assert(!motor_output);
  Motor_Release();ticks(300,MOTOR_LOWER);assert(!motor_output);ticks(300,MOTOR_RAISE);assert(!motor_output);
 }
 /* NC open/disconnected inputs inhibit, never mistaken for no switch. */
 setup(1,0,90);physical_limits=0;assert(Motor_Limits()==3);ticks(10,MOTOR_RAISE);assert(!motor_output);
 /* Release debounce: no delayed assert stop, but stable 20-ms deassert is required. */
 setup(0,0,90);ticks(4,MOTOR_RAISE);logical_switch(2);++tick;host_adc_tick();Motor_Tick1ms(tick);assert(!motor_output);
 logical_switch(0);Motor_Release();ticks(10,MOTOR_RAISE);assert(!motor_output);
 Motor_Release();ticks(21,MOTOR_STOP);ticks(4,MOTOR_RAISE);assert(motor_output);
 /* Physical interlocks also work with no scale/reference and during teaching. */
 setup(0,0,90);cfg.counts_configured=0;Motor_Configure(&cfg);assert(Motor_BeginTeach());
 ticks(4,MOTOR_RAISE);assert(motor_output);logical_switch(2);++tick;host_adc_tick();Motor_Tick1ms(tick);assert(!motor_output);
 ticks(255,MOTOR_LOWER);assert(motor_output);Motor_EndTeach();assert(!motor_output);
 /* Automatic motion stops on physical contact despite a far-away software target. */
 setup(0,0,90);assert(Motor_MoveTo(120));ticks(4,MOTOR_STOP);assert(motor_output);
 logical_switch(2);++tick;host_adc_tick();Motor_Tick1ms(tick);assert(!Motor_MovingTo()&&!motor_output&&!Motor_GetFault());
 assert(!strcmp(Motor_MoveError(120),"UPPER SWITCH ACTIVE"));assert(Motor_MoveTo(70));ticks(255,MOTOR_STOP);assert(motor_output);
 /* Flipping motor polarity does not flip logical switch assignments. */
 setup(0,0,90);Motor_SetReversed(true);ticks(4,MOTOR_RAISE);assert(motor_output&&motor_direction==MOTOR_LOWER);
 logical_switch(2);++tick;host_adc_tick();Motor_Tick1ms(tick);assert(!motor_output);
 /* Manual approach to Max/Min: same saved distance/floor, immediate bound stop. */
 setup(0,0,170);cfg.decel_distance_mm=50;cfg.min_pwm_pct=20;Motor_Configure(&cfg);
 ticks(4,MOTOR_RAISE);assert(applied()==50);at(500);ticks(1,MOTOR_RAISE);assert(applied()==50);
 at(600);assert(applied()==44);at(800);assert(applied()==32);at(999);assert(applied()==21);
 at(1000);assert(!motor_output&&!Motor_GetFault());
 ticks(255,MOTOR_LOWER);assert(applied()==75); /* Moving away is not limited by Max. */
 setup(0,0,10);cfg.decel_distance_mm=50;cfg.min_pwm_pct=20;Motor_Configure(&cfg);
 ticks(4,MOTOR_LOWER);at(-500);assert(applied()==75);at(-600);assert(applied()==64);
 at(-800);assert(applied()==42);at(-1000);assert(!motor_output);
 /* A time ramp constrains approach rather than multiplying it or forcing its floor. */
 setup(0,0,179);cfg.decel_distance_mm=50;cfg.min_pwm_pct=20;cfg.ramp_up_ds=20;Motor_Configure(&cfg);
 ticks(3,MOTOR_RAISE);assert(!applied());ticks(1000,MOTOR_RAISE);assert(applied()==25);
 ticks(1000,MOTOR_RAISE);assert(applied()==26);Motor_Release();assert(!motor_output);
 /* Unknown height and explicit teaching do not invent software-limit proximity. */
 setup(0,0,179);cfg.decel_distance_mm=50;cfg.min_pwm_pct=20;Motor_Configure(&cfg);assert(Motor_BeginTeach());
 ticks(4,MOTOR_RAISE);assert(applied()==50);Motor_EndTeach();ticks(4,MOTOR_RAISE);assert(applied()==50);
 /* Zero distance disables software approach, but physical switches still stop. */
 setup(0,0,179);ticks(4,MOTOR_RAISE);assert(applied()==50);logical_switch(2);ticks(1,MOTOR_RAISE);assert(!motor_output);
 /* Interrupt-side protection acts without foreground servicing or new coordinates. */
 setup(0,0,90);ticks(4,MOTOR_RAISE);logical_switch(2);++tick;host_adc_tick();Motor_Tick1ms(tick);assert(!motor_output);
 /* Debounce and held inhibition survive SysTick wrap without a spurious switch. */
 setup(0,0,90);tick=UINT32_MAX-25;Motor_Init();Motor_CurrentInit();Motor_Configure(&cfg);assert(Motor_SetHeight(90));
 ticks(40,MOTOR_RAISE);assert(motor_output&&!Motor_GetFault());
 logical_switch(2);ticks(1,MOTOR_RAISE);assert(!motor_output);logical_switch(0);
 Motor_Release();ticks(10,MOTOR_RAISE);assert(!motor_output);Motor_Release();ticks(21,MOTOR_STOP);ticks(4,MOTOR_RAISE);assert(motor_output);
 puts("PASS: NO/NC, independent swap/polarity, first-sample stop, debounce/no held restart, retreat, preset/teach/unreferenced interlocks and manual bound/startup deceleration");
}
'''
if __name__=='__main__':run_test(fixture.replace('int main(void){','int calibration_suite_main(void){')+extra)
