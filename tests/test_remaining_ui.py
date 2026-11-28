"""Final pending UI: compact overrides, bounded unit column, titles and saved OFF."""
from test_touch_calibration import fixture,run_test
extra=r'''
typedef struct{unsigned at,x,y;}Event;
static Event events[90];static unsigned n,next_at,view,man_badges,cal_badges,scale_editor,unit_seen,height_seen,off_seen,warp_seen,colours_seen,time_title;
static void tap(unsigned x,unsigned y){events[n++]=(Event){next_at,x,y};next_at+=300;}
static void key(unsigned k){tap(43+(k%4)*78,95+(k/4)*39);}
static bool point(uint16_t*x,uint16_t*y){for(unsigned i=0;i<n;++i)if(tick>=events[i].at&&tick<events[i].at+90){*x=events[i].x;*y=events[i].y;return true;}return false;}
static bool pressed(void){uint16_t x,y;return point(&x,&y);}
static void glyph(uint16_t x,uint16_t y,const char*s){
 assert(strcmp(s,"UI / COLOURS")&&strcmp(s,"SAVER TIME")&&strcmp(s,"BLANK"));
 if(x==8&&y==2){view=!strcmp(s,"CALIBRATION OVERRIDES")?1:!strcmp(s,"ENCODER SCALE")?2:!strcmp(s,"MOTOR TEST")?3:0;
  if(!strcmp(s,"SCREENSAVER TIME"))++time_title;
  if(!strcmp(s,"COLOURS"))++colours_seen;
 }
 if(view==1){
  assert(strcmp(s,"NEXT")&&strcmp(s,"1/2")&&strcmp(s,"2/2")&&strcmp(s,"1000000.00")&&strcmp(s,"cnt/cm"));
  if(!strcmp(s,"MAN")){assert(x==62&&y==67);++man_badges;}
  if(!strcmp(s,"CAL")){assert(x==62&&y==67);++cal_badges;}
 }
 if(view==2&&!strcmp(s,"1000000.00")){assert(x==8&&y==27);++scale_editor;}
 if(view==2&&!strcmp(s,"cnt/cm"))assert(x==132&&y==27);
 if(view==3){
  if(!strcmp(s,"HEIGHT"))assert(x==14&&y==78);
  if(!strcmp(s,"cm")){assert(x==286&&y==78);++unit_seen;}
  if(y==78&&x==110){assert(x+strlen(s)*11<=275);++height_seen;}
 }
 if(!strcmp(s,"OFF")){++off_seen;}
 if(!strcmp(s,"TIME TRAVEL"))++warp_seen;
}
static void rect(uint16_t x,uint16_t y,uint16_t w,uint16_t h){
 if(view==3&&y==78&&x>=110)assert(x+w<=275); /* Tail cannot erase cm. */
}
static void reset(void){n=0;next_at=100;view=0;}
static void run(void){tick=ready_at=0;step=-1;ready_count=0;goal=2;boot_hold=menu_test=0;point_override=point;pressed_override=pressed;
 if(setjmp(stop)==0)hmi_main();
 assert(ready_count==2&&!motor_output);
}
static void overrides(void){tap(20,20);tap(60,140);tap(150,217);tap(60,140);}
int main(void){
 flash=mmap((void*)0x0800f000,4096,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_ANONYMOUS|MAP_FIXED,-1,0);assert(flash!=MAP_FAILED);flash+=2048;memset(flash,255,2048);
 uint16_t raw[3][2];TouchCalibration cal;for(unsigned i=0;i<3;++i)raw_for(0,target[i][0],target[i][1],raw[i]);assert(TouchCal_Build(&cal,raw,target));
 DeviceSettings cfg,loaded;Settings_Default(&cfg);Settings_Set(&cfg,SET_ENCODER_SCALE,100000000);assert(TouchCal_SaveSettings(&cal,&cfg));
 /* No page navigation, no action on the empty tile, numeric scale is in editor. */
 reset();overrides();tap(240,140);tap(60,64);tap(40,217);key(12);tap(260,217);run();assert(man_badges&&scale_editor);
 assert(TouchCal_LoadSettings(&loaded)&&loaded.counts_per_cm_centi==100000000);
 assert(Settings_Teach(&cfg,0,180,180000000));assert(TouchCal_SaveSettings(&cal,&cfg));
 reset();overrides();tap(260,217);run();assert(cal_badges);
 /* Time travel picker and0 timeout persist, display OFF and retain numeric title. */
 reset();tap(20,20);tap(240,64);tap(60,140);tap(30,64);tap(60,64);tap(260,217);tap(30,140);key(7);key(13);key(11);tap(260,217);run();
 assert(warp_seen&&time_title&&off_seen&&TouchCal_LoadSettings(&loaded)&&loaded.saver_seconds==0&&loaded.saver_type==0);
 /* Concise Colours title; root Cancel can leave existing settings alone. */
 reset();tap(20,20);tap(240,64);tap(60,64);tap(260,217);run();assert(colours_seen);
 /* Actual unit placement and protected tail in normal/negative/unknown height. */
 for(unsigned mode=0;mode<3;++mode){
  cfg=loaded;cfg.height_saved=mode!=2;cfg.height_dirty=0;cfg.saved_height_centi_cm=mode==1?-1000:12000;
  assert(TouchCal_SaveSettings(&cal,&cfg));reset();tap(20,20);tap(60,140);tap(150,217);tap(240,140);tap(60,64);tap(40,217);tap(260,217);run();
 }
 assert(unit_seen>=3&&height_seen>=3);
 puts("PASS: single-page CAL/MAN overrides/editor/blank slot, concise titles, Time travel/OFF save and non-overlapping protected height unit");
}
'''
if __name__=='__main__':
 source=fixture.replace('int main(void){','int calibration_suite_main(void){')
 source=source.replace('void ILI9341_DrawStringNoDMA(', 'static void glyph(uint16_t,uint16_t,const char*);\nvoid ILI9341_DrawStringNoDMA(')
 source=source.replace('    if(label_override)label_override(s);','    glyph(x,y,s);\n    if(label_override)label_override(s);')
 source=source.replace('void ILI9341_FillRect(', 'static void rect(uint16_t,uint16_t,uint16_t,uint16_t);\nvoid ILI9341_FillRect(')
 source=source.replace('    assert(x+w<=320 && y+h<=240);','    assert(x+w<=320 && y+h<=240);rect(x,y,w,h);')
 run_test(source+extra)
