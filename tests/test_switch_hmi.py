"""Real menu routes, switch state readouts, and moved immediate height reference."""
from test_touch_calibration import fixture,run_test
extra=r'''
typedef struct{unsigned at,x,y;}Event;
static Event events[80];static unsigned n,next_at,view,saw_switches,saw_contact,saw_lower,saw_upper,saw_reference,saw_test;
static void tap(unsigned x,unsigned y){events[n++]=(Event){next_at,x,y};next_at+=300;}
static bool point(uint16_t*x,uint16_t*y){for(unsigned i=0;i<n;++i)if(tick>=events[i].at&&tick<events[i].at+90){*x=events[i].x;*y=events[i].y;return true;}return false;}
static bool pressed(void){uint16_t x,y;return point(&x,&y);}
static void label(uint16_t x,uint16_t y,const char*s){
 assert(strcmp(s,"ENCODER TEST"));if(y==2&&!strcmp(s,"MOTOR TEST"))++saw_test;
 if(x==8&&y==2)view=!strcmp(s,"LIMIT SWITCHES")?1:!strcmp(s,"CALIBRATION")?2:!strcmp(s,"CALIBRATION OVERRIDES")?3:!strcmp(s,"ENVELOPE")?4:0;
 if(view==1){++saw_switches;if(!strncmp(s,"CONTACT:",8))++saw_contact;if(y==98&&!strcmp(s,"ACTIVE"))++saw_lower;if(y==133&&!strcmp(s,"CLEAR"))++saw_upper;}
 if(view==2)assert(strcmp(s,"CURRENT HEIGHT")&&strcmp(s,"SET CURRENT HEIGHT"));
 if(view==3&&!strcmp(s,"SET CURRENT HEIGHT"))++saw_reference;
 if(view==4){if(!strcmp(s,"LOWER ENVELOPE"))assert(x<154);if(!strcmp(s,"RAISE ENVELOPE"))assert(x>=166);}
}
static void run(void){tick=ready_at=0;step=-1;ready_count=0;goal=2;boot_hold=menu_test=0;point_override=point;pressed_override=pressed;
 if(setjmp(stop)==0)hmi_main();
 assert(ready_count==2&&!motor_output);
}
static void reset(void){n=0;next_at=100;}
int main(void){
 flash=mmap((void*)0x0800f000,4096,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_ANONYMOUS|MAP_FIXED,-1,0);assert(flash!=MAP_FAILED);flash+=2048;memset(flash,255,2048);
 uint16_t raw[3][2];TouchCalibration cal;for(unsigned i=0;i<3;++i)raw_for(0,target[i][0],target[i][1],raw[i]);assert(TouchCal_Build(&cal,raw,target));
 DeviceSettings cfg,loaded;Settings_Default(&cfg);Settings_Set(&cfg,SET_ENCODER_SCALE,10000);assert(Settings_Teach(&cfg,0,180,18000));assert(TouchCal_SaveSettings(&cal,&cfg));
 /* Diagnostics lower active/upper clear from saved polarity and mapping. */
 physical_limits=1;reset();tap(20,20);tap(60,140);tap(150,217);tap(240,140);tap(240,64);tap(60,140);tap(40,217);tap(260,217);run();
 assert(saw_switches&&saw_contact&&saw_lower&&saw_upper&&!saw_test);
 /* Calibration retains Results bottom-right with an empty lower-left space. */
 physical_limits=0;reset();tap(20,20);tap(240,140);tap(60,140);tap(40,217);tap(60,140);tap(150,217);tap(60,140);tap(150,217);
 /* Overrides page2: Set current height is no longer under Calibration. */
 tap(30,64);tap(199,95);tap(121,212);tap(277,173); /* 3,0,OK ->30cm. */
 tap(40,217);tap(40,217);tap(40,217);run();
 assert(saw_reference&&TouchCal_LoadSettings(&loaded)&&loaded.height_saved&&loaded.saved_height_centi_cm==3000);
 assert(loaded.cal_valid&&loaded.learned_scale_centi==10000&&loaded.cal_low_cm==0&&loaded.cal_high_cm==180);
 assert(loaded.memory_cm[0]==70&&loaded.min_cm==0&&loaded.max_cm==180);
 /* Envelope tiles changed positions without changing directional fields. */
 reset();tap(20,20);tap(60,140);tap(60,140);tap(260,217);run();
 puts("PASS: live switch diagnostics, NO/NC UI, preserved calibration Results placement, moved immediate height reference and Lower/Upper envelope order");
}
'''
if __name__=='__main__':
 source=fixture.replace('int main(void){','int calibration_suite_main(void){')
 source=source.replace('void ILI9341_DrawStringNoDMA(', 'static void label(uint16_t,uint16_t,const char*);\nvoid ILI9341_DrawStringNoDMA(')
 source=source.replace('    if(label_override)label_override(s);','    label(x,y,s);\n    if(label_override)label_override(s);')
 run_test(source+extra)
