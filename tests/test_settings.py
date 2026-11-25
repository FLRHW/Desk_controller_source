"""Exercise settings validation, storage upgrade and real touch-menu navigation."""
from test_touch_calibration import fixture, run_test

extra = r'''
typedef struct {uint32_t at;uint16_t x,y;} Event;
static Event events[160];
static unsigned event_count,next_at,errors,menus,script_page;
static bool saw_90,saw_unconfigured;
static bool recover_save;
static void tap(unsigned x,unsigned y){
    assert(event_count<160);events[event_count++]=(Event){next_at,x,y};next_at+=300;
}
static void clear_events(void){event_count=0;next_at=100;errors=menus=script_page=0;saw_90=saw_unconfigured=false;}
static bool scripted_point(uint16_t *x,uint16_t *y){
    for(unsigned i=0;i<event_count;++i)if(tick>=events[i].at && tick<events[i].at+90){
        *x=events[i].x;*y=events[i].y;return true;
    }
    return false;
}
static bool scripted_pressed(void){uint16_t x,y;return scripted_point(&x,&y);}
static void labels(const char *s){
    assert(strcmp(s,"GREY")!=0 && strcmp(s,"WHITE")!=0 && strcmp(s,"YELLOW")!=0 &&
           strcmp(s,"CYAN")!=0 && strcmp(s,"ORANGE")!=0 && strcmp(s,"PINK")!=0 &&
           strcmp(s,"MINT")!=0 && strcmp(s,"BLUE")!=0 && strcmp(s,"GREEN")!=0 &&
           strcmp(s,"VIOLET")!=0 && strcmp(s,"SILVER")!=0 && strcmp(s,"GOLD")!=0);

    if(strncmp(s,"SETTINGS ",9)==0)++menus;
    assert(strcmp(s,"900")!=0 && strcmp(s,"9000")!=0);
    if(strcmp(s,"90")==0)saw_90=true;
    if(strcmp(s,"NOT SET")==0)saw_unconfigured=true;
    if(strcmp(s,"VALUE OUT OF RANGE")==0 || strcmp(s,"VALUE LIMIT REACHED")==0 || strcmp(s,"NEED MIN < MAX")==0 ||
       strstr(s,"OUTSIDE LIMITS") || strcmp(s,"FLASH SAVE FAILED")==0)++errors;
    if(recover_save && strcmp(s,"FLASH SAVE FAILED")==0)fail_after=-1;
}
static void swatch(unsigned index){
    assert(index<12);tap(43+(index%4)*78,62+(index/4)*50);
}
static void key(unsigned index){tap(43+(index%4)*78,95+(index/4)*39);}
static void type_value(const char *text){
    key(7); /* CLR */
    for(unsigned i=0;text[i];++i){
        unsigned k=text[i]=='.'?14:text[i]=='0'?13:
            (unsigned)(text[i]-'1')/3*4+(unsigned)(text[i]-'1')%3;
        key(k);
    }
    key(11); /* OK */
}
static void option(unsigned option){
    /* Test actions use original logical IDs; expect the requested display order. */
    static const unsigned display_index[13]={12,7,4,5,8,9,0,1,2,6,15,13,3};
    option=display_index[option];
    unsigned page=option/2;
    while(script_page!=page){tap(150,217);script_page=(script_page+1)%9;}
    /* Exercise the enlarged lower portion of each row, not just its text. */
    tap(30,34+(option%2)*76+60);
}
static void run_ui(void){
    tick=ready_at=0;step=-1;targets=ready_count=green=save_error=0;
    boot_hold=wrong_check=menu_test=0;goal=2;pressed_seen=0;
    point_override=scripted_point;pressed_override=scripted_pressed;label_override=labels;
    if(setjmp(stop)==0)hmi_main();
    assert(ready_count==2 && menus>0);
    point_override=NULL;pressed_override=NULL;label_override=NULL;
}
static uint32_t record_crc(const uint8_t *p,unsigned length){
    uint32_t crc=~0U;
    for(unsigned i=0;i<length;++i){crc^=p[i];for(unsigned b=0;b<8;++b)crc=(crc>>1)^(0xedb88320U&(0U-(crc&1)));}
    return ~crc;
}
int main(void){
    flash=mmap((void *)0x0800f000,4096,PROT_READ|PROT_WRITE,
        MAP_PRIVATE|MAP_ANONYMOUS|MAP_FIXED,-1,0);
    assert(flash!=MAP_FAILED);flash+=2048;memset(flash,255,2048);
    DeviceSettings s,loaded;Settings_Default(&s);assert(Settings_Error(&s)==NULL);
    assert(s.colour_index==10 && Settings_Colour(10)==0xd6ba);
    s.colour_index=SETTINGS_COLOUR_COUNT;assert(Settings_Error(&s)!=NULL);Settings_Default(&s);
    assert(s.saver_seconds==60 && s.saver_type==0);
    uint32_t value;
    assert(Settings_Parse(SET_SAVER_TIME,"10",&value) && value==10);
    assert(Settings_Parse(SET_SAVER_TIME,"300",&value) && value==300);
    assert(!Settings_Parse(SET_SAVER_TIME,"9",&value));
    assert(!Settings_Parse(SET_SAVER_TIME,"301",&value));
    assert(!Settings_InputAllowed(SET_SAVER_TIME,"3000"));
    s.saver_type=SETTINGS_SAVER_TYPES;assert(Settings_Error(&s)!=NULL);Settings_Default(&s);
    assert(Settings_Parse(SET_RAISE_CURRENT,"0.1",&value) && value==1);
    assert(Settings_Parse(SET_RAISE_CURRENT,"5.0",&value) && value==50);
    assert(!Settings_Parse(SET_RAISE_CURRENT,"0",&value));
    assert(!Settings_Parse(SET_RAISE_CURRENT,"5.1",&value));
    assert(!Settings_Parse(SET_RAISE_CURRENT,"0.09",&value));
    assert(!Settings_Parse(SET_RAISE_CURRENT,"5.00",&value));
    assert(!Settings_Parse(SET_RAISE_CURRENT,".",&value));
    assert(Settings_Parse(SET_MIN,"180",&value) && value==180);
    assert(!Settings_Parse(SET_MAX,"181",&value));
    assert(!Settings_Parse(SET_MIN,"1.5",&value));
    assert(!Settings_Parse(SET_MIN,"-1",&value));
    assert(Settings_Parse(SET_RAISE,"100",&value) && value==100);
    assert(!Settings_Parse(SET_LOWER,"101",&value));
    assert(Settings_InputAllowed(SET_MIN,"90"));
    assert(!Settings_InputAllowed(SET_MIN,"900"));
    assert(!Settings_InputAllowed(SET_MIN,"1800"));
    assert(Settings_InputAllowed(SET_RAISE,"100"));
    assert(!Settings_InputAllowed(SET_RAISE,"1000"));
    assert(Settings_InputAllowed(SET_RAISE_CURRENT,"0."));
    assert(Settings_InputAllowed(SET_RAISE_CURRENT,"5."));
    assert(!Settings_InputAllowed(SET_RAISE_CURRENT,"5.1"));
    assert(!Settings_InputAllowed(SET_RAISE_CURRENT,"0.0"));
    assert(!Settings_InputAllowed(SET_RAISE_CURRENT,"0.11"));
    s.min_cm=s.max_cm;assert(Settings_Error(&s)!=NULL);Settings_Default(&s);
    s.max_cm=100;assert(strcmp(Settings_Error(&s),"M3 OUTSIDE LIMITS")==0);
    s.max_cm=180;s.min_cm=71;assert(strcmp(Settings_Error(&s),"M1 OUTSIDE LIMITS")==0);
    Settings_Default(&s);

    assert(Settings_Parse(SET_LOWER_CURRENT,"3.7",&value) && value==37);
    assert(Settings_Parse(SET_ENCODER_SCALE,"40",&value) && value==4000);
    assert(Settings_Parse(SET_ENCODER_SCALE,"20.00",&value) && value==2000);
    assert(Settings_Parse(SET_ENCODER_SCALE,"0.25",&value) && value==25);
    assert(Settings_Parse(SET_ENCODER_SCALE,"0.10",&value) && value==10);
    assert(Settings_Parse(SET_ENCODER_SCALE,"1000.00",&value) && value==100000);
    assert(Settings_Parse(SET_ENCODER_SCALE,"1000.01",&value) && value==100001);
    assert(Settings_Parse(SET_ENCODER_SCALE,"1000000.00",&value) && value==100000000);
    assert(!Settings_Parse(SET_ENCODER_SCALE,"1000000.01",&value));
    assert(!Settings_Parse(SET_ENCODER_SCALE,"0.09",&value));
    assert(!Settings_Parse(SET_ENCODER_SCALE,"1.001",&value));
    assert(!Settings_Parse(SET_ENCODER_SCALE,"999999999999999999999",&value));
    assert(Settings_InputAllowed(SET_ENCODER_SCALE,"0.0"));
    assert(Settings_InputAllowed(SET_ENCODER_SCALE,"0.1"));
    assert(Settings_InputAllowed(SET_ENCODER_SCALE,"1000.0"));
    assert(!Settings_InputAllowed(SET_ENCODER_SCALE,"0.09"));
    assert(Settings_InputAllowed(SET_ENCODER_SCALE,"1000.01"));
    assert(Settings_InputAllowed(SET_ENCODER_SCALE,"1000000.0"));
    assert(!Settings_InputAllowed(SET_ENCODER_SCALE,"1000000.01"));
    assert(!Settings_InputAllowed(SET_ENCODER_SCALE,"1000001"));
    char formatted[SETTINGS_TEXT_CAPACITY];Settings_Format(SET_ENCODER_SCALE,100000,formatted);
    assert(strcmp(formatted,"1000.00")==0);
    Settings_Format(SET_ENCODER_SCALE,25,formatted);assert(strcmp(formatted,"0.25")==0);

    Settings_Format(SET_ENCODER_SCALE,100000000,formatted);assert(strcmp(formatted,"1000000.00")==0);
    assert(!s.counts_configured);
    assert(Settings_Set(&s,SET_ENCODER_SCALE,2100000) && s.counts_configured);
    Settings_Default(&s);

    uint16_t raw[3][2];TouchCalibration cal,check;
    for(unsigned i=0;i<3;++i)raw_for(0,target[i][0],target[i][1],raw[i]);
    assert(TouchCal_Build(&cal,raw,target));
    /* Construct a record from the previous firmware, without using its new writer. */
    uint8_t legacy[64]={0};
    uint32_t magic=0x5443414c,version=1,width=320,height=240,orientation=0x28;
    uint64_t commit=0x43414c4942524154ULL;
    memcpy(legacy,&magic,4);memcpy(legacy+4,&version,4);memcpy(legacy+8,&cal,24);
    memcpy(legacy+32,&width,4);memcpy(legacy+36,&height,4);memcpy(legacy+40,&orientation,4);
    uint32_t crc=record_crc(legacy,48);memcpy(legacy+48,&crc,4);memcpy(legacy+56,&commit,8);
    memcpy(flash,legacy,64);assert(TouchCal_Load(&check));
    assert(!TouchCal_LoadSettings(&loaded) && Settings_Error(&loaded)==NULL);
    assert(TouchCal_SaveSettings(&cal,&s));assert(memcmp(flash,legacy,64)==0);
    assert(TouchCal_Load(&check) && memcmp(&cal,&check,sizeof cal)==0);

    /* Independent version-1 journal record: retain every old field on upgrade. */
    uint8_t v1[128]={0};magic=0x4445534b;
    memcpy(v1,&magic,4);memcpy(v1+4,&version,4);memcpy(v1+8,&width,4);
    memcpy(v1+12,&height,4);memcpy(v1+16,&orientation,4);memcpy(v1+24,&cal,24);
    uint16_t old_values[6]={23,10,170,75,105,125};
    memcpy(v1+48,old_values,sizeof old_values);v1[60]=31;v1[61]=62;
    crc=record_crc(v1,112);memcpy(v1+112,&crc,4);memcpy(v1+120,&commit,8);
    memcpy(flash+256,v1,128);
    assert(TouchCal_LoadSettings(&loaded));
    assert(loaded.raise_current_da==23 && loaded.lower_current_da==23 && loaded.counts_per_cm_centi==100);
    assert(loaded.min_cm==10 && loaded.max_cm==170 && loaded.memory_cm[2]==125 &&
           loaded.lower_pct==31 && loaded.raise_pct==62);
    assert(TouchCal_Load(&check) && memcmp(&cal,&check,sizeof cal)==0);
    /* Interrupted v5 save continues to read the migrated v1 slot. */
    fail_after=3;assert(!TouchCal_SaveSettings(&cal,&s));fail_after=-1;
    assert(TouchCal_LoadSettings(&loaded) && loaded.raise_current_da==23);
    assert(TouchCal_SaveSettings(&cal,&loaded));
    assert(TouchCal_LoadSettings(&loaded) && loaded.lower_current_da==23);
    assert(TouchCal_SaveSettings(&cal,&s));

    /* Version 2 keeps directional currents; old rev/cm must not become counts/cm.
       Non-zero old padding must not be mistaken for the new field. */
    uint8_t v2[128];memcpy(v2,v1,128);version=2;memcpy(v2+4,&version,4);
    DeviceSettings previous=s;previous.raise_current_da=19;previous.lower_current_da=28;
    previous.counts_per_cm_centi=12345;memcpy(v2+48,&previous,20);memset(v2+68,0xa5,44);
    crc=record_crc(v2,112);memcpy(v2+112,&crc,4);
    memset(flash+128,255,1920);memcpy(flash+128,v2,128);
    assert(TouchCal_LoadSettings(&loaded) && loaded.colour_index==10 &&
           loaded.raise_current_da==19 && loaded.lower_current_da==28 && loaded.counts_per_cm_centi==100 && !loaded.counts_configured);
    assert(TouchCal_Load(&check) && memcmp(&cal,&check,sizeof cal)==0);
    assert(TouchCal_SaveSettings(&cal,&s));

    /* Version 3 retains accent and direction limits, but invalidates the old units. */
    uint8_t v3[128];memcpy(v3,v2,128);version=3;memcpy(v3+4,&version,4);
    previous.colour_index=6;memcpy(v3+48,&previous,24);memset(v3+72,0xa5,40);
    crc=record_crc(v3,112);memcpy(v3+112,&crc,4);
    memset(flash+128,255,1920);memcpy(flash+128,v3,128);
    assert(TouchCal_LoadSettings(&loaded) && loaded.colour_index==4 &&
           loaded.saver_seconds==60 && loaded.saver_type==0 && loaded.counts_per_cm_centi==100 && !loaded.counts_configured);
    assert(TouchCal_SaveSettings(&cal,&s));

    /* Version 4 retains screensaver values and all other settings, never the
       old rotation scale or the former reserved byte as a configured flag. */
    uint8_t v4[128];memcpy(v4,v3,128);version=4;memcpy(v4+4,&version,4);
    previous.saver_seconds=37;previous.saver_type=2;previous.counts_configured=0xa5;
    memcpy(v4+48,&previous,28);memset(v4+76,0xa5,36);
    crc=record_crc(v4,112);memcpy(v4+112,&crc,4);
    memset(flash+128,255,1920);memcpy(flash+128,v4,128);
    assert(TouchCal_LoadSettings(&loaded) && loaded.colour_index==4 &&
           loaded.raise_current_da==19 && loaded.lower_current_da==28 &&
           loaded.saver_seconds==37 && loaded.saver_type==2 && !loaded.counts_configured);
    assert(loaded.counts_per_cm_centi==100 && TouchCal_Load(&check) && memcmp(&cal,&check,sizeof cal)==0);
    assert(TouchCal_SaveSettings(&cal,&s));

    /* Version 5 has valid counts/cm, but arbitrary padding in the theme bytes. */
    uint8_t v5[128];memcpy(v5,v4,128);version=5;memcpy(v5+4,&version,4);
    previous.counts_per_cm_centi=2100000;previous.counts_configured=1;
    memcpy(v5+48,&previous,28);memset(v5+76,0xa5,36);
    crc=record_crc(v5,112);memcpy(v5+112,&crc,4);
    memset(flash+128,255,1920);memcpy(flash+128,v5,128);
    assert(TouchCal_LoadSettings(&loaded) && loaded.colour_index==4 && loaded.text_colour_index==4 &&
           loaded.highlight_colour_index==4 && loaded.value_colour_index==4 && !loaded.light_mode &&
           loaded.counts_per_cm_centi==2100000 && loaded.counts_configured && loaded.saver_seconds==37);
    assert(TouchCal_SaveSettings(&cal,&s));

    /* Version 6 migrates the old near-duplicate colours, keeps all other
       fields and treats the former reserved byte as dark mode. */
    uint8_t v6[128];memcpy(v6,v5,128);version=6;memcpy(v6+4,&version,4);
    previous.colour_index=10;previous.text_colour_index=6;
    previous.highlight_colour_index=11;previous.value_colour_index=14;previous.light_mode=0;
    memcpy(v6+48,&previous,32);crc=record_crc(v6,112);memcpy(v6+112,&crc,4);
    memset(flash+128,255,1920);memcpy(flash+128,v6,128);
    assert(TouchCal_LoadSettings(&loaded) && loaded.colour_index==10 && loaded.text_colour_index==4 &&
           loaded.highlight_colour_index==3 && loaded.value_colour_index==4 && !loaded.light_mode &&
           loaded.counts_per_cm_centi==2100000 && loaded.counts_configured && loaded.saver_seconds==37);
    assert(TouchCal_Load(&check) && memcmp(&cal,&check,sizeof cal)==0);
    assert(TouchCal_SaveSettings(&cal,&s));

    /* Version 7 keeps the light-mode bit and maps removed colours safely. */
    uint8_t v7[128];memcpy(v7,v6,128);version=7;memcpy(v7+4,&version,4);
    previous.colour_index=12;previous.text_colour_index=13;
    previous.highlight_colour_index=14;previous.value_colour_index=6;previous.light_mode=1;
    memcpy(v7+48,&previous,32);crc=record_crc(v7,112);memcpy(v7+112,&crc,4);
    memset(flash+128,255,1920);memcpy(flash+128,v7,128);
    assert(TouchCal_LoadSettings(&loaded) && loaded.colour_index==1 && loaded.text_colour_index==0 &&
           loaded.highlight_colour_index==1 && loaded.value_colour_index==5 && loaded.light_mode &&
           loaded.counts_per_cm_centi==2100000 && loaded.counts_configured && loaded.saver_seconds==37);
    assert(TouchCal_Load(&check) && memcmp(&cal,&check,sizeof cal)==0);
    assert(TouchCal_SaveSettings(&cal,&s));

    /* Independently construct every version-8 ID and verify it maps to the
       same physical colour in version 9, for every role and both modes. */
    static const uint8_t old_to_screen[12]={10,11,3,5,2,0,9,6,4,7,8,1};
    for(unsigned mode=0;mode<2;++mode)for(unsigned index=0;index<12;++index){
        uint8_t v8[128];memcpy(v8,v7,128);version=8;memcpy(v8+4,&version,4);
        previous.colour_index=index;previous.text_colour_index=index;
        previous.highlight_colour_index=index;previous.value_colour_index=index;previous.light_mode=mode;
        memcpy(v8+48,&previous,32);crc=record_crc(v8,112);memcpy(v8+112,&crc,4);
        memset(flash+128,255,1920);memcpy(flash+128,v8,128);
        assert(TouchCal_LoadSettings(&loaded) && loaded.light_mode==mode);
        for(unsigned role=0;role<THEME_ROLES;++role)
            assert(Settings_ThemeIndex(&loaded,(ThemeRole)role)==old_to_screen[index]);
        assert(loaded.counts_per_cm_centi==2100000 && loaded.counts_configured && loaded.saver_seconds==37);
        assert(TouchCal_Load(&check) && memcmp(&cal,&check,sizeof cal)==0);
        assert(TouchCal_SaveSettings(&cal,&loaded));
        assert(TouchCal_LoadSettings(&loaded) && loaded.colour_index==old_to_screen[index]);
    }
    assert(TouchCal_SaveSettings(&cal,&s));

    /* Version 9 contains arbitrary padding where independent flips now live. */
    uint8_t v9[128];memcpy(v9,v7,128);version=9;memcpy(v9+4,&version,4);
    previous.colour_index=10;previous.text_colour_index=11;previous.highlight_colour_index=4;previous.value_colour_index=4;
    previous.light_mode=1;memcpy(v9+48,&previous,32);memset(v9+80,0xa5,32);
    crc=record_crc(v9,112);memcpy(v9+112,&crc,4);memset(flash+128,255,1920);memcpy(flash+128,v9,128);
    assert(TouchCal_LoadSettings(&loaded)&&loaded.light_mode&&!loaded.motor_reversed&&!loaded.encoder_reversed&&
           !loaded.direction_reserved[0]&&!loaded.direction_reserved[1]&&loaded.counts_configured&&loaded.counts_per_cm_centi==2100000);
    assert(TouchCal_SaveSettings(&cal,&s));
    loaded=s;loaded.motor_reversed=2;assert(Settings_Error(&loaded));loaded=s;
    loaded.encoder_reversed=2;assert(Settings_Error(&loaded));

    /* Version 10 has arbitrary padding where saved-height metadata now lives. */
    uint8_t v10[128];memcpy(v10,v9,128);version=10;memcpy(v10+4,&version,4);
    previous.motor_reversed=1;previous.encoder_reversed=1;
    previous.direction_reserved[0]=previous.direction_reserved[1]=0;
    memcpy(v10+48,&previous,36);memset(v10+84,0xa5,28);
    crc=record_crc(v10,112);memcpy(v10+112,&crc,4);memset(flash+128,255,1920);memcpy(flash+128,v10,128);
    assert(TouchCal_LoadSettings(&loaded)&&loaded.motor_reversed&&loaded.encoder_reversed&&
           !loaded.height_saved&&!loaded.height_dirty&&!loaded.saved_height_centi_cm&&
           !loaded.height_reserved[0]&&!loaded.height_reserved[1]);
    assert(TouchCal_SaveSettings(&cal,&s));
    loaded=s;loaded.height_saved=2;assert(Settings_Error(&loaded));
    loaded=s;loaded.height_dirty=2;assert(Settings_Error(&loaded));
    loaded=s;loaded.height_reserved[1]=1;assert(Settings_Error(&loaded));
    loaded=s;loaded.saved_height_centi_cm=36001;assert(Settings_Error(&loaded));

    /* Version 11's unused bytes must never become an enabled deceleration. */
    uint8_t v11[128];memcpy(v11,v10,128);version=11;memcpy(v11+4,&version,4);
    previous.height_saved=1;previous.height_dirty=0;previous.saved_height_centi_cm=9000;
    previous.height_reserved[0]=previous.height_reserved[1]=0;
    memcpy(v11+48,&previous,44);memset(v11+92,0xa5,20);
    crc=record_crc(v11,112);memcpy(v11+112,&crc,4);memset(flash+128,255,1920);memcpy(flash+128,v11,128);
    assert(TouchCal_LoadSettings(&loaded)&&loaded.height_saved&&!loaded.height_dirty&&
           loaded.saved_height_centi_cm==9000&&loaded.motor_reversed&&loaded.encoder_reversed&&
           !loaded.decel_distance_mm&&!loaded.decel_reserved);
    assert(TouchCal_SaveSettings(&cal,&s));

    /* Version 12 retains its deceleration and height, with the new floor off. */
    uint8_t v12[128];memcpy(v12,v11,128);version=12;memcpy(v12+4,&version,4);
    previous.decel_distance_mm=50;previous.min_pwm_pct=0;previous.decel_reserved=0;
    memcpy(v12+48,&previous,48);memset(v12+96,0xa5,16);
    crc=record_crc(v12,112);memcpy(v12+112,&crc,4);memset(flash+128,255,1920);memcpy(flash+128,v12,128);
    assert(TouchCal_LoadSettings(&loaded)&&loaded.height_saved&&loaded.saved_height_centi_cm==9000&&
           loaded.motor_reversed&&loaded.encoder_reversed&&loaded.decel_distance_mm==50&&!loaded.min_pwm_pct);
    assert(TouchCal_SaveSettings(&cal,&s));

    /* Select a palette colour, confirm into the draft, save, and reboot. */
    clear_events();tap(20,20);option(11);tap(30,64);swatch(11);tap(260,217);tap(260,217);tap(260,217);run_ui();
    assert(errors==0 && palette_colour==Settings_Colour(11) && ready_colour==Settings_Colour(11));
    assert(TouchCal_LoadSettings(&loaded) && loaded.colour_index==11);
    /* BACK discards a palette preview; menu CANCEL discards a confirmed draft. */
    unsigned writes_before=programs;
    clear_events();tap(20,20);option(11);tap(30,64);swatch(3);tap(40,217);tap(40,217);tap(40,217);run_ui();
    assert(palette_colour==Settings_Colour(3) && ready_colour==Settings_Colour(11));
    assert(TouchCal_LoadSettings(&loaded) && loaded.colour_index==11 && programs==writes_before);
    clear_events();tap(20,20);option(11);tap(30,64);swatch(3);tap(260,217);tap(260,217);tap(40,217);run_ui();
    assert(ready_colour==Settings_Colour(11) && TouchCal_LoadSettings(&loaded) && loaded.colour_index==11);
    /* Horizontal/vertical gutters do not change the selected screen index. */
    clear_events();tap(20,20);option(11);tap(30,64);swatch(6);tap(82,62);tap(43,86);tap(260,217);tap(260,217);tap(260,217);run_ui();
    assert(errors==0 && ready_colour==Settings_Colour(6) &&
           TouchCal_LoadSettings(&loaded) && loaded.colour_index==6);

    /* All roles persist independently; all palette colours are on one screen. */
    clear_events();tap(20,20);option(11);
    tap(30,140);swatch(3);tap(260,217); /* TEXT yellow. */
    tap(160,217);tap(30,64); /* Theme page 2, HIGHLIGHTS. */
    swatch(7);tap(260,217); /* HIGHLIGHTS violet. */
    tap(30,140);swatch(8);tap(260,217); /* VALUES black (adaptive neutral ink). */
    tap(260,217);tap(260,217);run_ui();
    assert(TouchCal_LoadSettings(&loaded) && loaded.colour_index==6 && loaded.text_colour_index==3 &&
           loaded.highlight_colour_index==7 && loaded.value_colour_index==8);
    assert(ready_colour==Settings_Colour(6) && text_colour==Settings_Colour(3) &&
           value_colour==Settings_ThemeColour(&loaded,THEME_VALUES));
    clear_events();tap(20,20);tap(40,217);run_ui();
    assert(custom_highlights>0);
    /* Whole-theme BACK rolls back accepted role edits without writing flash. */
    writes_before=programs;
    clear_events();tap(20,20);option(11);tap(30,140);swatch(11);tap(260,217);
    tap(40,217);tap(260,217);run_ui();
    assert(TouchCal_LoadSettings(&loaded) && loaded.text_colour_index==3);
    /* Restore defaults for the numeric alignment checks below. */
    assert(Settings_SetTheme(&loaded,THEME_TEXT,11));
    assert(Settings_SetTheme(&loaded,THEME_HIGHLIGHT,4));
    assert(Settings_SetTheme(&loaded,THEME_VALUES,4));
    assert(!Settings_SetTheme(&loaded,THEME_ROLES,10));
    assert(!Settings_SetTheme(&loaded,THEME_TEXT,SETTINGS_COLOUR_COUNT));
    assert(TouchCal_SaveSettings(&cal,&loaded));

    /* All twelve swatches are selectable directly, with no palette NEXT or names. */
    assert(SETTINGS_COLOUR_COUNT==12 && Settings_Colour(1)==0xf802);
    for(unsigned i=0;i<SETTINGS_COLOUR_COUNT;++i){
        clear_events();tap(20,20);option(11);tap(30,64);
        swatch(i);
        tap(260,217);tap(260,217);tap(260,217);run_ui();
        assert(TouchCal_LoadSettings(&loaded) && loaded.colour_index==i &&
               ready_colour==Settings_ThemeColour(&loaded,THEME_BOXES) && loaded.text_colour_index==11 &&
               loaded.highlight_colour_index==4 && loaded.value_colour_index==4);
    }

    /* The source array and physical swatch positions use the same sequence. */
    static const uint16_t expected_swatches[12]={
        0xf816,0xf802,0xfd40,0xffe0,0x07e0,0x07ff,0x001f,0xc81b,0x0000,0x8410,0xd6ba,0xffff
    };
    for(unsigned i=0;i<12;++i)assert(Settings_Colour(i)==expected_swatches[i]);
    /* Light-mode preview/BACK and menu Cancel never persist the mode. */
    writes_before=programs;
    clear_events();tap(20,20);option(11);tap(160,217);tap(160,217);tap(30,64);
    tap(40,217);tap(40,217);run_ui();
    assert(white_screens>0 && ready_background==BLACK && programs==writes_before &&
           TouchCal_LoadSettings(&loaded) && !loaded.light_mode);
    clear_events();tap(20,20);option(11);tap(160,217);tap(160,217);tap(30,64);
    tap(260,217);tap(40,217);run_ui();
    assert(ready_background==BLACK && programs==writes_before && TouchCal_LoadSettings(&loaded) && !loaded.light_mode);
    /* Save and reboot use white backgrounds, exact swatch colours and independent roles. */
    clear_events();tap(20,20);option(11);tap(160,217);tap(160,217);tap(30,64);
    tap(260,217);tap(260,217);run_ui();
    assert(TouchCal_LoadSettings(&loaded) && loaded.light_mode && ready_background==WHITE &&
           text_colour==BLACK && ready_colour==Settings_ThemeColour(&loaded,THEME_BOXES) &&
           value_colour==Settings_ThemeColour(&loaded,THEME_VALUES));
    /* Black remains black ink in light mode; dark mode adapts it to white. */
    clear_events();tap(20,20);option(11);tap(30,64);swatch(8);tap(260,217);
    tap(260,217);tap(260,217);run_ui();
    assert(TouchCal_LoadSettings(&loaded) && loaded.light_mode && loaded.colour_index==8 &&
           ready_background==WHITE && ready_colour==BLACK);
    clear_events();tap(20,20);option(11);tap(160,217);tap(160,217);tap(30,64);
    tap(260,217);tap(260,217);run_ui();
    assert(TouchCal_LoadSettings(&loaded) && !loaded.light_mode && loaded.colour_index==8 &&
           ready_background==BLACK && ready_colour==WHITE);
    loaded.light_mode=2;assert(Settings_Error(&loaded)!=NULL);loaded.light_mode=0;
    loaded.colour_index=10;assert(TouchCal_SaveSettings(&cal,&loaded));

    /* Every role must render the selected full-strength RGB565 swatch in
       both modes; compare actual HMI output against independent constants. */
    static const uint16_t expected_ink[2][12]={
        {0xf816,0xf802,0xfd40,0xffe0,0x07e0,0x07ff,0x001f,0xc81b,0xffff,0x8410,0xd6ba,0xffff},
        {0xf816,0xf802,0xfd40,0xffe0,0x07e0,0x07ff,0x001f,0xc81b,0x0000,0x8410,0xd6ba,0x0000}
    };
    DeviceSettings theme_before=loaded;
    for(unsigned mode=0;mode<2;++mode){
        loaded=theme_before;loaded.light_mode=mode;assert(TouchCal_SaveSettings(&cal,&loaded));
        for(unsigned role=0;role<THEME_ROLES;++role)for(unsigned index=0;index<12;++index){
            clear_events();tap(20,20);option(11);
            if(role>=2)tap(160,217);
            tap(30,64+(role%2)*76);swatch(index);tap(260,217);tap(260,217);tap(260,217);
            tap(30,180); /* Observe a real pressed M1 border after returning. */
            run_ui();
            assert(TouchCal_LoadSettings(&loaded) && loaded.light_mode==mode &&
                   Settings_ThemeIndex(&loaded,(ThemeRole)role)==index);
            assert(ready_background==(mode?WHITE:BLACK));
            assert(ready_colour==expected_ink[mode][loaded.colour_index]);
            assert(text_colour==expected_ink[mode][loaded.text_colour_index]);
            assert(value_colour==expected_ink[mode][loaded.value_colour_index]);
            assert(pressed_seen && pressed_colour==expected_ink[mode][loaded.highlight_colour_index]);
        }
    }
    loaded=theme_before;assert(TouchCal_SaveSettings(&cal,&loaded));

    /* Tap gear, edit current to 5.0 A, Save, and reload from flash. */
    clear_events();tap(20,20);tap(30,103);option(1);type_value("5.0");tap(107,217);tap(260,239);run_ui();
    assert(errors==0 && TouchCal_LoadSettings(&loaded) && loaded.raise_current_da==50);
    assert(TouchCal_Load(&check) && memcmp(&cal,&check,sizeof cal)==0);

    /* Impossible fractional digits are ignored before OK can be pressed. */
    clear_events();tap(20,20);option(1);type_value("5.1");tap(260,217);run_ui();
    assert(errors>0 && TouchCal_LoadSettings(&loaded) && loaded.raise_current_da==50);
    clear_events();tap(20,20);option(1);type_value("0.01");tap(260,217);run_ui();
    assert(errors>0 && TouchCal_LoadSettings(&loaded) && loaded.raise_current_da==1);

    /* Accepting a field then cancelling the menu keeps an unset scale unset. */
    clear_events();tap(20,20);option(10);type_value("21000.00");tap(40,217);run_ui();
    assert(errors==0 && saw_unconfigured && TouchCal_LoadSettings(&loaded) && !loaded.counts_configured);

    /* Both directions and the full-width fixed-point encoder scale edit independently. */
    clear_events();tap(20,20);option(9);type_value("3.7");option(10);type_value("1000000.00");
    tap(260,217);run_ui();
    assert(errors==0 && TouchCal_LoadSettings(&loaded) && loaded.lower_current_da==37 &&
           loaded.raise_current_da==1 && loaded.counts_per_cm_centi==100000000 && loaded.counts_configured);
    /* The widest value and impossible extra digits use the real editor. */
    clear_events();tap(20,20);option(10);type_value("1000000.01");tap(260,217);run_ui();
    assert(errors>0 && TouchCal_LoadSettings(&loaded) && loaded.counts_per_cm_centi==100000000);
    clear_events();tap(20,20);option(10);type_value("0.25");tap(260,217);run_ui();
    assert(errors==0 && TouchCal_LoadSettings(&loaded) && loaded.counts_per_cm_centi==25);
    clear_events();tap(20,20);option(10);type_value("0.10");tap(40,217);run_ui();
    assert(errors==0 && TouchCal_LoadSettings(&loaded) && loaded.counts_per_cm_centi==25);

    /* Reject equal limits and discard the whole draft with Cancel. */
    clear_events();tap(20,20);option(2);type_value("180");tap(260,217);tap(40,217);run_ui();
    assert(errors>0 && TouchCal_LoadSettings(&loaded) && loaded.min_cm==0);
    clear_events();tap(20,20);option(3);type_value("60");tap(260,217);tap(40,217);run_ui();
    assert(errors>0 && TouchCal_LoadSettings(&loaded) && loaded.max_cm==180);

    /* Visit every option, then wrap NEXT from the last page to the first. */
    clear_events();tap(20,20);option(4);type_value("25");
    option(5);type_value("75");option(6);type_value("80");
    option(7);type_value("110");option(8);type_value("140");option(1);key(12);tap(260,217);run_ui();
    assert(errors==0 && TouchCal_LoadSettings(&loaded));
    assert(loaded.lower_pct==25 && loaded.raise_pct==75 && loaded.memory_cm[0]==80 &&
           loaded.memory_cm[1]==110 && loaded.memory_cm[2]==140);

    clear_events();tap(20,20);option(2);type_value("50");option(3);type_value("150");
    tap(260,217);run_ui();
    assert(errors==0 && TouchCal_LoadSettings(&loaded) && loaded.min_cm==50 && loaded.max_cm==150);
    clear_events();tap(20,20);option(6);type_value("49");tap(260,217);tap(40,217);run_ui();
    assert(errors>0 && TouchCal_LoadSettings(&loaded) && loaded.memory_cm[0]==80);

    /* Extra height digits never enter the displayed value; Cancel preserves data. */
    clear_events();tap(20,20);option(2);type_value("9000");tap(40,217);run_ui();
    assert(saw_90 && errors>=2 && TouchCal_LoadSettings(&loaded) && loaded.min_cm==50);

    /* Screensaver submenu: timeout keypad and four large type choices. */
    clear_events();tap(20,20);option(12);tap(30,94);type_value("10");
    tap(30,170);tap(230,141);tap(260,217);tap(260,217);tap(260,217);run_ui();
    assert(errors==0 && TouchCal_LoadSettings(&loaded) && loaded.saver_seconds==10 && loaded.saver_type==3);
    clear_events();tap(20,20);option(12);tap(30,94);type_value("300");
    tap(40,217);tap(260,217);run_ui();
    assert(TouchCal_LoadSettings(&loaded) && loaded.saver_seconds==10);
    /* Sleep inside a numeric editor preserves the partial input. The wake key
       must not append a digit. A subsequent zero turns the pending 2 into 20. */
    clear_events();tap(20,20);option(12);tap(30,94);key(7);key(1);
    next_at+=11000;key(10);key(13);key(11);tap(260,217);tap(260,217);run_ui();
    assert(errors==0 && TouchCal_LoadSettings(&loaded) && loaded.saver_seconds==20);
    /* Sleep on the menu itself preserves an edited height until Save. */
    clear_events();tap(20,20);option(2);type_value("60");next_at+=21000;
    tap(20,20);tap(260,217);run_ui();
    assert(errors==0 && menus>1 && TouchCal_LoadSettings(&loaded) && loaded.min_cm==60);
    loaded.min_cm=50;assert(TouchCal_SaveSettings(&cal,&loaded));

    /* A failed Save keeps the editor draft so a second Save can succeed. */
    clear_events();tap(20,20);option(1);type_value("4.2");tap(260,217);tap(260,217);
    recover_save=true;fail_after=3;run_ui();recover_save=false;
    assert(errors>0 && locked && TouchCal_LoadSettings(&loaded) && loaded.raise_current_da==42);

    /* Back cancels a field; Cancel does not write a configuration record. */
    DeviceSettings before=loaded;unsigned old_erases=erases;
    clear_events();tap(20,20);option(1);key(7);key(4);key(12);tap(40,217);run_ui();
    assert(TouchCal_LoadSettings(&loaded) && memcmp(&before,&loaded,sizeof loaded)==0 && erases==old_erases);

    /* Calibration is now a menu option; it preserves saved settings. */
    clear_events();tap(20,20);option(0);next_at=4000;tap(40,217);run_ui();
    assert(targets==5 && TouchCal_LoadSettings(&loaded) && memcmp(&before,&loaded,sizeof loaded)==0);

    /* An interrupted append keeps the prior record/calibration, and can be retried. */
    /* Reserve room for an append independently of earlier migration loops. */
    memset(flash+128,255,1920);assert(TouchCal_SaveSettings(&cal,&loaded));
    s=loaded;s.lower_pct=40;fail_after=3;
    assert(!TouchCal_SaveSettings(&cal,&s) && locked);
    assert(TouchCal_LoadSettings(&loaded) && loaded.lower_pct==25);
    fail_after=-1;assert(TouchCal_SaveSettings(&cal,&s));
    for(unsigned i=0;i<40;++i){s.raise_pct=(uint8_t)i;assert(TouchCal_SaveSettings(&cal,&s));}
    assert(erases>old_erases && TouchCal_LoadSettings(&loaded) && loaded.raise_pct==39);
    assert(TouchCal_Load(&check) && memcmp(&cal,&check,sizeof cal)==0);
    puts("PASS: settings ranges, legacy migration, menu/keypad navigation, save/cancel, calibration preservation and journal rollover");
}
'''

if __name__ == '__main__':
    source = fixture.replace('int main(void){', 'int calibration_suite_main(void){')
    source = source.replace('void ILI9341_FillScreen(uint16_t c){}',
        'static uint16_t screen_background,ready_background;static unsigned white_screens;\n'
        'void ILI9341_FillScreen(uint16_t c){screen_background=c;if(c==WHITE)++white_screens;}')
    source = source.replace('void ILI9341_DrawRect(', 'static uint16_t ready_colour, palette_colour, text_colour, value_colour, normal_box;\nvoid ILI9341_DrawRect(')
    source = source.replace(
        '{assert(x+w<=320 && y+h<=240);}',
        '{assert(x+w<=320 && y+h<=240);if(w==312)assert(h>=58);if(w==100)assert(h>=40);if(w==66 && h==74)ready_colour=c;if(w==70 && h==44 && t==1)palette_colour=c;if(w==312 || (w==70 && h==44 && t==1))normal_box=c;if(w==100 && x==216)assert(c==normal_box);}')
    source = source.replace('    assert(x+strlen(s)*11<=320 && y+23<=240);', '    assert(x+strlen(s)*11<=320 && y+23<=240);if(x==68 && y==80){value_colour=c;ready_background=b;assert(b==screen_background);}')
    source = source.replace('void ILI9341_FillRect(', 'static unsigned custom_highlights,pressed_seen;static uint16_t pressed_colour;\nvoid ILI9341_FillRect(')
    source = source.replace('if(step<0 && ready_count && c==GREEN)++green;', 'if(step<0 && ready_count && c==GREEN)++green;\n    if(c==Settings_Colour(7))++custom_highlights;\n    if(w==66 && h==3 && x==10 && y==154 && ready_count>=2 && Touch_IsPressed()){pressed_colour=c;++pressed_seen;}')
    source = source.replace(
        '    assert(x+strlen(s)*11<=320 && y+23<=240);',
        '    assert(x+strlen(s)*11<=320 && y+23<=240);'
        'assert(b==screen_background);if(strcmp(s,"LIFT")==0)text_colour=c;'
        'if(c==GREEN && (y==54 || y==130) && x!=14 && x!=243 && strcmp(s,"DARK") && strcmp(s,"LIGHT"))assert(x+strlen(s)*11==232);'
        'if((strcmp(s,"cnt/cm")==0 || strcmp(s,"cm")==0 || strcmp(s,"A")==0 || strcmp(s,"%")==0) && (y==54 || y==130))'
        'assert(x==243 && x-232==11 && x+strlen(s)*11<=309);'
        'if(strcmp(s,"1000000.00")==0){if(y==27)assert(x==8 && x+strlen(s)*11+11<=132);else assert(x==122 && y==130 && c==GREEN);}'
        'if(strcmp(s,"ENC SCALE")==0)assert(x==14 && y==130);')
    run_test(source + extra)

