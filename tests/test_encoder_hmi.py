"""Exercise the actual live diagnostic UI with counts changing without touch."""
from test_touch_calibration import fixture,run_test

extra=r'''
typedef struct {unsigned at,x,y;} Event;
static Event events[100];static unsigned n,next_at;
static bool diagnostic,saw_pos,saw_neg,saw_idle,saw_zero,saw_unset,saw_large;
static unsigned headers,travel_checks,pulse_mode;
static uint32_t expected_scale,new_scale;
static int64_t displayed_count;
static uint16_t counter_source(void){
    int64_t value=pulse_mode==2?(int64_t)tick*32760:
        tick<3000?(int64_t)tick*4:tick<5000?12000-(int64_t)(tick-3000)*8:-4000;
    static const uint8_t gray[4]={0,1,3,2};encoder_ab=gray[(uint64_t)value&3];
    return (uint16_t)value;
}
static void tap(unsigned x,unsigned y){assert(n<100);events[n++]=(Event){next_at,x,y};next_at+=300;}
static void open_test(void){tap(20,20);for(unsigned i=0;i<6;++i)tap(150,217);tap(30,170);}
static bool point(uint16_t *x,uint16_t *y){
    for(unsigned i=0;i<n;++i)if(tick>=events[i].at && tick<events[i].at+90){*x=events[i].x;*y=events[i].y;return true;}
    return false;
}
static bool pressed(void){uint16_t x,y;return point(&x,&y);}
static void draw(uint16_t x,uint16_t y,const char *s,uint16_t c){
    if(y==2){
        diagnostic=strcmp(s,"ENCODER TEST")==0;
        if(diagnostic){++headers;if(headers>1 && new_scale)expected_scale=new_scale;}
    }
    if(y==5 && strncmp(s,"SETTINGS ",9)==0)diagnostic=false;
    if(!diagnostic)return;
    assert(!motor_output && !motor_runs);
    if(strcmp(s,"DIR: POSITIVE")==0)saw_pos=true;
    if(strcmp(s,"DIR: NEGATIVE")==0)saw_neg=true;
    if(strcmp(s,"DIR: STOPPED")==0)saw_idle=true;
    if(strcmp(s,"SET SCALE")==0)saw_unset=true;
    if(y==54 && c==GREEN){
        displayed_count=strtoll(s,NULL,10);
        assert(x+strlen(s)*11==308 && x>=88);
        if(displayed_count>INT32_MAX)saw_large=true;
        if(displayed_count==0 && tick>3600)saw_zero=true;
    }
    if(y==118 && c==GREEN){
        assert(expected_scale);
        char *end;bool negative=s[0]=='-';unsigned long long whole=strtoull(s+negative,&end,10);
        assert(end[0]=='.' && end[1]>='0' && end[1]<='9' && end[2]>='0' && end[2]<='9' && !end[3]);
        int64_t actual=(int64_t)(whole*100+(end[1]-'0')*10+end[2]-'0');if(negative)actual=-actual;
        assert(actual==displayed_count*10000/expected_scale);++travel_checks;
    }
}
static void reset_script(void){n=0;next_at=100;headers=travel_checks=0;
    saw_pos=saw_neg=saw_idle=saw_zero=saw_unset=saw_large=diagnostic=false;new_scale=0;}
static void run_ui(void){
    tick=ready_at=0;step=-1;ready_count=0;goal=2;boot_hold=menu_test=0;
    motor_runs=motor_raises=motor_lowers=0;
    point_override=point;pressed_override=pressed;encoder_counter_override=counter_source;encoder_draw_override=draw;
    if(setjmp(stop)==0)hmi_main();
    assert(ready_count==2 && !motor_runs && !motor_output);
}
int main(void){
    flash=mmap((void *)0x0800f000,4096,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_ANONYMOUS|MAP_FIXED,-1,0);
    assert(flash!=MAP_FAILED);flash+=2048;memset(flash,255,2048);
    uint16_t raw[3][2];TouchCalibration cal;
    for(unsigned i=0;i<3;++i)raw_for(0,target[i][0],target[i][1],raw[i]);
    assert(TouchCal_Build(&cal,raw,target));
    DeviceSettings s,loaded;Settings_Default(&s);s.saver_seconds=10;
    assert(Settings_Set(&s,SET_ENCODER_SCALE,40000));assert(TouchCal_SaveSettings(&cal,&s));
    uint8_t saved_page[2048];memcpy(saved_page,flash,2048);
    expected_scale=40000;reset_script();open_test();next_at=3600;tap(40,217);
    next_at=17500;tap(260,217);tap(40,217);run_ui();
    assert(headers==1 && saw_pos && saw_neg && saw_idle && saw_zero && travel_checks>10);
    assert(memcmp(saved_page,flash,2048)==0); /* Includes ZERO; no test data writes. */
    /* An unset scale still displays raw counts. SCALE edits the menu draft. */
    s.counts_configured=0;assert(TouchCal_SaveSettings(&cal,&s));
    reset_script();expected_scale=0;new_scale=80000;open_test();tap(150,217);
    tap(277,134); /* CLR */tap(121,173); /* 8 */tap(121,212);tap(121,212); /* 00 */
    tap(277,173); /* keypad OK */tap(260,217); /* diagnostic BACK */tap(260,217); /* menu SAVE */
    run_ui();assert(saw_unset && headers==2 && travel_checks>0);
    assert(TouchCal_LoadSettings(&loaded) && loaded.counts_configured && loaded.counts_per_cm_centi==80000);
    /* Long-running hardware capture crosses 32-bit totals without wrapping UI. */
    reset_script();expected_scale=80000;pulse_mode=2;open_test();next_at=73000;
    tap(260,217);tap(40,217);run_ui();assert(saw_large && travel_checks>100);
    puts("PASS: live count/rate/direction/travel, zero, stay-awake, scale draft/save, 32-bit crossing, no flash writes and motor inhibition");
}
'''
if __name__=='__main__':
    source=fixture.replace('int main(void){','int calibration_suite_main(void){')
    source=source.replace('void ILI9341_DrawStringNoDMA(',
        'static void (*encoder_draw_override)(uint16_t,uint16_t,const char *,uint16_t);\nvoid ILI9341_DrawStringNoDMA(')
    source=source.replace('    if(label_override)label_override(s);',
        '    if(encoder_draw_override)encoder_draw_override(x,y,s,c);\n    if(label_override)label_override(s);')
    run_test(source+extra)
