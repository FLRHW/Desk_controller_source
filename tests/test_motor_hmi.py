"""Drive the actual HMI and motor state machine with held/dragged/released touches."""
from test_touch_calibration import fixture, run_test

extra = r'''
typedef struct {uint32_t start,end;uint16_t x,y;bool valid;} Contact;
static Contact contacts[8];
static unsigned contact_count,menu_count,timeout_count;
static bool stall,stalled;
static void label(const char *s){
    if(strncmp(s,"SETTINGS ",9)==0)++menu_count;
    if(strcmp(s,"RELEASE TO RETRY")==0)++timeout_count;
}
static bool raw_touch(void){
    for(unsigned i=0;i<contact_count;++i)if(tick>=contacts[i].start && tick<contacts[i].end)return true;
    return false;
}
static bool point(uint16_t *x,uint16_t *y){
    if(stall && !stalled && tick>=300){stalled=true;HAL_Delay(100);assert(!motor_output);}
    for(unsigned i=0;i<contact_count;++i)if(tick>=contacts[i].start && tick<contacts[i].end){
        *x=contacts[i].x;*y=contacts[i].y;return contacts[i].valid;
    }
    return false;
}
static void run(unsigned end){
    tick=ready_at=0;ready_count=0;goal=100;step=-1;boot_hold=menu_test=0;
    motor_runs=motor_raises=motor_lowers=0;motor_first_lower=motor_last_off=0;
    menu_count=timeout_count=0;stalled=false;motor_test_end=end;
    point_override=point;pressed_override=raw_touch;label_override=label;
    if(setjmp(stop)==0)hmi_main();
    assert(!motor_output);
}
int main(void){
    flash=mmap((void *)0x0800f000,4096,PROT_READ|PROT_WRITE,
        MAP_PRIVATE|MAP_ANONYMOUS|MAP_FIXED,-1,0);
    assert(flash!=MAP_FAILED);flash+=2048;memset(flash,255,2048);
    uint16_t raw[3][2];TouchCalibration cal;
    for(unsigned i=0;i<3;++i)raw_for(0,target[i][0],target[i][1],raw[i]);
    assert(TouchCal_Build(&cal,raw,target));
    DeviceSettings settings;Settings_Default(&settings);settings.raise_pct=25;settings.lower_pct=75;
    assert(TouchCal_SaveSettings(&cal,&settings));
    contact_count=1;contacts[0]=(Contact){100,800,275,45,true};run(1200);
    assert(motor_runs==1 && motor_raises>0 && !motor_lowers && motor_duty==25);
    assert(motor_last_off>=800 && motor_last_off<=810 && !menu_count);
    /* Drag out stops immediately. A later opposite command observes the gap. */
    contact_count=3;contacts[0]=(Contact){100,400,275,45,true};
    contacts[1]=(Contact){400,500,200,20,true};contacts[2]=(Contact){500,1200,275,170,true};run(1500);
    assert(motor_runs==2 && motor_raises && motor_lowers && motor_duty==75);
    assert(motor_first_lower>=400+MOTOR_REVERSE_MS+MOTOR_SETUP_MS && !menu_count);
    /* A raw held contact without valid coordinates never authorizes PWM. */
    contact_count=1;contacts[0]=(Contact){100,800,275,45,false};run(1100);
    assert(!motor_runs);
    /* Lost samples stop an already running motor before UI feedback. */
    contact_count=2;contacts[0]=(Contact){100,400,275,45,true};
    contacts[1]=(Contact){400,800,275,45,false};run(1100);
    assert(motor_runs==1 && motor_last_off>=400 && motor_last_off<=410);
    /* Independent timeout while touch acquisition is blocked; held commands
       cannot restart. Release and a new press recover deliberately. */
    stall=true;contact_count=2;contacts[0]=(Contact){100,900,275,45,true};
    contacts[1]=(Contact){1100,1500,275,45,true};run(1800);stall=false;
    assert(stalled && timeout_count>0 && motor_runs==2 && !Motor_GetFault());
    /* Gear and memory touches never drive the motor, including modal menus. */
    contact_count=1;contacts[0]=(Contact){100,300,20,20,true};run(900);
    assert(menu_count>0 && !motor_runs);
    contacts[0]=(Contact){100,600,45,180,true};run(900);assert(!motor_runs && !menu_count);
    /* Waking over LIFT consumes that contact. Only the second press runs. */
    settings.saver_seconds=10;assert(TouchCal_SaveSettings(&cal,&settings));
    contact_count=2;contacts[0]=(Contact){11000,11500,275,45,true};
    contacts[1]=(Contact){11800,12200,275,45,true};run(12500);
    assert(ready_count==2 && motor_runs==1 && motor_raises && !menu_count);
    puts("PASS: held raise/lower speeds, release/drag/lost-sample stop, reversal, blocked-UI timeout, fresh-press recovery modal inhibition and wake-touch consumption");
}
'''
if __name__ == '__main__':
    source=fixture.replace('int main(void){','int calibration_suite_main(void){')
    source=source.replace('void HAL_Delay(uint32_t ms){','static uint32_t motor_test_end;\nvoid HAL_Delay(uint32_t ms){')
    source=source.replace('    assert(tick<120000);','    if(motor_test_end && tick>=motor_test_end)longjmp(stop,1);\n    assert(tick<120000);')
    run_test(source+extra)
