"""Real boot consent, stale-height persistence, reference recovery and invalid-profile lockout."""
from test_touch_calibration import fixture,run_test
extra=r'''
static bool accept,warning_seen;static unsigned warning_at,finish_at;
static void glyph(unsigned x,unsigned y,const char*s){if(x==8&&y==2&&!strcmp(s,"POSITION UNCERTAIN")){warning_seen=true;warning_at=tick;}}
static bool point(uint16_t*x,uint16_t*y){if(warning_seen&&tick>=warning_at+100&&tick<warning_at+190){*x=accept?260:40;*y=217;return true;}return false;}
static bool pressed(void){uint16_t x,y;return point(&x,&y);}
static void run(void){tick=ready_at=0;step=-1;ready_count=0;goal=100;boot_hold=menu_test=0;warning_seen=false;finish_at=2000;point_override=point;pressed_override=pressed;
 if(setjmp(stop)==0)hmi_main();
 assert(!motor_output);}
int main(void){
 flash=mmap((void*)0x0800f000,4096,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_ANONYMOUS|MAP_FIXED,-1,0);assert(flash!=MAP_FAILED);flash+=2048;memset(flash,255,2048);
 uint16_t raw[3][2];TouchCalibration cal;for(unsigned i=0;i<3;++i)raw_for(0,target[i][0],target[i][1],raw[i]);assert(TouchCal_Build(&cal,raw,target));
 DeviceSettings cfg,saved;Settings_Default(&cfg);cfg.timed.mode=1;cfg.timed.high_cm=180;cfg.timed.area[0]=cfg.timed.area[1]=900000;
 Settings_TimedProfile(&cfg,true);cfg.height_saved=cfg.height_dirty=1;cfg.saved_height_centi_cm=7500;cfg.saver_seconds=0;
 assert(TouchCal_SaveSettings(&cal,&cfg));accept=false;run();int32_t h;assert(warning_seen&&!Motor_GetHeight(&h));
 assert(TouchCal_LoadSettings(&saved)&&saved.height_dirty);
 accept=true;run();assert(warning_seen&&Motor_GetHeight(&h)&&h==7500);
 assert(TouchCal_LoadSettings(&saved)&&saved.height_saved&&!saved.height_dirty&&saved.timed.uncertain);
 run();assert(!warning_seen&&Motor_GetHeight(&h)&&h==7500);
 physical_limits=1;run();assert(Motor_GetHeight(&h)&&h==0);
 assert(TouchCal_LoadSettings(&saved)&&!saved.timed.uncertain&&!saved.height_dirty&&saved.saved_height_centi_cm==0);
 physical_limits=0;cfg.timed.status=2;assert(TouchCal_SaveSettings(&cal,&cfg));run();assert(!Motor_MoveTo(80)&&Motor_MoveError(80));
 puts("PASS: explicit stale-estimate accept/decline, uncertain clean restart, endpoint recovery and calibration lockout retained across boot");
}
'''
if __name__=='__main__':
 source=fixture.replace('int main(void){','int calibration_suite_main(void){').replace('void ILI9341_Init(void){Motor_Init();Encoder_Init();}','void ILI9341_Init(void){Motor_Init();}')
 source=source.replace('void ILI9341_DrawStringNoDMA(', 'static void glyph(unsigned,unsigned,const char*);\nvoid ILI9341_DrawStringNoDMA(').replace('    if(label_override)label_override(s);','    glyph(x,y,s);if(label_override)label_override(s);')
 source=source.replace('void HAL_Delay(uint32_t ms){','static unsigned finish_at;\nvoid HAL_Delay(uint32_t ms){').replace('    assert(tick<120000);','    if(finish_at&&tick>=finish_at)longjmp(stop,1);\n    assert(tick<120000);')
 extra=extra.replace('warning_at,finish_at;','warning_at;')
 run_test(source+extra)
