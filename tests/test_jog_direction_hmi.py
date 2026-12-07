"""Home jog fault/reset presentation and actual Motor Test exemption lifetime."""
from test_touch_calibration import fixture, run_test
extra = r'''
typedef struct {unsigned from,to,x,y;} Contact;
static Contact contacts[24];static unsigned n,end_at,wrong_labels,reset_labels,test_labels,bypass_labels,stall_labels;
static int injected_delta=-4;
static bool point(uint16_t*x,uint16_t*y){for(unsigned i=0;i<n;++i)if(tick>=contacts[i].from&&tick<contacts[i].to){*x=contacts[i].x;*y=contacts[i].y;return true;}return false;}
static bool pressed(void){uint16_t x,y;return point(&x,&y);}
static void label(const char*s){
 if(!strcmp(s,"NO PROGRESS")){++stall_labels;assert(!motor_output);}
 if(!strcmp(s,"WRONG DIRECTION")){++wrong_labels;assert(!motor_output);}
 if(!strcmp(s,"RESET - HOLD 3s"))++reset_labels;
 if(!strcmp(s,"MOTOR TEST"))++test_labels;
 if(!strcmp(s,"HEIGHT LIMITS OFF"))++bypass_labels;
}
static void tap(unsigned t,unsigned x,unsigned y){contacts[n++]=(Contact){t,t+90,x,y};}
static void run(unsigned end){
 tick=ready_at=0;step=-1;ready_count=0;goal=999;boot_hold=menu_test=0;end_at=end;
 motor_runs=wrong_labels=reset_labels=test_labels=bypass_labels=stall_labels=0;
 point_override=point;pressed_override=pressed;label_override=label;
 if(setjmp(stop)==0)hmi_main();
 assert(!motor_output);
}
int main(void){
 flash=mmap((void*)0x0800f000,4096,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_ANONYMOUS|MAP_FIXED,-1,0);assert(flash!=MAP_FAILED);flash+=2048;
 uint16_t raw[3][2];TouchCalibration cal;for(unsigned i=0;i<3;++i)raw_for(0,target[i][0],target[i][1],raw[i]);assert(TouchCal_Build(&cal,raw,target));
 DeviceSettings cfg;Settings_Default(&cfg);cfg.counts_configured=1;cfg.counts_per_cm_centi=40000;
 cfg.raise_current_da=cfg.lower_current_da=50;cfg.height_saved=1;cfg.saved_height_centi_cm=9000;cfg.sound_muted=1;
 /* Both Home buttons show the fault and reset, without held-command restart. */
 for(unsigned lower=0;lower<2;++lower){
  memset(flash,255,2048);assert(TouchCal_SaveSettings(&cal,&cfg));injected_delta=lower?4:-4;
  n=1;contacts[0]=(Contact){100,450,275,lower?170:45};run(700);
  assert(wrong_labels&&reset_labels&&motor_runs==1&&Motor_GetFault()==MOTOR_FAULT_WRONG_DIRECTION);
 }
 /* Home missing-count stop presents the same reset affordance. */
 memset(flash,255,2048);assert(TouchCal_SaveSettings(&cal,&cfg));injected_delta=0;
 n=1;contacts[0]=(Contact){100,1600,275,45};run(1900);
 assert(stall_labels&&reset_labels&&motor_runs==1&&Motor_GetFault()==MOTOR_FAULT_STALL);
 /* A continuous3-second hold clears; old contact never restarts motion. */
 memset(flash,255,2048);assert(TouchCal_SaveSettings(&cal,&cfg));injected_delta=-4;
 n=2;contacts[0]=(Contact){100,450,275,45};contacts[1]=(Contact){600,3900,100,125};run(4200);
 assert(wrong_labels&&reset_labels&&motor_runs==1&&!Motor_GetFault());
 /* Test screen permits wrong-sign feedback, but Back removes the exemption.
    A later Home jog must then latch and display the ordinary fault. */
 memset(flash,255,2048);assert(TouchCal_SaveSettings(&cal,&cfg));n=0;
 tap(100,20,20);tap(400,60,140);tap(700,150,217);tap(1000,240,140);tap(1300,30,90);
 contacts[n++]=(Contact){1600,2000,240,155};tap(2200,40,217);
 tap(2500,40,217);tap(2800,40,217);tap(3100,40,217);
 contacts[n++]=(Contact){3500,3900,275,45};run(4300);

 assert(test_labels>=1&&bypass_labels==1&&motor_runs==2&&wrong_labels&&reset_labels);
 assert(Motor_GetFault()==MOTOR_FAULT_WRONG_DIRECTION);
 /* Reproduce the reported boundary deadlock through the real menu and HMI
    preflight. Wrong encoder sign crosses Min, then Lower must still energize. */
 cfg.min_cm=74;cfg.max_cm=84;cfg.memory_cm[0]=74;cfg.memory_cm[1]=79;cfg.memory_cm[2]=84;cfg.saved_height_centi_cm=7400;cfg.decel_distance_mm=100;
 cfg.min_pwm_pct=0;memset(flash,255,2048);assert(TouchCal_SaveSettings(&cal,&cfg));n=0;
 tap(100,20,20);tap(400,60,140);tap(700,150,217);tap(1000,240,140);tap(1300,30,90);
 contacts[n++]=(Contact){1600,1950,240,155};contacts[n++]=(Contact){2300,2650,60,155};
 tap(2900,40,217);tap(3200,40,217);tap(3500,40,217);tap(3800,40,217);
 motor_raises=motor_lowers=0;run(4200);
 assert(motor_runs==2&&motor_raises&&motor_lowers&&!Motor_GetFault()&&bypass_labels==1);
 puts("PASS: Home Raise/Lower mismatch fault+reset/3-second recovery; Motor Test exemption ends on Back");
}
'''
if __name__ == '__main__':
    source = fixture.replace('int main(void){', 'int calibration_suite_main(void){')
    source = source.replace('static bool motor_output;', 'static int injected_delta;\nstatic unsigned end_at;\nstatic bool motor_output;')
    source = source.replace('for(uint32_t i=0;i<ms;++i){++tick;', 'for(uint32_t i=0;i<ms;++i){if(motor_output)encoder_counter=(uint16_t)(encoder_counter+injected_delta);++tick;')
    source = source.replace('    assert(tick<120000);', '    if(end_at&&tick>=end_at)longjmp(stop,1);\n    assert(tick<120000);')
    source = source.replace('    if(label_override)label_override(s);', '    if(!strcmp(s,\"HEIGHT LIMITS OFF\")){assert(x==125&&y==2);assert(x+strlen(s)*11<=320&&y+23<=240);}\n    if(label_override)label_override(s);')
    extra = extra.replace('n,end_at,wrong_labels', 'n,wrong_labels').replace('static int injected_delta=-4;', '')
    run_test(source + extra)
