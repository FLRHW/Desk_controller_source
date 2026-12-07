"""Execute layered menus with real keypad, flash journal, palette and safe placeholders."""
from test_touch_calibration import fixture, run_test
extra=r'''
typedef struct {unsigned at,x,y;} Event;
static Event events[240]; static unsigned n,next_at,not_implemented,stars,headers;
static bool retry_save;static unsigned sounds_enabled;
static void tap(unsigned x,unsigned y){assert(n<240);events[n++]=(Event){next_at,x,y};next_at+=300;}
static void reset(void){n=not_implemented=stars=headers=0;next_at=100;}
static bool point(uint16_t *x,uint16_t *y){for(unsigned i=0;i<n;++i)if(tick>=events[i].at&&tick<events[i].at+90){*x=events[i].x;*y=events[i].y;return true;}return false;}
static bool pressed(void){uint16_t x,y;return point(&x,&y);}
static void label(const char *s){
 if(!strcmp(s,"SETTINGS"))++headers;
 if(!strcmp(s,"NOT IMPLEMENTED"))++not_implemented;
 assert(strcmp(s,"Event:"));
 if(!strcmp(s,"OFF"))++sounds_enabled;
 if(strchr(s,'*'))++stars;
 assert(strcmp(s,"1/1"));
 if(retry_save&&!strcmp(s,"FLASH SAVE FAILED"))fail_after=-1;
 assert(!motor_output);
}
static void key(unsigned k){tap(43+(k%4)*78,95+(k/4)*39);}
static void number(const char *s){key(7);for(;*s;++s){unsigned k=*s=='.'?14:*s=='0'?13:(unsigned)(*s-'1')/3*4+(unsigned)(*s-'1')%3;key(k);}key(11);}
static void run(void){tick=ready_at=0;step=-1;ready_count=0;goal=2;boot_hold=menu_test=0;
 point_override=point;pressed_override=pressed;label_override=label;
 if(setjmp(stop)==0)hmi_main();
 assert(ready_count==2&&!motor_output&&headers);
 point_override=NULL;pressed_override=NULL;label_override=NULL;
}
static void root(void){tap(20,20);}
static void motion(void){root();tap(60,140);}
static void envelope(unsigned lower){motion();tap(60,140);tap(lower?60:240,64);tap(60,140);tap(30,64);}
static void palette(unsigned role){root();tap(240,64);tap(60,64);tap(role%2?240:60,role/2?140:64);}
int main(void){
 flash=mmap((void*)0x0800f000,4096,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_ANONYMOUS|MAP_FIXED,-1,0);assert(flash!=MAP_FAILED);flash+=2048;memset(flash,255,2048);
 uint16_t raw[3][2];TouchCalibration cal;for(unsigned i=0;i<3;++i)raw_for(0,target[i][0],target[i][1],raw[i]);assert(TouchCal_Build(&cal,raw,target));
 DeviceSettings cfg,loaded;Settings_Default(&cfg);assert(TouchCal_SaveSettings(&cal,&cfg));unsigned writes=programs;
 /* Field OK drafts, submenu Back preserves; root Cancel discards without flash. */
 reset();root();tap(60,64);tap(60,64);number("100");tap(40,217);tap(40,217);run();assert(stars&&TouchCal_LoadSettings(&loaded)&&loaded.memory_cm[0]==cfg.memory_cm[0]&&programs==writes);
 /* Save from a deep point keeps the old binary settings contract. */
 reset();envelope(0);number("4.2");tap(260,217);run();assert(TouchCal_LoadSettings(&loaded)&&loaded.raise_current_da==42&&loaded.lower_current_da==cfg.lower_current_da);
 reset();envelope(1);number("3.1");tap(260,217);run();assert(TouchCal_LoadSettings(&loaded)&&loaded.raise_current_da==42&&loaded.lower_current_da==31);
 /* Sound submenu has toggle/current/duty tiles and preserves save/cancel semantics. */
 reset();root();tap(240,64);tap(240,140);tap(240,64);number("8.0");tap(60,140);number("50");tap(260,217);run();
 assert(TouchCal_LoadSettings(&loaded)&&loaded.sound_current_da==80&&loaded.sound_duty_pct==50&&!loaded.sound_muted);
 DeviceSettings sound_saved=loaded;
 reset();root();tap(240,64);tap(240,140);tap(60,140);number("1");tap(40,217);tap(40,217);tap(40,217);run();
 assert(TouchCal_LoadSettings(&loaded)&&!memcmp(&loaded,&sound_saved,sizeof loaded));
 /* Former sound tiles in Envelope and unused Sounds tile are inert. */
 reset();motion();tap(60,140);tap(60,140);tap(240,140);tap(260,217);run();
 assert(TouchCal_LoadSettings(&loaded)&&!memcmp(&loaded,&sound_saved,sizeof loaded));
 reset();root();tap(240,64);tap(240,140);tap(240,140);tap(260,217);run();
 assert(TouchCal_LoadSettings(&loaded)&&!memcmp(&loaded,&sound_saved,sizeof loaded));
 /* All 12 swatches and all four roles: persisted indices are unchanged. */
 for(unsigned role=0;role<4;++role)for(unsigned colour=0;colour<SETTINGS_COLOUR_COUNT;++colour){reset();palette(role);tap(43+colour%4*78,62+colour/4*50);tap(260,217);tap(260,217);run();assert(TouchCal_LoadSettings(&loaded)&&Settings_ThemeIndex(&loaded,(ThemeRole)role)==colour);}
 /* Local palette Back restores the preview, and root Cancel drops accepted choices. */
 DeviceSettings before=loaded;writes=programs;reset();palette(0);tap(43,62);tap(40,217);tap(40,217);tap(40,217);tap(40,217);run();assert(TouchCal_LoadSettings(&loaded)&&!memcmp(&loaded,&before,sizeof loaded)&&programs==writes);
 reset();palette(0);tap(43,62);tap(260,217);tap(40,217);tap(40,217);tap(40,217);run();assert(TouchCal_LoadSettings(&loaded)&&!memcmp(&loaded,&before,sizeof loaded));
 /* Theme toggles in place; root Cancel discards, Save persists. */
 reset();root();tap(240,64);tap(240,64);tap(40,217);tap(40,217);run();assert(TouchCal_LoadSettings(&loaded)&&loaded.light_mode==before.light_mode);
 reset();root();tap(240,64);tap(240,64);tap(260,217);run();assert(TouchCal_LoadSettings(&loaded)&&loaded.light_mode!=before.light_mode);
 /* Saver types cycle directly, wrap and persist; time retains its editor. */
 for(unsigned type=0;type<4;++type){assert(TouchCal_LoadSettings(&loaded));unsigned turns=(type+4-loaded.saver_type)%4;
 reset();root();tap(240,64);tap(60,140);for(unsigned i=0;i<turns;++i)tap(30,64);tap(30,140);number("300");tap(260,217);run();assert(TouchCal_LoadSettings(&loaded)&&loaded.saver_type==type&&loaded.saver_seconds==300);}
 /* Mode preview and implemented Points1/2 navigate without placeholder notice. */
 reset();motion();tap(240,140);tap(240,140);tap(60,140);tap(60,64);tap(60,64);tap(40,217);tap(240,64);tap(40,217);tap(260,217);run();assert(!not_implemented);
 /* Ramp-up is now a real saved tenths-of-a-second editor. */
 reset();motion();tap(60,64);tap(60,140);number("2.5");tap(260,217);run();assert(TouchCal_LoadSettings(&loaded)&&loaded.ramp_up_ds==25);
 /* Page 2 remembers page when returning from Height limits / overrides. */
 reset();motion();tap(150,217);tap(60,64);tap(30,64);number("10");tap(40,217);tap(60,140);tap(30,64);tap(260,217);number("200.00");tap(40,217);tap(260,217);run();assert(TouchCal_LoadSettings(&loaded)&&loaded.min_cm==10&&loaded.counts_per_cm_centi==20000&&loaded.counts_configured);
 /* Failed write retains the draft. Dismiss error and retry Save. */
 reset();envelope(0);number("4.3");tap(260,217);tap(40,217);tap(260,217);retry_save=true;fail_after=3;run();retry_save=false;assert(TouchCal_LoadSettings(&loaded)&&loaded.raise_current_da==43&&locked);
 /* Results without calibration remains a notice; Sounds toggles in place. */
 reset();root();tap(240,140);tap(60,140);tap(40,217);tap(40,217);tap(240,64);tap(240,140);tap(60,64);tap(40,217);tap(260,217);run();assert(sounds_enabled>=1&&TouchCal_LoadSettings(&loaded)&&loaded.sound_muted);
 puts("PASS: real layered tiles/pages, all palettes/themes/savers, nested drafts/cancel/save/retry, direction-specific Point 3 and inert planned features");
}
'''
if __name__ == '__main__':
    run_test(fixture.replace('int main(void){','int calibration_suite_main(void){')+extra)
