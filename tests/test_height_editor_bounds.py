"""Learned physical bounds constrain operating limits in both modes, not endpoint entry."""
from test_touch_calibration import fixture, run_test
from test_layered_hmi import extra as helpers
extra=helpers.split('int main(void){')[0]+r''' 
static unsigned physical_hints,preset_hints;
static void bounds_label(const char *s){label(s);if(!strcmp(s,"73-93 cm"))++physical_hints;if(!strcmp(s,"74-92 cm"))++preset_hints;}
int main(void){
 flash=mmap((void*)0x0800f000,4096,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_ANONYMOUS|MAP_FIXED,-1,0);assert(flash!=MAP_FAILED);flash+=2048;
 uint16_t raw[3][2];TouchCalibration cal;for(unsigned i=0;i<3;++i)raw_for(0,target[i][0],target[i][1],raw[i]);assert(TouchCal_Build(&cal,raw,target));
 for(unsigned mode=0;mode<2;++mode){
 memset(flash,255,2048);DeviceSettings cfg,saved;Settings_Default(&cfg);
 assert(Settings_Teach(&cfg,73,93,2000));cfg.min_cm=75;cfg.max_cm=90;
 cfg.memory_cm[0]=76;cfg.memory_cm[1]=80;cfg.memory_cm[2]=89;
 cfg.timed.mode=mode;cfg.timed.status=1;cfg.timed.low_cm=73;cfg.timed.high_cm=93;
 cfg.timed.area[0]=cfg.timed.area[1]=100000;cfg.timed.raise_pct=cfg.raise_pct;cfg.timed.lower_pct=cfg.lower_pct;
 cfg.timed.ramp_ds=cfg.ramp_up_ds;cfg.timed.decel_mm=cfg.decel_distance_mm;cfg.timed.min_pwm=cfg.min_pwm_pct;
 cfg.height_saved=1;cfg.saved_height_centi_cm=8000;cfg.saver_seconds=0;
 assert(TouchCal_SaveSettings(&cal,&cfg));reset();
 motion();tap(150,217);tap(60,64);tap(30,64);number("72");number("94");number("74");
 tap(30,140);number("94");number("92");tap(260,217);
 tick=ready_at=0;step=-1;ready_count=0;goal=2;boot_hold=menu_test=0;point_override=point;pressed_override=pressed;label_override=bounds_label;
 if(setjmp(stop)==0)hmi_main();assert(ready_count==2&&!motor_output);
 assert(TouchCal_LoadSettings(&saved)&&saved.min_cm==74&&saved.max_cm==92);
 assert(saved.cal_low_cm==73&&saved.cal_high_cm==93&&saved.timed.low_cm==73&&saved.timed.high_cm==93);
 }
 assert(physical_hints>=4);puts("PASS: encoder/timed physical range hints, above-max digits and below-min confirmation rejected, valid edits persisted");
}
'''
if __name__=='__main__':run_test(fixture.replace('int main(void){','int calibration_suite_main(void){')+extra)
