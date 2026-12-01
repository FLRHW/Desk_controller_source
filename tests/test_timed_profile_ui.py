"""Real timed profile editors apply recalibration lockout; Cancel does not."""
from test_touch_calibration import fixture,run_test
from test_layered_hmi import extra as layered
helpers=layered[:layered.index('int main(void){')]
main=r'''
int main(void){
 flash=mmap((void*)0x0800f000,4096,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_ANONYMOUS|MAP_FIXED,-1,0);assert(flash!=MAP_FAILED);flash+=2048;memset(flash,255,2048);
 uint16_t raw[3][2];TouchCalibration cal;for(unsigned i=0;i<3;++i)raw_for(0,target[i][0],target[i][1],raw[i]);assert(TouchCal_Build(&cal,raw,target));
 DeviceSettings cfg,saved;Settings_Default(&cfg);cfg.timed.mode=1;cfg.timed.high_cm=180;
 cfg.timed.area[0]=900000;cfg.timed.area[1]=1800000;Settings_TimedProfile(&cfg,true);
 cfg.height_saved=1;cfg.saved_height_centi_cm=7500;assert(TouchCal_SaveSettings(&cal,&cfg));
 reset();motion();tap(60,64);tap(60,64);number("40");tap(40,217);tap(40,217);tap(40,217);run();
 assert(TouchCal_LoadSettings(&saved)&&saved.timed.status==1&&saved.lower_pct==50&&!Motor_MoveError(80));
 reset();motion();tap(60,64);tap(60,64);number("40");tap(260,217);tap(40,217);run();
 assert(TouchCal_LoadSettings(&saved)&&saved.timed.status==2&&saved.lower_pct==40&&!Motor_MoveTo(80));
 assert(!strcmp(Motor_MoveError(80),"RECALIBRATE TIMED MODE"));
 puts("PASS: actual timed profile Cancel keeps calibration, Save persists invalidation and blocks presets");
}
'''
if __name__=='__main__':run_test(fixture.replace('int main(void){','int calibration_suite_main(void){')+helpers+main)
