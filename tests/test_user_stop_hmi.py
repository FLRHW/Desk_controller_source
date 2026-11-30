"""Real HMI release/drag/raw-touch stops with a timed backend seam and flash guards."""
from test_touch_calibration import fixture,run_test
extra=r'''
typedef struct{unsigned from,to,x,y;bool valid;} Contact;
static Contact contacts[8];static unsigned n,end_at;
static bool point(uint16_t*x,uint16_t*y){for(unsigned i=0;i<n;++i)if(tick>=contacts[i].from&&tick<contacts[i].to){*x=contacts[i].x;*y=contacts[i].y;return contacts[i].valid;}return false;}
static bool pressed(void){for(unsigned i=0;i<n;++i)if(tick>=contacts[i].from&&tick<contacts[i].to)return true;return false;}
static void run(unsigned end){
 tick=ready_at=0;step=-1;ready_count=0;goal=100;boot_hold=menu_test=0;end_at=end;
 motor_runs=ramp_starts=0;motor_last_off=ramp_at=0;
 point_override=point;pressed_override=pressed;label_override=NULL;
 if(setjmp(stop)==0)hmi_main();
 assert(!motor_output&&!MotorIO_CurrentRampActive()&&!Motor_GetFault());
}
int main(void){
 flash=mmap((void*)0x0800f000,4096,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_ANONYMOUS|MAP_FIXED,-1,0);assert(flash!=MAP_FAILED);flash+=2048;memset(flash,255,2048);
 uint16_t raw[3][2];TouchCalibration cal;for(unsigned i=0;i<3;++i)raw_for(0,target[i][0],target[i][1],raw[i]);assert(TouchCal_Build(&cal,raw,target));
 DeviceSettings cfg,loaded;Settings_Default(&cfg);cfg.counts_configured=1;cfg.counts_per_cm_centi=10000;
 cfg.raise_current_da=cfg.lower_current_da=50;cfg.height_saved=1;cfg.saved_height_centi_cm=9000;
 cfg.memory_cm[0]=100;assert(TouchCal_SaveSettings(&cal,&cfg));
 for(unsigned lower=0;lower<2;++lower){
  n=1;contacts[0]=(Contact){100,500,275,lower?170:45,true};run(1100);
  assert(motor_runs==1&&ramp_starts==1&&ramp_at>=500&&ramp_at<=510);
  assert(motor_last_off==ramp_at+50);
  assert(TouchCal_LoadSettings(&loaded)&&loaded.height_saved&&!loaded.height_dirty);
 }
 /* Drag/invalid coordinates uses the same50ms request, not a hard cleanup. */
 n=2;contacts[0]=(Contact){100,400,275,45,true};contacts[1]=(Contact){400,600,200,20,false};run(1100);
 assert(motor_runs==1&&ramp_starts==1&&ramp_at>=400&&ramp_at<=410&&motor_last_off==ramp_at+50);
 /* Preset raw touch is consumed and waits out taper even if released early. */
 assert(TouchCal_SaveSettings(&cal,&cfg));n=2;contacts[0]=(Contact){100,200,45,180,true};contacts[1]=(Contact){600,610,270,45,false};run(1250);
 assert(motor_runs==1&&ramp_starts==1&&ramp_at>=600&&ramp_at<=610&&motor_last_off==ramp_at+50);
 assert(!Motor_TakeTargetReached());
 /* A later menu transition must wait rather than cut short an ongoing release. */
 n=2;contacts[0]=(Contact){100,400,275,45,true};contacts[1]=(Contact){410,510,20,20,true};run(1000);
 assert(motor_runs==1&&ramp_starts==1&&motor_last_off==ramp_at+50);
 puts("PASS: real home Raise/Lower release, drag/invalid coordinates, preset raw-touch cancellation/consumption, repeated polling, menu transition and no flash writes before50ms physical stop");
}
'''
backend=r'''
bool MotorIO_StopRampStart(unsigned ms){
 if(!motor_output)return false;
 ramp_from=motor_duty;ramp_at=HAL_GetTick();ramp_ms=ms;ramp_end=ramp_at+ms;++ramp_starts;return true;
}
bool MotorIO_CurrentRampStart(void){return MotorIO_StopRampStart(1);}
bool MotorIO_CurrentRampActive(void){return ramp_end!=0;}
unsigned MotorIO_StopRampDuty(void){return ramp_end?(ramp_from*(ramp_end-HAL_GetTick())+ramp_ms-1)/ramp_ms:0;}
'''
if __name__=='__main__':
 source=fixture.replace('int main(void){','int calibration_suite_main(void){')
 source=source.replace('static bool motor_output;','static uint32_t ramp_end,ramp_at;static unsigned ramp_ms,ramp_from,ramp_starts;\nstatic bool motor_output;')
 source=source.replace('void MotorIO_Off(void){','void MotorIO_Off(void){ramp_end=0;')
 source=source.replace('/* Emulate the independent4-kHz ADC',backend+'\n/* Emulate the independent4-kHz ADC')
 source=source.replace('    assert(!locked && addr>=','    assert(!Motor_MovingTo());\n    assert(!locked && addr>=')
 source=source.replace('void HAL_Delay(uint32_t ms){','static unsigned end_at;\nvoid HAL_Delay(uint32_t ms){')
 source=source.replace('++tick;host_adc_tick();','++tick;if(ramp_end&&tick>=ramp_end)MotorIO_Off();if(motor_output)encoder_counter=(uint16_t)(encoder_counter+(motor_direction==MOTOR_RAISE?1:-1));host_adc_tick();')
 source=source.replace('    assert(tick<120000);','    if(end_at&&tick>=end_at)longjmp(stop,1);\n    assert(tick<120000);')
 extra=extra.replace('static unsigned n,end_at;','static unsigned n;')
 run_test(source+extra)
