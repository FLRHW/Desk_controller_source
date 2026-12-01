"""Drive the real timed wizard against a linear simulated motor and two physical end switches."""
from test_touch_calibration import fixture,run_test
extra=r'''
static unsigned endpoint_release_at;
static char page[32];static unsigned page_at,leg,verify_pages,stop_at_tick;static bool abort_leg,allow_stale;
static int64_t physical_q=7000000;
static void glyph(unsigned x,unsigned y,const char*s){
 if(x!=8||y!=2)return;
 strcpy(page,s);page_at=tick;
 if(!strcmp(s,"MEASURE TRAVEL")||!strcmp(s,"VERIFY PROFILE")){endpoint_release_at=0;++leg;if(!strcmp(s,"VERIFY PROFILE"))++verify_pages;}
}
static bool point(uint16_t*x,uint16_t*y){
 if(tick>=100&&tick<190){*x=20;*y=20;return true;}
 if(tick>=400&&tick<490){*x=240;*y=140;return true;}
 if(tick>=700&&tick<790){*x=60;*y=64;return true;}
 if(!leg&&(!strcmp(page,"SETTINGS")||!strcmp(page,"CALIBRATION")))return false;
 unsigned age=tick-page_at;if(age<100)return false;
 if(!strcmp(page,"MEASURE TRAVEL")||!strcmp(page,"VERIFY PROFILE")){
  if(abort_leg&&leg==2&&age>1000)return false;
  if(physical_limits&(leg%2?1:2)){if(!endpoint_release_at)endpoint_release_at=tick+150;if(tick>=endpoint_release_at)return false;}
  *x=leg%2?60:240;*y=150;return true;
 }
 if(age>=190)return false;
 if(!strcmp(page,"LOWER SPEED")||!strcmp(page,"RAISE SPEED")||!strcmp(page,"RAMP UP TIME")||
    !strcmp(page,"DECEL DISTANCE")||!strcmp(page,"MIN PWM")||!strcmp(page,"M1 HEIGHT")||!strcmp(page,"SET CURRENT HEIGHT")||!strcmp(page,"LOW HEIGHT")||!strcmp(page,"HIGH HEIGHT")){*x=277;*y=173;return true;}
 *x=40;*y=217;
 if(!strcmp(page,"TIMED PROFILE")||!strcmp(page,"REVIEW CALIBRATION"))*x=260;
 if(!strcmp(page,"POSITION UNCERTAIN")&&allow_stale)*x=260;
 return true;
}
static bool pressed(void){uint16_t x,y;return point(&x,&y);}
static void run(unsigned until){
 stop_at_tick=until;tick=ready_at=0;step=-1;ready_count=0;goal=100;boot_hold=menu_test=0;page[0]=0;page_at=leg=verify_pages=0;
 point_override=point;pressed_override=pressed;
 if(setjmp(stop)==0)hmi_main();
 assert(!motor_output);
}
int main(void){
 flash=mmap((void*)0x0800f000,4096,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_ANONYMOUS|MAP_FIXED,-1,0);assert(flash!=MAP_FAILED);flash+=2048;memset(flash,255,2048);
 uint16_t raw[3][2];TouchCalibration cal;for(unsigned i=0;i<3;++i)raw_for(0,target[i][0],target[i][1],raw[i]);assert(TouchCal_Build(&cal,raw,target));
 DeviceSettings cfg,saved;Settings_Default(&cfg);cfg.timed.mode=1;cfg.min_cm=70;cfg.max_cm=80;
 cfg.memory_cm[0]=72;cfg.memory_cm[1]=75;cfg.memory_cm[2]=78;cfg.raise_pct=60;cfg.lower_pct=50;
 cfg.ramp_up_ds=2;cfg.decel_distance_mm=20;cfg.min_pwm_pct=20;cfg.max_run_seconds=20;cfg.saver_seconds=0;
 assert(TouchCal_SaveSettings(&cal,&cfg));run(65000);
 assert(verify_pages==2&&leg==5&&TouchCal_LoadSettings(&saved)&&saved.timed.status==1);
 assert(saved.timed.mode&&saved.timed.low_cm==70&&saved.timed.high_cm==80);
 assert(saved.height_saved&&!saved.height_dirty&&saved.saved_height_centi_cm==7000);
 assert(saved.timed.area[0]>495000&&saved.timed.area[0]<505000&&saved.timed.area[1]>495000&&saved.timed.area[1]<505000);
 assert(saved.timed.raise_pct==60&&saved.timed.lower_pct==50&&saved.timed.ramp_ds==2&&saved.timed.decel_mm==20&&saved.timed.min_pwm==20);
 EncoderSnapshot encoder;Encoder_Read(&encoder);assert(!encoder.ready&&!Motor_GetFault());
 /* An interrupted measurement cannot install valid timing data. */
 memset(flash,255,2048);assert(TouchCal_SaveSettings(&cal,&cfg));physical_q=7000000;abort_leg=true;run(15000);
 assert(leg==2&&!verify_pages&&TouchCal_LoadSettings(&saved)&&saved.timed.status==0&&!saved.height_saved);
 puts("PASS: real profile-first timed wizard, physical switches, preliminary and full-profile passes, separate areas, no encoder, clean persistence and abort without valid calibration");
}
'''
def run_case(extra):
 source=fixture.replace('int main(void){','int calibration_suite_main(void){')
 source=source.replace('void ILI9341_Init(void){Motor_Init();Encoder_Init();}','void ILI9341_Init(void){Motor_Init();}')
 source=source.replace('void ILI9341_DrawStringNoDMA(', 'static void glyph(unsigned,unsigned,const char*);\nvoid ILI9341_DrawStringNoDMA(')
 source=source.replace('    if(label_override)label_override(s);','    glyph(x,y,s);if(label_override)label_override(s);')
 source=source.replace('void HAL_Delay(uint32_t ms){','static int64_t physical_q;static unsigned stop_at_tick;\nvoid HAL_Delay(uint32_t ms){')
 source=source.replace('++tick;host_adc_tick();Motor_Tick1ms(tick);Encoder_Tick1ms(tick);','''++tick;if(motor_output)physical_q+=(motor_direction==MOTOR_RAISE?1:-1)*(int64_t)motor_duty*2;
    if(physical_q<7000000)physical_q=7000000;
    if(physical_q>8000000)physical_q=8000000;
    physical_limits=physical_q<=7000000?1:physical_q>=8000000?2:0;
    host_adc_tick();Motor_Tick1ms(tick);Encoder_Tick1ms(tick);''')
 source=source.replace('    assert(tick<120000);','    if(stop_at_tick&&tick>=stop_at_tick)longjmp(stop,1);\n    assert(tick<120000);')
 extra=extra.replace('static int64_t physical_q=7000000;','').replace(',stop_at_tick;', ';')
 # Every test run starts at the physical low endpoint, independent of MCU boot.
 extra=extra.replace('assert(TouchCal_SaveSettings(&cal,&cfg));run(65000);','physical_q=7000000;assert(TouchCal_SaveSettings(&cal,&cfg));run(65000);')
 run_test(source+extra)

if __name__=="__main__":run_case(extra)
