"""Exercise real HMI idle timing, animation bounds and wake-touch consumption."""
from test_touch_calibration import fixture, run_test

extra = r'''
static uint32_t wake_at, wake_end, activity_at;
static unsigned menu_labels;
static unsigned disabled_until;
static bool raw_contact(void){
    return (tick>=wake_at && tick<wake_end) ||
           (activity_at && tick>=activity_at && tick<activity_at+100);
}
static bool contact_point(uint16_t *x,uint16_t *y){
    /* Raw contact without a valid coordinate still resets inactivity. */
    if(activity_at && tick>=activity_at && tick<activity_at+100)return false;
    if(!raw_contact())return false;
    *x=20;*y=20;return true; /* Wake contact is over the gear: must not open it. */
}
static void check_label(const char *s){if(strcmp(s,"SETTINGS")==0)++menu_labels;}
int main(void){
    flash=mmap((void *)0x0800f000,4096,PROT_READ|PROT_WRITE,
        MAP_PRIVATE|MAP_ANONYMOUS|MAP_FIXED,-1,0);
    assert(flash!=MAP_FAILED);flash+=2048;memset(flash,255,2048);
    uint16_t raw[3][2];TouchCalibration cal;
    for(unsigned i=0;i<3;++i)raw_for(0,target[i][0],target[i][1],raw[i]);
    assert(TouchCal_Build(&cal,raw,target));
    DeviceSettings s;Settings_Default(&s);s.saver_seconds=10;
    for(unsigned mode=0;mode<2;++mode)
    for(unsigned type=0;type<SETTINGS_SAVER_TYPES;++type){
        s.light_mode=mode;s.saver_type=type;s.colour_index=1;
        s.value_colour_index=type==0?8:mode?6:5;
        expected_ink=Settings_Colour(s.value_colour_index);if(!expected_ink)expected_ink=WHITE;
        saver_ink_draws=0;assert(TouchCal_SaveSettings(&cal,&s));
        tick=ready_at=0;step=-1;ready_count=0;goal=2;
        boot_hold=menu_test=0;animation_draws=menu_labels=saver_started=0;
        activity_at=type==3?9000:0;
        unsigned expected=activity_at?19090:10000;
        wake_at=expected+(type==2?30000:500);wake_end=wake_at+(type==1?15000:500);
        rain_coverage=0;
        clock_offset=type==2?UINT32_MAX-5000U:0;
        uint8_t saved_page[2048];memcpy(saved_page,flash,2048);
        point_override=contact_point;pressed_override=raw_contact;label_override=check_label;
        if(setjmp(stop)==0)hmi_main();
        assert(ready_count==2 && saver_started==expected && ready_at>=wake_end);
        assert(wake_background==(mode?WHITE:BLACK));
        assert(programs==21 && memcmp(saved_page,flash,2048)==0);
        assert(menu_labels==0); /* Neither press nor release activates the gear. */
        assert(animation_draws>0&&saver_ink_draws>0);
        if(type==2)assert(rain_coverage==((1ULL<<48)-1));
    }
    /* Disabled is independent of selected animation and must not enter a
       saver even well beyond the old minimum timeout. No writes during idle. */
    s.saver_seconds=0;s.saver_type=0;assert(TouchCal_SaveSettings(&cal,&s));
    uint8_t saved_disabled[2048];memcpy(saved_disabled,flash,2048);
    tick=ready_at=clock_offset=0;step=-1;ready_count=0;goal=100;boot_hold=menu_test=0;
    animation_draws=menu_labels=saver_started=activity_at=0;wake_at=wake_end=UINT32_MAX;
    disabled_until=50000;
    if(setjmp(stop)==0)hmi_main();
    assert(ready_count==1&&!saver_started&&!animation_draws&&!menu_labels&&!motor_output);
    assert(!memcmp(saved_disabled,flash,2048));disabled_until=0;
    puts("PASS: idle deadline/tick wrap, raw-contact reset, four savers in both themes, Values colour/black fallback, full-screen rain coverage, drawing bounds, long wake holds and no flash writes");
}
'''

if __name__ == '__main__':
    source = fixture.replace('int main(void){', 'int calibration_suite_main(void){')
    source = source.replace('void HAL_Delay(uint32_t ms){', 'static unsigned disabled_until;\nvoid HAL_Delay(uint32_t ms){')
    source = source.replace('    assert(tick<120000);','    if(disabled_until && tick>=disabled_until)longjmp(stop,1);\n    assert(tick<120000);')
    extra=extra.replace('static unsigned disabled_until;','')
    source = source.replace('uint32_t HAL_GetTick(void){return tick;}',
        'static uint32_t clock_offset;uint32_t HAL_GetTick(void){return tick+clock_offset;}')
    source = source.replace('void ILI9341_FillScreen(uint16_t c){}',
        'static uint16_t wake_background,expected_ink;static unsigned saver_ink_draws;static uint32_t saver_started;static unsigned animation_draws;static uint64_t rain_coverage;'
        'void ILI9341_FillScreen(uint16_t c){if(ready_count==1 && !saver_started && tick>=10000){assert(c==BLACK);saver_started=tick;}}')
    source = source.replace('void ILI9341_FillScreen(uint16_t c){', 'void ILI9341_FillScreen(uint16_t c){wake_background=c;')
    source = source.replace('    assert(x+w<=320 && y+h<=240);',
        '    assert(x+w<=320 && y+h<=240);if(x==0 && y==0 && w==320 && h==8){wake_background=c;if(ready_count==1 && !saver_started && tick>=10000){assert(c==BLACK);saver_started=tick;}}if(w==3 && (h==16 || h==4 || h==3))++animation_draws;'
        'if(saver_started&&ready_count==1&&w<=3&&h<=16&&c!=BLACK){assert(c==expected_ink||c==((expected_ink&0xf7deU)>>1));++saver_ink_draws;}'
        'if(w==3 && h==16 && c!=BLACK)for(unsigned row=y/40;row<=(y+h-1)/40;++row)'
        'for(unsigned col=x/40;col<=(x+w-1)/40;++col)rain_coverage|=1ULL<<(row*8+col);')
    source = source.replace('{assert(x+w<=320 && y+h<=240);}',
        '{assert(x+w<=320 && y+h<=240);if(w==36 && h==24){++animation_draws;if(c!=BLACK){assert(c==expected_ink);++saver_ink_draws;}}}')
    # Counters are declared before the drawing stubs so they can record real calls.
    run_test(source + extra)

