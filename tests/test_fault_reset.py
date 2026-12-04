"""Fault acknowledgement health gates and real 3-second touch hold/reset consumption."""
from test_touch_calibration import fixture, run_test
extra=r'''
static DeviceSettings cfg;
static void setup(void){tick=0;current_adc_ok=true;current_adc_clipped=false;current_adc_raw=0;Motor_Init();Encoder_Init();Motor_CurrentInit();Settings_Default(&cfg);cfg.raise_current_da=cfg.lower_current_da=1;Motor_Configure(&cfg);}
static void fault_current(void){current_adc_raw=1000;for(unsigned i=0;i<100&&!Motor_GetFault();++i){Motor_Service();Motor_Request(MOTOR_RAISE,50);++tick;host_adc_tick();Motor_Tick1ms(tick);}assert(Motor_GetFault()==MOTOR_FAULT_CURRENT&&!motor_output);}
typedef struct {unsigned from,to,x,y;bool valid;} Contact;
static Contact contacts[8];static unsigned count,end_at,reset_labels;
static bool clear_sensor;
static bool point(uint16_t *x,uint16_t *y){for(unsigned i=0;i<count;++i)if(tick>=contacts[i].from&&tick<contacts[i].to){*x=contacts[i].x;*y=contacts[i].y;return contacts[i].valid;}return false;}
static bool pressed(void){for(unsigned i=0;i<count;++i)if(tick>=contacts[i].from&&tick<contacts[i].to)return true;return false;}
static void label(const char *s){if(!strcmp(s,"RESET - HOLD 3s")){++reset_labels;assert(!motor_output);}}
static void run(unsigned end){tick=ready_at=0;step=-1;ready_count=0;goal=100;boot_hold=menu_test=0;end_at=end;reset_labels=motor_runs=reset_hidden_at=0;current_adc_raw=1000;
 point_override=point;pressed_override=pressed;label_override=label;
 if(setjmp(stop)==0)hmi_main();
 assert(!motor_output&&reset_labels);
}
int main(void){
 setup();fault_current();assert(Motor_ResetFault());assert(!motor_output&&!Motor_MovingTo()&&Motor_GetState()==MOTOR_STOPPED);++tick;host_adc_tick();Motor_Tick1ms(tick);assert(!motor_output);current_adc_raw=0;Motor_Service();Motor_Request(MOTOR_LOWER,50);for(unsigned i=0;i<260;++i){Motor_Service();Motor_Request(MOTOR_LOWER,50);++tick;host_adc_tick();Motor_Tick1ms(tick);}assert(motor_output&&motor_direction==MOTOR_LOWER);Motor_Stop();
 setup();fault_current();current_adc_ok=false;assert(!Motor_ResetFault()&&Motor_GetFault()==MOTOR_FAULT_CURRENT);current_adc_ok=true;current_adc_clipped=true;assert(!Motor_ResetFault());current_adc_clipped=false;encoder_counter=(uint16_t)(encoder_counter+32768);Encoder_Tick1ms(++tick);assert(!Motor_ResetFault());Encoder_Zero();assert(Motor_ResetFault());
 setup();Motor_EmergencyStop();assert(!Motor_ResetFault()&&Motor_GetFault()==MOTOR_FAULT_EMERGENCY);
 flash=mmap((void*)0x0800f000,4096,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_ANONYMOUS|MAP_FIXED,-1,0);assert(flash!=MAP_FAILED);flash+=2048;memset(flash,255,2048);
 uint16_t raw[3][2];TouchCalibration cal;for(unsigned i=0;i<3;++i)raw_for(0,target[i][0],target[i][1],raw[i]);assert(TouchCal_Build(&cal,raw,target));Settings_Default(&cfg);cfg.raise_current_da=cfg.lower_current_da=1;assert(TouchCal_SaveSettings(&cal,&cfg));
 /* A 2.8-second hold cannot reset, even with healthy sensor data. */
 clear_sensor=true;count=2;contacts[0]=(Contact){100,500,275,45,true};contacts[1]=(Contact){800,3600,100,125,true};run(4000);assert(Motor_GetFault()==MOTOR_FAULT_CURRENT&&motor_runs==1);
 /* Two interrupted holds cannot accumulate to three seconds. */
 count=3;contacts[1]=(Contact){800,2500,100,125,true};contacts[2]=(Contact){2600,4400,100,125,true};run(4900);assert(Motor_GetFault()==MOTOR_FAULT_CURRENT&&motor_runs==1);
 /* Full hold clears, its entire contact is consumed; no automatic restart. */
 count=3;contacts[1]=(Contact){800,4100,100,125,true};contacts[2]=(Contact){4100,4400,275,45,true};run(4700);assert(!Motor_GetFault()&&motor_runs==1&&reset_hidden_at>=3800&&reset_hidden_at<4100);
 /* Only a later, fresh movement press drives. */
 count=4;contacts[3]=(Contact){4700,5100,275,45,true};run(5500);assert(!Motor_GetFault()&&motor_runs==2);
 /* Invalid coordinates cancel/reset the hold timer. */
 count=4;contacts[1]=(Contact){800,2400,100,125,true};contacts[2]=(Contact){2400,2500,100,125,false};contacts[3]=(Contact){2500,4200,100,125,true};run(4600);assert(Motor_GetFault()==MOTOR_FAULT_CURRENT);
 puts("PASS: stopped fault reset, ADC/encoder/emergency health gates, 3-second continuous valid hold, interrupted/invalid holds and release/fresh-command requirement");
}
'''
if __name__ == '__main__':
    source=fixture.replace('int main(void){','int calibration_suite_main(void){')
    source=source.replace('static uint16_t current_adc_raw;','static bool clear_sensor;\nstatic unsigned end_at,reset_hidden_at;\nstatic uint16_t current_adc_raw;')
    source=source.replace('void ILI9341_FillScreen(uint16_t c){}','void ILI9341_FillScreen(uint16_t c){if(tick>=3800 && tick<4100 && !Motor_GetFault() && Touch_IsPressed())reset_hidden_at=tick;}')
    # Home clears in cooperative bands; observe the first band as well as
    # legacy full-screen clears when checking immediate Reset disappearance.
    source=source.replace('    assert(x+w<=320 && y+h<=240);',
        '    assert(x+w<=320 && y+h<=240);if(x==0 && y==0 && w==320 && h==8 && tick>=3800 && tick<4100 && !Motor_GetFault() && Touch_IsPressed())reset_hidden_at=tick;')
    source=source.replace('    assert(tick<120000);','    if(clear_sensor&&tick>600)current_adc_raw=0;\n    if(end_at&&tick>=end_at)longjmp(stop,1);\n    assert(tick<120000);')
    extra=extra.replace('static bool clear_sensor;','').replace('count,end_at,reset_labels','count,reset_labels')
    run_test(source+extra)
