"""Navigate real height keypad and M1/M2/M3, including cancel and invalid contacts."""
from test_touch_calibration import fixture, run_test
extra=r'''
typedef struct {unsigned at,end,x,y;bool valid;} Event;
static Event ev[80];static unsigned n,next_at,end_at,seen_presets,seen_reference,denied,home_m1,home_m2,home_m3,stop_hints;
static bool stall_sim;
static bool header_clear;
static void header_glyph(unsigned x,unsigned y,const char *s){if(!strncmp(s,"MOVING TO M",11)){assert(header_clear&&x==70&&y==2);header_clear=false;}if(!strcmp(s,"ESTIMATED"))assert(!Motor_MovingTo());}
static void tap(unsigned x,unsigned y){ev[n++]=(Event){next_at,next_at+90,x,y,true};next_at+=300;}
static bool point(uint16_t *x,uint16_t *y){
 for(unsigned i=0;i<n;++i)if(tick>=ev[i].at&&tick<ev[i].end){*x=ev[i].x;*y=ev[i].y;return ev[i].valid;}
 return false;
}
static bool pressed(void){
 for(unsigned i=0;i<n;++i)if(tick>=ev[i].at&&tick<ev[i].end)return true;
 return false;
}
static void labels(const char *s){
 if(!strncmp(s,"MOVING TO M",11))++seen_presets;
 if(!strcmp(s,"M1"))++home_m1;
 if(!strcmp(s,"M2"))++home_m2;
 if(!strcmp(s,"M3"))++home_m3;
 if(!strcmp(s,"TOUCH TO STOP"))++stop_hints;
 if(!strcmp(s,"SET CURRENT HEIGHT"))++seen_reference;
 if(!strcmp(s,"PRESET NOT STARTED"))++denied;
}
static void reset(void){
 n=seen_presets=seen_reference=denied=home_m1=home_m2=home_m3=stop_hints=0;next_at=100;
 motor_runs=motor_raises=motor_lowers=0;stall_sim=false;
}
static void reference(void){tap(100,85);tap(199,173);tap(121,212);tap(277,173);} /* 90 cm. */
static void run_ui(unsigned end){
 tick=ready_at=0;step=-1;ready_count=0;goal=100;boot_hold=menu_test=0;end_at=end;
 point_override=point;pressed_override=pressed;label_override=labels;
 if(setjmp(stop)==0)hmi_main();
 assert(!motor_output);
}
int main(void){
 flash=mmap((void *)0x0800f000,4096,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_ANONYMOUS|MAP_FIXED,-1,0);
 assert(flash!=MAP_FAILED);flash+=2048;memset(flash,255,2048);
 uint16_t raw[3][2];TouchCalibration cal;
 for(unsigned i=0;i<3;++i)raw_for(0,target[i][0],target[i][1],raw[i]);
 assert(TouchCal_Build(&cal,raw,target));DeviceSettings s;Settings_Default(&s);
 assert(Settings_Set(&s,SET_ENCODER_SCALE,10000));s.raise_current_da=s.lower_current_da=50;
 assert(TouchCal_SaveSettings(&cal,&s));unsigned writes=programs;int32_t height;
 reset();tap(40,180);run_ui(2000);assert(denied==1&&!motor_runs&&!Motor_GetHeight(&height));
 reset();reference();tap(40,180);next_at=4400;tap(115,180);next_at=8300;tap(190,180);run_ui(11500);
 assert(home_m1>=4&&home_m2>=4&&home_m3>=4&&stop_hints==3);
 assert(seen_reference&&seen_presets==3&&motor_raises&&motor_lowers&&!Motor_GetFault());
 assert(Motor_GetHeight(&height)&&height==12000&&programs==writes);
 /* Any raw touch cancels, even with invalid coordinates; held stop contact is consumed. */
 reset();reference();tap(190,180);next_at=2000;tap(270,40);ev[n-1].end=2600;ev[n-1].valid=false;
 run_ui(3500);assert(seen_presets==1&&motor_runs==1&&Motor_GetHeight(&height)&&height<12000);
 assert(motor_last_off>=2000&&motor_last_off<=2010&&!Motor_GetFault());
 /* Dragging away from a memory contact must not start a preset on release. */
 reset();reference();tap(40,180);ev[n-1].end=1400;next_at=1400;tap(200,20);run_ui(2500);
 assert(!seen_presets&&!motor_runs);
 reset();reference();tap(190,180);stall_sim=true;run_ui(4500);
 assert(seen_presets==1&&Motor_GetFault()==MOTOR_FAULT_STALL&&!motor_output);
 /* Timed Home paints ESTIMATED before each preset: the status region must be
    cleared and reused, without ESTIMATED being repainted during travel. */
 Settings_Default(&s);s.timed.mode=1;s.timed.status=1;s.timed.low_cm=70;s.timed.high_cm=140;
 s.min_cm=70;s.max_cm=140;s.memory_cm[0]=95;s.memory_cm[1]=100;s.memory_cm[2]=105;
 s.height_saved=1;s.saved_height_centi_cm=9000;s.saver_seconds=0;
 s.timed.area[0]=s.timed.area[1]=350000;s.timed.raise_pct=s.raise_pct;s.timed.lower_pct=s.lower_pct;
 s.timed.ramp_ds=s.ramp_up_ds;s.timed.decel_mm=s.decel_distance_mm;s.timed.min_pwm=s.min_pwm_pct;
 assert(TouchCal_SaveSettings(&cal,&s));reset();tap(40,180);next_at=1500;tap(115,180);next_at=3000;tap(190,180);run_ui(5000);
 assert(seen_presets==3&&!Motor_GetFault());
 puts("PASS: measured-height keypad, all M1/M2/M3 targets, reference requirement, raw-touch stop/consumption, drag cancellation and stalled-preset feedback");
}
'''
if __name__=='__main__':
 source=fixture.replace('int main(void){','int calibration_suite_main(void){')
 source=source.replace('void ILI9341_DrawStringScale(uint16_t x,uint16_t y,const char *s,uint8_t z,uint16_t c,uint16_t b){','void ILI9341_DrawStringScale(uint16_t x,uint16_t y,const char *s,uint8_t z,uint16_t c,uint16_t b){if(label_override)label_override(s);')
 source=source.replace('void ILI9341_FillRect(uint16_t x,uint16_t y,uint16_t w,uint16_t h,uint16_t c){', 'static bool header_clear;\nvoid ILI9341_FillRect(uint16_t x,uint16_t y,uint16_t w,uint16_t h,uint16_t c){if(x==70&&y==2&&w==160&&h==25)header_clear=true;')
 source=source.replace('void ILI9341_DrawStringNoDMA(', 'static void header_glyph(unsigned,unsigned,const char*);\nvoid ILI9341_DrawStringNoDMA(')
 source=source.replace('    if(label_override)label_override(s);','    header_glyph(x,y,s);if(label_override)label_override(s);')
 source=source.replace('void HAL_Delay(uint32_t ms){','static unsigned end_at;static bool stall_sim;\nvoid HAL_Delay(uint32_t ms){')
 source=source.replace('++tick;host_adc_tick();Motor_Tick1ms(tick);Encoder_Tick1ms(tick);','++tick;if(motor_output&&!stall_sim)encoder_counter=(uint16_t)(encoder_counter+(motor_direction==MOTOR_RAISE?1:-1));host_adc_tick();Motor_Tick1ms(tick);Encoder_Tick1ms(tick);')
 source=source.replace('    assert(tick<120000);','    if(end_at&&tick>=end_at)longjmp(stop,1);\n    assert(tick<120000);')
 extra=extra.replace(',end_at,seen_presets',',seen_presets').replace('static bool stall_sim;','')
 run_test(source+extra)
