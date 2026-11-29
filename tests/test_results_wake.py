"""All editor units, aligned Results/switch values, repeated modal saver wake."""
from test_touch_calibration import fixture, run_test

extra=r'''
typedef struct{unsigned at,x,y;} Event;
static Event events[100];static unsigned n,next_at,view,result_frames,intro_frames,editor_rows,switch_rows;
static unsigned value_width;static uint16_t ink,label_ink;static bool expect_max,expect_manual;
static unsigned seen_rows[4];
static void tap(unsigned x,unsigned y){events[n++]=(Event){next_at,x,y};next_at+=300;}
static bool point(uint16_t*x,uint16_t*y){for(unsigned i=0;i<n;++i)if(tick>=events[i].at&&tick<events[i].at+90){*x=events[i].x;*y=events[i].y;return true;}return false;}
static bool pressed(void){uint16_t x,y;return point(&x,&y);}
static void glyph(uint16_t x,uint16_t y,const char*s,uint16_t c){
 assert(x+strlen(s)*11<=320);
 if(x==8&&y==2){view=!strcmp(s,"CALIBRATION RESULTS")?1:!strcmp(s,"HEIGHT CALIBRATION")?2:!strcmp(s,"LIMIT SWITCHES")?3:0;if(view==1)++result_frames;if(view==2)++intro_frames;assert(strcmp(s,"LOW POSITION"));}
 if(y==27){assert(c==ink);if(x==8)value_width=strlen(s);else{assert(x==8+(value_width+1)*11);++editor_rows;}}
 if(view==1&&y>=38&&y<=134){
  unsigned row=(y-38)/32;assert(y==38+row*32);
  const char*labels[]={"LOW:","HIGH:","Scale:","Active:"};
  if(x==8)assert(!strcmp(s,labels[row])&&c==label_ink);
  else{assert(x==96&&c==ink);++seen_rows[row];
   if(row==0)assert(!strcmp(s,"73 cm"));
   if(row==1)assert(!strcmp(s,"118 cm"));
   if(row==2)assert(!strcmp(s,expect_max?"1000000.00 cnt/cm":"3624.78 cnt/cm"));
   if(row==3)assert(!strcmp(s,expect_manual?"Manual override":"Calibrated"));
  }
 }
 if(view==3&&(y==98||y==133)){
  if(x==8)assert(!strcmp(s,y==98?"LOWER:":"UPPER:")&&c==label_ink);
  else{assert(x==107&&c==ink&&(!strcmp(s,"CLEAR")||!strcmp(s,"ACTIVE")));++switch_rows;}
 }
}
static void reset(void){n=0;next_at=100;view=result_frames=intro_frames=0;memset(seen_rows,0,sizeof seen_rows);}
static void run(void){tick=ready_at=0;step=-1;ready_count=0;goal=2;boot_hold=menu_test=0;point_override=point;pressed_override=pressed;
 if(setjmp(stop)==0)hmi_main();
 assert(ready_count==2&&!motor_output);
}
static void root(void){tap(20,20);}
static void motion(void){root();tap(60,140);}
static void speed(void){motion();tap(60,64);}
static void key(unsigned k){tap(43+(k%4)*78,95+(k/4)*39);}
int main(void){
 flash=mmap((void*)0x0800f000,4096,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_ANONYMOUS|MAP_FIXED,-1,0);assert(flash!=MAP_FAILED);flash+=2048;memset(flash,255,2048);
 uint16_t raw[3][2];TouchCalibration cal;for(unsigned i=0;i<3;++i)raw_for(0,target[i][0],target[i][1],raw[i]);assert(TouchCal_Build(&cal,raw,target));
 DeviceSettings cfg,loaded;Settings_Default(&cfg);cfg.text_colour_index=1;cfg.value_colour_index=5;cfg.highlight_colour_index=3;
 cfg.cal_valid=1;cfg.cal_low_cm=73;cfg.cal_high_cm=118;cfg.min_cm=73;cfg.max_cm=118;cfg.memory_cm[0]=75;cfg.memory_cm[1]=100;cfg.memory_cm[2]=110;cfg.counts_configured=1;
 cfg.learned_scale_centi=cfg.counts_per_cm_centi=362478;cfg.saver_seconds=10;
 for(unsigned theme=0;theme<2;++theme)for(unsigned type=0;type<4;++type){
  cfg.light_mode=theme;cfg.saver_type=type;cfg.scale_manual=expect_manual=theme;expect_max=type==3;cfg.learned_scale_centi=expect_max?100000000:362478;
  ink=Settings_ThemeColour(&cfg,THEME_VALUES);label_ink=Settings_ThemeColour(&cfg,THEME_TEXT);assert(TouchCal_SaveSettings(&cal,&cfg));
  uint8_t saved[2048];memcpy(saved,flash,2048);
  reset();root();tap(240,140);tap(60,140);tap(160,180);next_at=12000;tap(40,217);next_at=24000;tap(40,217);next_at=26000;tap(40,217);tap(260,217);run();
  assert(result_frames==3);for(unsigned row=0;row<4;++row)assert(seen_rows[row]==3);
  assert(!memcmp(saved,flash,2048)); /* Wake did not activate Back or write. */
  reset();root();tap(240,140);tap(60,64);tap(160,180);next_at=12000;tap(150,217);next_at=24000;tap(150,217);next_at=26000;tap(40,217);tap(260,217);run();assert(intro_frames==3&&!memcmp(saved,flash,2048));
 }
 /* Every SettingField is exercised through its actual menu path. */
 cfg.saver_seconds=0;cfg.learned_scale_centi=362478;expect_max=false;assert(TouchCal_SaveSettings(&cal,&cfg));
 for(unsigned field=0;field<SET_COUNT;++field){reset();
  if(field==SET_RAISE_CURRENT||field==SET_LOWER_CURRENT){motion();tap(60,140);tap(field==SET_LOWER_CURRENT?60:240,64);tap(60,140);tap(30,64);}
  else if(field==SET_ENCODER_SCALE){motion();tap(150,217);tap(60,140);tap(60,64);tap(260,217);}
  else if(field==SET_MIN||field==SET_MAX){motion();tap(150,217);tap(60,64);tap(30,field==SET_MIN?64:140);}
  else if(field==SET_LOWER||field==SET_RAISE||field==SET_RAMP_UP){speed();tap(field==SET_RAISE?240:60,field==SET_RAMP_UP?140:64);}
  else if(field>=SET_M1&&field<=SET_M3){root();tap(60,64);unsigned i=field-SET_M1;tap(i%2?240:60,i/2?140:64);}
  else if(field==SET_SAVER_TIME){root();tap(240,64);tap(60,140);tap(30,140);}
  else if(field==SET_MAX_RUN_TIME){motion();tap(150,217);tap(240,64);}
  else{speed();tap(240,140);tap(field==SET_DECEL_DISTANCE?60:240,64);}
  unsigned before=editor_rows;key(7);key(0);key(12);tap(260,217);run();assert(editor_rows>=before+3); /* selected, empty, typed */
 }
 reset();motion();tap(150,217);tap(240,140);tap(60,140);tap(40,217);tap(260,217);run();assert(switch_rows==2);
 assert(TouchCal_LoadSettings(&loaded)&&loaded.counts_per_cm_centi==362478);
 puts("PASS: all15 numeric editors, switch colons/alignment, exact Results precision/case/spacing, two wake cycles for Results and intro in both themes/all savers without activating controls or writing NVM");
}
'''
if __name__=='__main__':
    source=fixture.replace('int main(void){','int calibration_suite_main(void){')
    source=source.replace('void ILI9341_DrawStringNoDMA(', 'static void glyph(uint16_t,uint16_t,const char*,uint16_t);\nvoid ILI9341_DrawStringNoDMA(')
    source=source.replace('    if(label_override)label_override(s);','    glyph(x,y,s,c);if(label_override)label_override(s);')
    run_test(source+extra)
