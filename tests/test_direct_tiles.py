"""Actual HMI navigation, draft persistence, bounds, invalid hits and saver wake."""
from test_touch_calibration import fixture, run_test

extra = r'''
typedef struct {unsigned at,x,y;bool gap;} Event;
static Event events[200];static unsigned n,next_at;
static unsigned hints,editors,warnings,proceeds,planned,ui_headers,mode_headers,fills,range_errors,digit_errors;
static bool watch_dirty;
static const char *expected_hint;
static void tap(unsigned x,unsigned y){assert(n<200);events[n++]=(Event){next_at,x,y,false};next_at+=300;}
static void gap(unsigned x,unsigned y){tap(x,y);events[n-1].gap=true;}
static void reset(void){n=0;next_at=100;hints=editors=warnings=proceeds=planned=ui_headers=mode_headers=fills=range_errors=digit_errors=0;expected_hint=NULL;watch_dirty=false;}
static bool point(uint16_t*x,uint16_t*y){for(unsigned i=0;i<n;++i)if(tick>=events[i].at&&tick<events[i].at+90){*x=events[i].x;*y=events[i].y;return true;}return false;}
static bool pressed(void){uint16_t x,y;return point(&x,&y);}
static void paint(void){
 ++fills;
 for(unsigned i=0;i<n;++i)if(events[i].gap&&tick>=events[i].at+100&&tick<(i+1<n?events[i+1].at:next_at))assert(!"redraw after rejected touch");
}
static void glyph(uint16_t x,uint16_t y,const char*s){
 assert(!motor_output);
 if(expected_hint&&x==8&&y==51&&!strcmp(s,expected_hint))++hints;
 if(x==8&&y==2){
  if(!strcmp(s,"ENCODER SCALE"))++editors;
  if(!strcmp(s,"UI"))++ui_headers;
  if(!strcmp(s,"MODE")||!strcmp(s,"THEME")||!strcmp(s,"SCREENSAVER TYPE"))++mode_headers;
 }
 if(!strcmp(s,"EDIT WILL CLEAR HEIGHT"))++warnings;
 if(!strcmp(s,"PROCEED"))++proceeds;
 if(!strcmp(s,"VALUE OUT OF RANGE"))++range_errors;
 if(!strcmp(s,"VALUE LIMIT REACHED"))++digit_errors;
 if(!strcmp(s,"TIMED (DEV)"))++planned;
 /* Mode is now a real draft setting and shows an unsaved marker. */
}
static void key(unsigned k){tap(43+(k%4)*78,95+(k/4)*39);}
static void number(const char*s){key(7);for(;*s;++s)key(*s=='.'?14:*s=='0'?13:(unsigned)(*s-'1')/3*4+(unsigned)(*s-'1')%3);key(11);}
static void run(void){tick=ready_at=0;step=-1;ready_count=0;goal=2;boot_hold=menu_test=0;point_override=point;pressed_override=pressed;label_override=NULL;
 if(setjmp(stop)==0)hmi_main();
 assert(ready_count==2&&!motor_output);
}
static void root(void){tap(20,20);}
static void motion(void){root();tap(60,140);}
static void overrides(void){motion();tap(150,217);tap(60,140);}
int main(void){
 flash=mmap((void*)0x0800f000,4096,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_ANONYMOUS|MAP_FIXED,-1,0);assert(flash!=MAP_FAILED);flash+=2048;memset(flash,255,2048);
 uint16_t raw[3][2];TouchCalibration cal;for(unsigned i=0;i<3;++i)raw_for(0,target[i][0],target[i][1],raw[i]);assert(TouchCal_Build(&cal,raw,target));
 DeviceSettings cfg,loaded;Settings_Default(&cfg);cfg.min_cm=40;cfg.max_cm=120;cfg.memory_cm[0]=50;cfg.memory_cm[1]=70;cfg.memory_cm[2]=90;
 assert(Settings_Teach(&cfg,0,180,18000));cfg.height_saved=1;cfg.saved_height_centi_cm=8000;assert(TouchCal_SaveSettings(&cal,&cfg));
 /* All preset editors show configured bounds; lower bound rejects on OK,
    extra above-max digits cannot be appended, inclusive endpoints save. */
 for(unsigned i=0;i<3;++i){
  reset();expected_hint="40-120 cm";root();tap(60,64);tap(i%2?240:60,i/2?140:64);
  gap(2,70);gap(80,95); /* Outside keypad and in a key gutter. */
  number("39");number("121");number(i==0?"40":"120");tap(260,217);run();
  assert(hints&&range_errors>=2&&digit_errors&&TouchCal_LoadSettings(&loaded)&&loaded.memory_cm[i]==(i==0?40:120));
 }
 /* Bounds in the hint come from the current draft, even before Save. */
 reset();expected_hint="45-110 cm";motion();tap(150,217);tap(60,64);tap(30,64);number("45");tap(30,140);number("110");tap(40,217);tap(40,217);tap(60,64);tap(60,64);key(12);tap(40,217);tap(40,217);run();assert(hints);
 assert(TouchCal_LoadSettings(&loaded)&&loaded.min_cm==40&&loaded.max_cm==120);
 /* Back dismisses the warning one level, without entering or invalidating. */
 unsigned writes=programs;
 reset();overrides();tap(60,64);gap(150,217);tap(40,217);gap(240,140);tap(260,217);run();
 assert(warnings==1&&proceeds==1&&!editors&&programs==writes);
 assert(TouchCal_LoadSettings(&loaded)&&loaded.height_saved&&!loaded.scale_manual);
 /* Proceed enters editor. Local Back does not change reference or scale. */
 reset();overrides();tap(60,64);tap(260,217);gap(2,70);key(12);tap(260,217);run();assert(editors&&programs==writes);
 /* Saving a real scale override retains the established invalidation rule. */
 reset();overrides();tap(60,64);tap(260,217);number("200.00");tap(260,217);run();
 assert(TouchCal_LoadSettings(&loaded)&&loaded.scale_manual&&loaded.counts_per_cm_centi==20000&&!loaded.height_saved);
 /* Outside edges, gutters, empty slots, and absent Next do not repaint. */
 reset();root();gap(3,50);gap(154,64);gap(160,105);gap(319,239);gap(150,217);
 tap(240,64);gap(160,64);tap(60,64);gap(160,100);tap(60,64);gap(80,62);gap(10,86);tap(40,217);tap(40,217);tap(40,217);
 tap(60,140);tap(240,64);gap(160,64);gap(2,100);tap(40,217);tap(260,217);run();
 /* Theme is immediate but draft-only: Cancel restores it, Save persists it. */
 reset();root();tap(240,64);tap(240,64);gap(160,64);tap(40,217);tap(40,217);run();assert(!mode_headers&&TouchCal_LoadSettings(&loaded)&&!loaded.light_mode);
 reset();root();tap(240,64);tap(240,64);tap(260,217);run();assert(!mode_headers&&TouchCal_LoadSettings(&loaded)&&loaded.light_mode);
 /* Full type cycle wraps without entering a submenu. */
 unsigned original=loaded.saver_type;reset();root();tap(240,64);tap(60,140);for(unsigned i=0;i<4;++i)tap(30,64);tap(260,217);run();assert(!mode_headers&&TouchCal_LoadSettings(&loaded)&&loaded.saver_type==original);
 /* Mode is a real draft toggle: Cancel discards, Save persists and warns. */
 writes=programs;reset();motion();tap(240,140);gap(160,64);tap(40,217);tap(40,217);run();
 assert(planned&&!mode_headers&&programs==writes&&TouchCal_LoadSettings(&loaded)&&!loaded.timed.mode);
 reset();motion();tap(240,140);tap(260,217);tap(40,217);run();
 assert(TouchCal_LoadSettings(&loaded)&&loaded.timed.mode==1);
 reset();motion();tap(240,140);tap(260,217);run();
 assert(TouchCal_LoadSettings(&loaded)&&!loaded.timed.mode);
 /* A real saver wake still repaints the exact modal and consumes wake tap. */
 assert(TouchCal_LoadSettings(&loaded));loaded.saver_seconds=10;assert(TouchCal_SaveSettings(&cal,&loaded));
 reset();root();tap(240,64);next_at=12000;tap(20,20);next_at=13000;tap(260,217);run();assert(ui_headers==2);
 puts("PASS: configured/draft preset bounds, explicit Back/Proceed, invalid-hit no-redraw, direct theme/type/mode cycling and saver modal wake");
}
'''
if __name__ == '__main__':
    source = fixture.replace('int main(void){', 'int calibration_suite_main(void){')
    source = source.replace('void ILI9341_FillScreen(uint16_t c){}',
                            'static void paint(void);void ILI9341_FillScreen(uint16_t c){paint();}')
    source = source.replace('void ILI9341_DrawStringNoDMA(',
                            'static void glyph(uint16_t,uint16_t,const char*);void ILI9341_DrawStringNoDMA(')
    source = source.replace('    if(label_override)label_override(s);',
                            '    glyph(x,y,s);if(label_override)label_override(s);')
    run_test(source + extra)
