"""Position-linear preset PWM, both directions, edge cases, guards and actual menu/NVM."""
from test_touch_calibration import fixture,run_test
extra=r'''
static DeviceSettings cfg;
static void setup(unsigned cm,unsigned millimetres){
 tick=0;current_adc_ok=true;current_adc_clipped=false;current_adc_raw=0;
 Motor_Init();Encoder_Init();Motor_CurrentInit();Settings_Default(&cfg);
 assert(Settings_Set(&cfg,SET_ENCODER_SCALE,10000));cfg.raise_current_da=cfg.lower_current_da=50;
 cfg.raise_pct=50;cfg.lower_pct=75;cfg.decel_distance_mm=millimetres;
 Motor_Configure(&cfg);assert(Motor_SetHeight(cm));
}
static void advance_tick(void){++tick;Encoder_Tick1ms(tick);host_adc_tick();Motor_Tick1ms(tick);Motor_Service();}
static void start(unsigned cm){assert(Motor_MoveTo(cm));for(unsigned i=0;i<3;++i)advance_tick();assert(motor_output);}
static void count_at(int64_t total,bool flipped){
 EncoderSnapshot e;Encoder_Read(&e);
 while(e.counts!=total){
  int64_t delta=total-e.counts;if(delta>30000)delta=30000;if(delta< -30000)delta= -30000;
  encoder_counter=(uint16_t)(encoder_counter+(flipped?-delta:delta));advance_tick();Encoder_Read(&e);
 }
}
static unsigned applied(void){MotorStatus s;Motor_ReadStatus(&s);return s.duty_percent;}
typedef struct {unsigned at,x,y;} Event;
static Event events[40];static unsigned n,next_at;
static bool saw_cm,editor,saw_percent;
static void tap(unsigned x,unsigned y){events[n++]=(Event){next_at,x,y};next_at+=300;}
static bool point(uint16_t *x,uint16_t *y){
 for(unsigned i=0;i<n;++i)if(tick>=events[i].at&&tick<events[i].at+90){*x=events[i].x;*y=events[i].y;return true;}
 return false;
}
static bool pressed(void){uint16_t x,y;return point(&x,&y);}
static void label(const char *s){
 if(!strcmp(s,"DECEL DISTANCE"))editor=true;
 if(editor&&!strcmp(s,"cm"))saw_cm=true;
 if(!strcmp(s,"%"))saw_percent=true;
 if(editor)assert(strcmp(s,"0.1-5.0 A / STEP 0.1"));
}
static void run_ui(void){
 tick=ready_at=0;step=-1;ready_count=0;goal=2;boot_hold=menu_test=0;
 point_override=point;pressed_override=pressed;label_override=label;
 if(setjmp(stop)==0)hmi_main();
 assert(!motor_output&&ready_count==2);point_override=NULL;pressed_override=NULL;label_override=NULL;
}
static void open_decel(void){
 n=0;next_at=100;editor=saw_cm=false;tap(20,20);tap(60,140);tap(60,64);tap(240,140);tap(60,64);
}
static void open_floor(void){
 n=0;next_at=100;saw_percent=false;tap(20,20);tap(60,140);tap(60,64);tap(240,140);tap(240,64);
}
int main(void){
 uint32_t value;DeviceSettings defaults;Settings_Default(&defaults);assert(!defaults.decel_distance_mm);
 assert(Settings_Parse(SET_DECEL_DISTANCE,"0",&value)&&value==0);
 assert(Settings_Parse(SET_DECEL_DISTANCE,"0.1",&value)&&value==1);
 assert(Settings_Parse(SET_DECEL_DISTANCE,"5.0",&value)&&value==50);
 assert(Settings_Parse(SET_DECEL_DISTANCE,"180.0",&value)&&value==1800);
 assert(!Settings_Parse(SET_DECEL_DISTANCE,"180.1",&value));
 assert(!Settings_Parse(SET_DECEL_DISTANCE,"-1",&value));
 assert(!Settings_InputAllowed(SET_DECEL_DISTANCE,"1800"));
 assert(!Settings_InputAllowed(SET_DECEL_DISTANCE,"5.01"));
 defaults.decel_distance_mm=1801;assert(Settings_Error(&defaults));Settings_Default(&defaults);
 defaults.decel_reserved=1;assert(Settings_Error(&defaults));
 assert(Settings_Parse(SET_MIN_PWM,"0",&value)&&value==0);
 assert(Settings_Parse(SET_MIN_PWM,"20",&value)&&value==20);
 assert(Settings_Parse(SET_MIN_PWM,"100",&value)&&value==100);
 assert(!Settings_Parse(SET_MIN_PWM,"101",&value));
 assert(!Settings_Parse(SET_MIN_PWM,"20.0",&value));
 assert(!Settings_InputAllowed(SET_MIN_PWM,"200"));
 Settings_Default(&defaults);defaults.min_pwm_pct=101;assert(Settings_Error(&defaults));
 /* User example: 20 -> 50 cm, cruise 50%, final 5 cm linear. */
 setup(20,50);start(50);assert(applied()==50);
 count_at(2499,false);assert(applied()==50);count_at(2500,false);assert(applied()==50);
 count_at(2600,false);assert(applied()==40);count_at(2700,false);assert(applied()==30);
 count_at(2800,false);assert(applied()==20);count_at(2900,false);assert(applied()==10);
 count_at(2999,false);assert(applied()==1);count_at(3000,false);
 assert(!motor_output&&!Motor_MovingTo()&&!Motor_GetFault());
 setup(50,50);start(20);count_at(-2500,false);assert(applied()==75);
 count_at(-2600,false);assert(applied()==60);count_at(-2700,false);assert(applied()==45);
 count_at(-2800,false);assert(applied()==30);count_at(-2900,false);assert(applied()==15);
 count_at(-3000,false);assert(!motor_output&&!Motor_GetFault());
 /* Short move normalizes its ramp to the available distance. Zero disables. */
 setup(20,50);start(22);assert(applied()==50);count_at(100,false);assert(applied()==25);
 count_at(150,false);assert(applied()==13);count_at(200,false);assert(!motor_output);
 setup(20,0);start(50);count_at(2999,false);assert(applied()==50);count_at(3000,false);assert(!motor_output);
 /* Manual holds remain fixed-duty; logical direction flips preserve the ramp. */
 setup(20,50);Motor_Request(MOTOR_RAISE,50);for(unsigned i=0;i<3;++i)advance_tick();
 count_at(2900,false);assert(applied()==50);Motor_Stop();
 setup(20,50);Motor_SetReversed(true);Encoder_SetReversed(true);assert(Motor_SetHeight(20));
 start(50);assert(motor_direction==MOTOR_LOWER);count_at(2900,true);assert(applied()==10);
 count_at(3000,true);assert(!motor_output);
 /* A coarse encoder still has an off-at-target boundary, never division by zero. */
 setup(20,1);cfg.counts_per_cm_centi=250;Motor_Configure(&cfg);assert(Motor_SetHeight(20));
 start(22);count_at(4,false);assert(applied()==50);count_at(5,false);assert(!motor_output);
 /* Large products exceed 32 bits; midpoint must still be exactly half duty. */
 setup(0,1800);cfg.counts_per_cm_centi=100000000;cfg.raise_pct=100;Motor_Configure(&cfg);assert(Motor_SetHeight(0));
 start(180);count_at(90000000,false);assert(applied()==50);Motor_Stop();
 /* Guard behavior is retained inside the ramp, including low-torque stalls. */
 setup(20,50);start(50);count_at(2999,false);for(unsigned i=0;i<1001;++i)advance_tick();
 assert(!motor_output&&Motor_GetFault()==MOTOR_FAULT_STALL);
 setup(20,50);start(50);count_at(2900,false);
 for(unsigned i=0;i<60;++i){++tick;Encoder_Tick1ms(tick);host_adc_tick();Motor_Tick1ms(tick);}
 assert(!motor_output&&Motor_GetFault()==MOTOR_FAULT_TIMEOUT);
 setup(20,50);start(50);count_at(2900,false);current_adc_clipped=true;
 for(unsigned i=0;i<25;++i)advance_tick();
 assert(!motor_output&&Motor_GetFault()==MOTOR_FAULT_SENSE);
 /* The configured floor is the linear endpoint, not a forced speed boost. */
 setup(20,50);cfg.min_pwm_pct=20;Motor_Configure(&cfg);start(50);
 count_at(2500,false);assert(applied()==50);count_at(2600,false);assert(applied()==44);
 count_at(2700,false);assert(applied()==38);count_at(2800,false);assert(applied()==32);
 count_at(2900,false);assert(applied()==26);count_at(2999,false);assert(applied()==21);
 count_at(3000,false);assert(!motor_output&&!applied());
 setup(50,50);cfg.min_pwm_pct=20;Motor_Configure(&cfg);start(20);
 count_at(-2500,false);assert(applied()==75);count_at(-2600,false);assert(applied()==64);
 count_at(-2700,false);assert(applied()==53);count_at(-2800,false);assert(applied()==42);
 count_at(-2900,false);assert(applied()==31);count_at(-3000,false);assert(!motor_output);
 setup(20,50);cfg.min_pwm_pct=20;Motor_Configure(&cfg);start(22);
 count_at(100,false);assert(applied()==35);count_at(150,false);assert(applied()==28);count_at(200,false);assert(!motor_output);
 setup(20,50);cfg.min_pwm_pct=40;cfg.raise_pct=10;Motor_Configure(&cfg);start(50);
 count_at(2900,false);assert(applied()==10);count_at(3000,false);assert(!motor_output);
 setup(20,50);cfg.min_pwm_pct=100;Motor_Configure(&cfg);start(50);
 count_at(2999,false);assert(applied()==50);count_at(3000,false);assert(!motor_output);
 setup(20,0);cfg.min_pwm_pct=20;Motor_Configure(&cfg);start(50);
 count_at(2999,false);assert(applied()==50);Motor_Stop();assert(!motor_output);
 setup(20,50);cfg.min_pwm_pct=20;Motor_Configure(&cfg);Motor_SetReversed(true);Encoder_SetReversed(true);
 assert(Motor_SetHeight(20));start(50);count_at(2900,true);assert(applied()==26&&motor_direction==MOTOR_LOWER);
 Motor_Stop();assert(!motor_output);
 /* Floors never override zero speed, explicit stop, current/lease or stall faults. */
 setup(20,50);cfg.min_pwm_pct=20;cfg.raise_pct=0;Motor_Configure(&cfg);assert(!Motor_MoveTo(50)&&!motor_output);
 setup(20,50);cfg.min_pwm_pct=20;Motor_Configure(&cfg);start(50);count_at(2999,false);
 current_adc_clipped=true;for(unsigned i=0;i<25;++i)advance_tick();
 assert(!motor_output&&Motor_GetFault()==MOTOR_FAULT_SENSE);
 setup(20,50);cfg.min_pwm_pct=20;Motor_Configure(&cfg);start(50);count_at(2999,false);
 for(unsigned i=0;i<60;++i){++tick;Encoder_Tick1ms(tick);host_adc_tick();Motor_Tick1ms(tick);}
 assert(!motor_output&&Motor_GetFault()==MOTOR_FAULT_TIMEOUT);
 setup(20,50);cfg.min_pwm_pct=20;Motor_Configure(&cfg);start(50);count_at(2999,false);
 for(unsigned i=0;i<1001;++i)advance_tick();
 assert(!motor_output&&Motor_GetFault()==MOTOR_FAULT_STALL);
 /* Drive the actual new keypad. Save/reboot and both levels of cancellation
    preserve height and other configuration; units must be cm, not amps. */
 Motor_Init();flash=mmap((void *)0x0800f000,4096,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_ANONYMOUS|MAP_FIXED,-1,0);
 assert(flash!=MAP_FAILED);flash+=2048;memset(flash,255,2048);
 uint16_t raw[3][2];TouchCalibration cal;
 for(unsigned i=0;i<3;++i)raw_for(0,target[i][0],target[i][1],raw[i]);
 assert(TouchCal_Build(&cal,raw,target));Settings_Default(&cfg);cfg.counts_configured=1;
 cfg.counts_per_cm_centi=10000;cfg.height_saved=1;cfg.saved_height_centi_cm=9000;
 assert(TouchCal_SaveSettings(&cal,&cfg));
 open_decel();tap(121,134);tap(199,212);tap(121,212);tap(277,173);tap(260,217);run_ui();
 DeviceSettings loaded;int32_t height;
 assert(editor&&saw_cm&&TouchCal_LoadSettings(&loaded)&&loaded.decel_distance_mm==50);
 assert(loaded.height_saved&&!loaded.height_dirty&&loaded.saved_height_centi_cm==9000&&Motor_GetHeight(&height)&&height==9000);
 open_decel();tap(43,95);tap(43,212);tap(43,217);tap(43,217);tap(43,217);tap(43,217);run_ui();
 assert(TouchCal_LoadSettings(&loaded)&&loaded.decel_distance_mm==50);
 open_decel();tap(43,95);tap(277,173);tap(43,217);tap(43,217);tap(43,217);tap(43,217);run_ui();
 assert(TouchCal_LoadSettings(&loaded)&&loaded.decel_distance_mm==50);
 open_floor();tap(121,95);tap(121,212);tap(277,173);tap(260,217);run_ui();
 assert(saw_percent&&TouchCal_LoadSettings(&loaded)&&loaded.min_pwm_pct==20&&loaded.decel_distance_mm==50);
 assert(loaded.height_saved&&loaded.saved_height_centi_cm==9000&&Motor_GetHeight(&height)&&height==9000);
 open_floor();tap(43,95);tap(43,212);tap(43,217);tap(43,217);tap(43,217);tap(43,217);run_ui();
 assert(TouchCal_LoadSettings(&loaded)&&loaded.min_pwm_pct==20);
 open_floor();tap(43,95);tap(277,173);tap(43,217);tap(43,217);tap(43,217);tap(43,217);run_ui();
 assert(TouchCal_LoadSettings(&loaded)&&loaded.min_pwm_pct==20);
 puts("PASS: up/down linear ramp to configurable minimum, cap/no-boost and zero-speed rules, short/disabled/coarse/high-scale cases, flips/manual duties, stop/fault guards and real keypad/NVM/cancel");
}
'''
if __name__=='__main__':run_test(fixture.replace('int main(void){','int calibration_suite_main(void){')+extra)
