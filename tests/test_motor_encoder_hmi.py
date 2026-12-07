"""Exercise combined manual PWM and encoder diagnostics, including slow drawing."""
from test_touch_calibration import fixture,run_test
extra=r'''
typedef struct {unsigned start,end,x,y;bool valid;} Contact;
static Contact contacts[80];static unsigned n;
static bool saw_current,saw_clipped,saw_unavailable,saw_sense_fault;
static bool view,saw_raise,saw_lower,saw_wait,saw_fault,saw_negative,blocked;
static unsigned zero_drops,frames,draw_cost,first_exit;
static bool force_block,freeze_encoder,reverse_encoder;
static int64_t shown_count;
static uint16_t counter_source(void){
    int64_t value=freeze_encoder?0:(int64_t)tick*(reverse_encoder?-4:4);
    return (uint16_t)value;
}
static void contact(unsigned start,unsigned end,unsigned x,unsigned y,bool valid){
    assert(n<80);contacts[n++]=(Contact){start,end,x,y,valid};
}
static void tap(unsigned at,unsigned x,unsigned y){contact(at,at+90,x==260&&y==217?40:x,y,true);}
static void open_test(void){
    tap(100,20,20);tap(400,60,140);tap(700,150,217);tap(1000,240,140);
    tap(1300,30,90); /* Motion page 2 -> Diagnostics -> Motor test. */
}
static bool raw_touch(void){
    for(unsigned i=0;i<n;++i)if(tick>=contacts[i].start && tick<contacts[i].end)return true;
    return false;
}
static bool point(uint16_t *x,uint16_t *y){
    for(unsigned i=0;i<n;++i)if(tick>=contacts[i].start && tick<contacts[i].end){
        *x=contacts[i].x;*y=contacts[i].y;return contacts[i].valid;
    }
    return false;
}
static void draw(uint16_t x,uint16_t y,const char *s,uint16_t c){
    if(y==2 && strcmp(s,"MOTOR TEST")==0){view=true;++frames;assert(!motor_output);}
    if(y==2 && strcmp(s,"DIAGNOSTICS")==0 && view){view=false;first_exit=tick;assert(!motor_output);}
    if(!view)return;
    if(!strcmp(s,"CURRENT SENSE: RESET"))saw_sense_fault=true;
    if(y==53 && !strcmp(s,"2.00 A"))saw_current=true;
    if(y==53 && !strcmp(s,"CS LIMIT"))saw_clipped=true;
    if(y==53 && !strcmp(s,"NO DATA"))saw_unavailable=true;
    if(strncmp(s,"RAISE ",6)==0)saw_raise=true;
    if(strncmp(s,"LOWER ",6)==0)saw_lower=true;
    if(strncmp(s,"WAIT LOWER 0%",13)==0)saw_wait=true;
    if(x==275 && y==78 && !strcmp(s,"NEG"))saw_negative=true;
    if(strstr(s,"RELEASE TO RETRY"))saw_fault=true;
    if(x==110 && y==28 && c==GREEN){
        int64_t value=strtoll(s,NULL,10);
        if(!reverse_encoder && value<shown_count)++zero_drops;
        shown_count=value;
        assert(x==110 && x+strlen(s)*11<=308);
    }
    if(force_block && !blocked && motor_output && tick>=3400){
        blocked=true;HAL_Delay(100);assert(!motor_output && Motor_GetFault()==MOTOR_FAULT_TIMEOUT);
    }
    if(blocked && tick<4100)assert(!motor_output);
    if(draw_cost)HAL_Delay(draw_cost);
}
static void delay_draw(void){if(view && draw_cost)HAL_Delay(draw_cost);}
static void reset(void){
    n=zero_drops=frames=draw_cost=first_exit=0;shown_count=0;
    saw_current=saw_clipped=saw_unavailable=saw_sense_fault=false;
    view=saw_raise=saw_lower=saw_wait=saw_fault=saw_negative=blocked=false;
    force_block=freeze_encoder=reverse_encoder=false;
}
static void run_ui(void){
    tick=ready_at=0;step=-1;ready_count=0;goal=100;motor_test_end=0;for(unsigned i=0;i<n;++i)if(contacts[i].end+500>motor_test_end)motor_test_end=contacts[i].end+500;boot_hold=menu_test=0;
    motor_runs=motor_raises=motor_lowers=0;motor_first_lower=motor_last_off=0;
    point_override=point;pressed_override=raw_touch;
    encoder_counter_override=counter_source;combined_draw_override=draw;combined_delay_override=delay_draw;
    if(setjmp(stop)==0)hmi_main();
    assert(!motor_output);
}
int main(void){
    flash=mmap((void *)0x0800f000,4096,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_ANONYMOUS|MAP_FIXED,-1,0);
    assert(flash!=MAP_FAILED);flash+=2048;memset(flash,255,2048);
    uint16_t raw[3][2];TouchCalibration cal;
    for(unsigned i=0;i<3;++i)raw_for(0,target[i][0],target[i][1],raw[i]);
    assert(TouchCal_Build(&cal,raw,target));
    DeviceSettings s;Settings_Default(&s);s.raise_pct=25;s.lower_pct=75;s.raise_current_da=s.lower_current_da=50;s.saver_seconds=10;
    assert(Settings_Set(&s,SET_ENCODER_SCALE,40000));assert(TouchCal_SaveSettings(&cal,&s));
    uint8_t saved_page[2048];memcpy(saved_page,flash,2048);
    /* Direct reversal has no release gap. A fresh stopped ZERO is allowed,
       but dragging directly from RAISE to ZERO must not reset the count. */
    reset();open_test();contact(3000,3800,240,155,true);contact(3800,4700,60,155,true);
    tap(4800,150,217);contact(5400,6000,240,155,true);contact(6000,6200,150,217,true);
    tap(6600,260,217);tap(6900,40,217);run_ui();
    assert(motor_runs==3 && motor_raises && motor_lowers && saw_raise && saw_lower && saw_wait);
    assert(motor_first_lower>=3800+MOTOR_REVERSE_MS+MOTOR_SETUP_MS);
    assert(motor_last_off>=6000 && motor_last_off<=6010 && zero_drops==0 && first_exit>=6600);
    assert(memcmp(saved_page,flash,2048)==0);
    /* Each region may take 20 ms to clear/draw. Fresh-touch polling between
       regions must renew the 50 ms lease without blind keepalive commands. */
    reset();draw_cost=10;open_test();contact(3200,4600,240,155,true);
    tap(5200,260,217);tap(5600,40,217);run_ui();
    assert(motor_runs==1 && saw_raise && !saw_fault && motor_duty==25);
    /* A single blocked operation longer than the lease stops independently.
       The held contact cannot restart until release and a later fresh press. */
    reset();force_block=true;open_test();contact(3000,4100,240,155,true);
    contact(4500,5000,240,155,true);tap(5400,260,217);tap(5700,40,217);run_ui();
    assert(blocked && saw_fault && motor_runs==2 && !zero_drops);
    /* Invalid samples stop before drawing; returning over ZERO in the same
       raw contact must neither authorize PWM nor become a footer action. */
    reset();open_test();contact(3000,3500,240,155,true);contact(3500,3800,240,155,false);
    contact(3800,4100,150,217,true);tap(4400,260,217);tap(4700,40,217);run_ui();
    assert(motor_runs==1 && motor_last_off>=3500 && motor_last_off<=3510 && !zero_drops);
    /* Short footer glitches cannot zero. Motion-to-BACK requires a new tap. */
    reset();open_test();contact(3000,3010,150,217,true);
    contact(3300,3900,240,155,true);contact(3900,4100,260,217,true);
    tap(4400,260,217);tap(4700,40,217);run_ui();
    assert(!zero_drops && first_exit>=4400 && motor_runs==1);
    /* Leaving a pending reversal cancels it, and a drag to ZERO cannot reset. */
    reset();open_test();contact(3000,3400,240,155,true);contact(3400,3500,60,155,true);
    contact(3500,3700,150,217,true);tap(4000,260,217);tap(4300,40,217);run_ui();
    assert(motor_runs==1 && !motor_lowers && !zero_drops);
    /* The two extreme saved duty settings retain their hardware meanings. */
    s.raise_pct=0;s.lower_pct=100;assert(TouchCal_SaveSettings(&cal,&s));
    reset();open_test();contact(3000,3600,240,155,true);contact(4000,4700,60,155,true);
    tap(5000,260,217);tap(5300,40,217);run_ui();
    assert(motor_runs==1 && !motor_raises && motor_lowers && motor_duty==100);
    s.raise_pct=25;s.lower_pct=75;s.raise_current_da=s.lower_current_da=50;assert(TouchCal_SaveSettings(&cal,&s));
    /* External encoder direction is independent of the MCU test command. */
    reset();reverse_encoder=true;open_test();contact(3000,3800,240,155,true);
    tap(4100,260,217);tap(4400,40,217);run_ui();assert(saw_negative && saw_raise && motor_runs==1);
    /* Manual output testing does not require encoder movement; current
       supervision remains active, while preset progress needs counts. */
    reset();freeze_encoder=true;open_test();contact(3000,3800,240,155,true);
    tap(4100,260,217);tap(4400,40,217);run_ui();assert(saw_raise && motor_runs==1);
    reset();current_adc_raw=1000;open_test();contact(3000,3800,240,155,true);
    tap(4100,260,217);tap(4500,40,217);run_ui();assert(saw_current);
    reset();current_adc_clipped=true;open_test();contact(3000,3800,240,155,true);
    tap(4100,260,217);tap(4500,40,217);run_ui();assert(saw_sense_fault && Motor_GetFault()==MOTOR_FAULT_SENSE);
    reset();current_adc_clipped=false;current_adc_ok=false;open_test();contact(3000,3800,240,155,true);
    tap(4100,260,217);tap(4500,40,217);run_ui();assert(saw_unavailable);
    puts("PASS: combined PWM/counts, saved duty, reversal, release/invalid/drag stop, guarded zero/back, slow LCD renewal, lease fault recovery and independent external encoder");
}
'''
if __name__=='__main__':
    source=fixture.replace('int main(void){','int calibration_suite_main(void){')
    source=source.replace('void HAL_Delay(uint32_t ms){','static unsigned motor_test_end;\nvoid HAL_Delay(uint32_t ms){').replace('    assert(tick<120000);','    if(motor_test_end && tick>=motor_test_end)longjmp(stop,1);\n    assert(tick<120000);')
    source=source.replace('void ILI9341_DrawStringNoDMA(',
        'static void (*combined_draw_override)(uint16_t,uint16_t,const char *,uint16_t);\nvoid ILI9341_DrawStringNoDMA(')
    source=source.replace('    if(label_override)label_override(s);',
        '    if(combined_draw_override)combined_draw_override(x,y,s,c);\n    if(label_override)label_override(s);')
    source=source.replace('void ILI9341_FillRect(',
        'static void (*combined_delay_override)(void);\nvoid ILI9341_FillRect(')
    source=source.replace('    if(step<0 && ready_count && c==GREEN)++green;',
        '    if(combined_delay_override)combined_delay_override();\n    if(step<0 && ready_count && c==GREEN)++green;')
    source=source.replace('{assert(x+w<=320 && y+h<=240);}',
        '{assert(x+w<=320 && y+h<=240);if(combined_delay_override)combined_delay_override();}')
    run_test(source+extra)

