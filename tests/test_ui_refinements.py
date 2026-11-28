"""Actual rendered glyph positions, removed diagnostic, reordered tiles and runtime keypad/NVM."""
from test_touch_calibration import fixture, run_test
extra=r'''
typedef struct {unsigned at,x,y;} Event;
static Event events[100];static unsigned n,next_at;
static unsigned saver_checks,limit_checks,override_checks,diagnostic_checks,envelope_checks;
static int view;
static void tap(unsigned x,unsigned y){events[n++]=(Event){next_at,x,y};next_at+=300;}
static void reset(void){n=0;next_at=100;view=0;}
static bool point(uint16_t *x,uint16_t *y){for(unsigned i=0;i<n;++i)if(tick>=events[i].at&&tick<events[i].at+90){*x=events[i].x;*y=events[i].y;return true;}return false;}
static bool pressed(void){uint16_t x,y;return point(&x,&y);}
static void glyph(uint16_t x,uint16_t y,const char *s){
 assert(strcmp(s,"CURRENT SENSING"));assert(strcmp(s,"MANUAL OVERRIDE"));
 if(y==2&&x==8){view=!strcmp(s,"SCREENSAVER")?1:!strcmp(s,"HEIGHT LIMITS")?2:!strcmp(s,"CALIBRATION OVERRIDES")?3:!strcmp(s,"DIAGNOSTICS")?4:!strcmp(s,"MOTION CONTROL")?5:0;}
 if(view==1&&(!strcmp(s,"STARS")||!strcmp(s,"60"))){assert(x+strlen(s)*11==232);assert(y==54||y==130);++saver_checks;}
 if(view==2&&(!strcmp(s,"MINIMUM HEIGHT")||!strcmp(s,"MAXIMUM HEIGHT"))){assert(y==54||y==130);++limit_checks;}
 if(view==3){
  if(!strcmp(s,"ENCODER")){assert(x==14&&y==54);++override_checks;}
  if(!strcmp(s,"MAN")){assert(x+strlen(s)*11==232&&y==42);++override_checks;}
  if(!strcmp(s,"1000000.00")){assert(x+strlen(s)*11==232&&y==67);++override_checks;}
  if(!strcmp(s,"RESTORE CAL")){assert(y==118);++override_checks;}
  if(!strcmp(s,"PLANNED")){assert(y==143);++override_checks;}
 }
 if(view==4&&(!strcmp(s,"MOTOR TEST")||!strcmp(s,"ENCODER TEST")||!strcmp(s,"FAULT / RESET"))){assert(y==54||y==130);++diagnostic_checks;}
 if(view==5){if(!strcmp(s,"CURRENT")){assert(x<154&&y==118);++envelope_checks;}if(!strcmp(s,"ENVELOPE")){assert(x<154&&y==143);++envelope_checks;}if(!strcmp(s,"MODE")){assert(x>=166&&y==130);++envelope_checks;}}
}
static void run(void){tick=ready_at=0;step=-1;ready_count=0;goal=2;boot_hold=menu_test=0;point_override=point;pressed_override=pressed;glyph_override=glyph;
 if(setjmp(stop)==0)hmi_main();
 assert(ready_count==2&&!motor_output);glyph_override=NULL;
}
static void motion(void){tap(20,20);tap(60,140);}
int main(void){
 flash=mmap((void*)0x0800f000,4096,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_ANONYMOUS|MAP_FIXED,-1,0);assert(flash!=MAP_FAILED);flash+=2048;memset(flash,255,2048);
 uint16_t raw[3][2];TouchCalibration cal;for(unsigned i=0;i<3;++i)raw_for(0,target[i][0],target[i][1],raw[i]);assert(TouchCal_Build(&cal,raw,target));
 DeviceSettings cfg,loaded;Settings_Default(&cfg);cfg.saver_type=3;assert(Settings_Set(&cfg,SET_ENCODER_SCALE,100000000));assert(TouchCal_SaveSettings(&cal,&cfg));
 reset();tap(20,20);tap(240,64);tap(60,140);tap(260,217);run();assert(saver_checks>=2);
 reset();motion();tap(150,217);tap(60,64);tap(40,217);tap(60,140);tap(40,217);tap(240,140);tap(260,217);run();assert(limit_checks>=2&&override_checks>=4&&diagnostic_checks>=3&&envelope_checks>=3);
 /* Saved, cancelled and rejected max-runtime edits use the normal keypad. */
 reset();motion();tap(150,217);tap(240,64);tap(277,134);tap(199,95);tap(199,134);tap(121,212);tap(121,212);tap(277,173);tap(260,217);run();assert(TouchCal_LoadSettings(&loaded)&&loaded.max_run_seconds==3600);
 reset();motion();tap(150,217);tap(240,64);tap(43,95);tap(277,173);tap(40,217);tap(40,217);run();assert(TouchCal_LoadSettings(&loaded)&&loaded.max_run_seconds==3600);
 puts("PASS: actual glyph centring/alignment, MAN scale value, Current envelope/Mode positions, no redundant diagnostic and runtime keypad/save/cancel/reboot");
}
'''
if __name__=='__main__':
 source=fixture.replace('int main(void){','int calibration_suite_main(void){')
 source=source.replace('void ILI9341_DrawStringNoDMA(', 'static void (*glyph_override)(uint16_t,uint16_t,const char*);\nvoid ILI9341_DrawStringNoDMA(')
 source=source.replace('    if(label_override)label_override(s);','    if(glyph_override)glyph_override(x,y,s);\n    if(label_override)label_override(s);')
 run_test(source+extra)
