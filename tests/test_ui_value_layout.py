"""Exercise real glyph positions/colours and relocated tiles in both themes."""
from test_touch_calibration import fixture, run_test

extra=r'''
typedef struct{unsigned at,x,y;} Event;
static Event events[100];static unsigned n,next_at,view,units,savers,limit_units,motor_heights,pwm,contacts,mappings,results;
static unsigned faults;static bool moving_counts;
static uint16_t text_colour,value_colour;static char row[19];
static void tap(unsigned x,unsigned y){assert(n<100);events[n++]=(Event){next_at,x,y};next_at+=300;}
static bool point(uint16_t*x,uint16_t*y){for(unsigned i=0;i<n;++i)if(tick>=events[i].at&&tick<events[i].at+90){*x=events[i].x;*y=events[i].y;return true;}return false;}
static bool pressed(void){uint16_t x,y;return point(&x,&y);}
static uint16_t count(void){return !moving_counts||tick<2000?0:tick<2400?(uint16_t)-6500:3100;}
static void glyph(uint16_t x,uint16_t y,const char*s,uint16_t c){
 assert(!(x==220&&y==2&&!strcmp(s,"123")));
 if(x==8&&y==2){
  view=strstr(s,"M1 HEIGHT")||strstr(s,"M2 HEIGHT")||strstr(s,"M3 HEIGHT")?1:
   !strcmp(s,"SCREENSAVER")?2:!strcmp(s,"HEIGHT LIMITS")?3:!strcmp(s,"MOTOR TEST")?4:
   !strcmp(s,"LIMIT SWITCHES")?5:!strcmp(s,"CALIBRATION RESULTS")?6:0;
  if(!strcmp(s,"FAULT / RESET"))++faults;
 }
 static unsigned digits;
 if(view==1&&y==27){
  if(x==8)digits=strlen(s);
  if(!strcmp(s,"cm")){assert(x==8+(digits+1)*11&&c==value_colour);++units;}
 }
 if(view==2&&y==130&&strstr(s," s")){assert(x+strlen(s)*11==232&&c==value_colour);++savers;}
 if(view==2&&y==54&&!strcmp(s,"STARS"))assert(x+strlen(s)*11==232&&c==value_colour);
 if(view==3&&!strcmp(s,"cm")){assert(x==243&&c==value_colour);++limit_units;}
 if(view==4){
  if(y==78&&x==110){
   assert(strlen(s)*11<=110);assert(c==(!strcmp(s,"SET HEIGHT")?RED:value_colour));
   if(strcmp(s,"SET HEIGHT"))assert(strstr(s," cm")&&s[strlen(s)-3]==' ');
   memcpy(row,s,strlen(s));++motor_heights;
  }
  if(y==103){if(x==14){assert(!strcmp(s,"PWM")&&c==text_colour);++pwm;}else assert(x==110&&c==value_colour);}
 }
 if(view==5&&y==30){assert(c==(x==8?text_colour:value_colour));if(x==107){assert(!strcmp(s,"NO / GND=STOP")||!strcmp(s,"NC / OPEN=STOP"));++contacts;}}
 if(view==5&&y==62){assert(c==(x==8?text_colour:value_colour));if(x==107){assert(!strcmp(s,"NORMAL")||!strcmp(s,"SWAPPED"));++mappings;}}
 if(view==6&&y==134){if(x==8)assert(!strcmp(s,"Active:")&&c==text_colour);else{assert(x==96&&c==value_colour&&(!strcmp(s,"Calibrated")||!strcmp(s,"Manual override")));++results;}}
}
static void rect(uint16_t x,uint16_t y,uint16_t w,uint16_t h){
 if(view==4&&y==78&&x>=110&&x<231){assert(x+w<=308);for(unsigned at=(x-110)/11;at<18;++at)row[at]=' ';row[18]=0;}
}
static void reset(void){n=0;next_at=100;view=0;moving_counts=false;memset(row,' ',18);row[18]=0;}
static void run(void){tick=ready_at=0;step=-1;ready_count=0;goal=2;boot_hold=menu_test=0;point_override=point;pressed_override=pressed;encoder_counter_override=count;
 if(setjmp(stop)==0)hmi_main();
 assert(ready_count==2&&!motor_output);encoder_counter_override=NULL;
}
static void motion2(void){tap(20,20);tap(60,140);tap(150,217);}
static void key(unsigned k){tap(43+(k%4)*78,95+(k/4)*39);}
int main(void){
 flash=mmap((void*)0x0800f000,4096,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_ANONYMOUS|MAP_FIXED,-1,0);assert(flash!=MAP_FAILED);flash+=2048;memset(flash,255,2048);
 uint16_t raw[3][2];TouchCalibration cal;for(unsigned i=0;i<3;++i)raw_for(0,target[i][0],target[i][1],raw[i]);assert(TouchCal_Build(&cal,raw,target));
 for(unsigned mode=0;mode<2;++mode){
  DeviceSettings cfg;Settings_Default(&cfg);assert(Settings_Teach(&cfg,0,180,18000));cfg.light_mode=mode;cfg.text_colour_index=1;cfg.value_colour_index=5;cfg.saver_type=3;
  cfg.height_saved=1;cfg.saved_height_centi_cm=7400;cfg.limits_nc=mode;cfg.limits_swapped=mode;cfg.scale_manual=mode;
  text_colour=Settings_ThemeColour(&cfg,THEME_TEXT);value_colour=Settings_ThemeColour(&cfg,THEME_VALUES);assert(text_colour!=value_colour);
  assert(TouchCal_SaveSettings(&cal,&cfg));
  for(unsigned i=0;i<3;++i){reset();tap(20,20);tap(60,64);tap(i%2?240:60,i/2?140:64);key(7);key(0);key(13);key(4);key(12);tap(260,217);run();}
  reset();tap(20,20);tap(240,64);tap(60,140);tap(260,217);run();
  reset();motion2();tap(60,64);tap(260,217);run();
  /* Value+unit shrink and grow in one live test without stale cm/tail. */
  reset();moving_counts=true;motion2();tap(240,140);tap(60,64);next_at=3000;tap(40,217);tap(260,217);run();assert(!strcmp(row,"105.00 cm         "));
  /* Both moved tiles work at their new positions; old positions are inert. */
  unsigned before=faults;reset();motion2();tap(240,140);tap(240,140);tap(240,64);tap(40,217);tap(60,140);tap(40,217);tap(260,217);run();assert(faults==before+1);
  before=results;reset();tap(20,20);tap(240,140);tap(240,140);tap(60,140);tap(40,217);tap(260,217);run();assert(results==before+1);
  for(unsigned role=0;role<4;++role){reset();tap(20,20);tap(240,64);tap(60,64);tap(role%2?240:60,role/2?140:64);tap(40,217);tap(260,217);run();}
 }
 assert(units>=15&&savers==2&&limit_units==4&&motor_heights>=6&&pwm&&contacts==2&&mappings==2&&results==2);
 puts("PASS: all nine UI refinements, actual positions/colours in both themes, live height tail and new/blank tile hit targets");
}
'''
if __name__=='__main__':
    source=fixture.replace('int main(void){','int calibration_suite_main(void){')
    source=source.replace('void ILI9341_DrawStringNoDMA(', 'static void glyph(uint16_t,uint16_t,const char*,uint16_t);\nvoid ILI9341_DrawStringNoDMA(')
    source=source.replace('    if(label_override)label_override(s);','    glyph(x,y,s,c);if(label_override)label_override(s);')
    source=source.replace('void ILI9341_FillRect(', 'static void rect(uint16_t,uint16_t,uint16_t,uint16_t);\nvoid ILI9341_FillRect(')
    source=source.replace('    assert(x+w<=320 && y+h<=240);','    assert(x+w<=320 && y+h<=240);rect(x,y,w,h);')
    run_test(source+extra)
