"""Exercise settings validation, storage upgrade and real touch-menu navigation."""
from test_touch_calibration import fixture, run_test

extra = r'''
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

    assert(!s.sound_muted);s.sound_muted=2;assert(Settings_Error(&s));s.sound_muted=1;
    uint16_t sound_raw[3][2];TouchCalibration sound_cal;
    for(unsigned i=0;i<3;++i)raw_for(0,target[i][0],target[i][1],sound_raw[i]);
    assert(TouchCal_Build(&sound_cal,sound_raw,target));
    assert(TouchCal_SaveSettings(&sound_cal,&s)&&TouchCal_LoadSettings(&loaded)&&loaded.sound_muted);
    /* Same 144-byte record layout: v18's former reserved byte upgrades to ON. */
    uint32_t v18=18;memcpy(flash+128+4,&v18,4);
    uint32_t sound_crc=record_crc(flash+128,128);memcpy(flash+128+128,&sound_crc,4);
    uint64_t sound_commit=0x43414c4942524154ULL;memcpy(flash+128+136,&sound_commit,8);
    assert(TouchCal_LoadSettings(&loaded)&&!loaded.sound_muted);
    memset(flash,255,2048);Settings_Default(&s);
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
    assert(!Settings_Parse(SET_RAISE_CURRENT,"8.1",&value));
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
    assert(!Settings_InputAllowed(SET_RAISE_CURRENT,"8.1"));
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
           !loaded.limits_swapped&&!loaded.limits_nc&&loaded.counts_configured&&loaded.counts_per_cm_centi==2100000);
    assert(TouchCal_SaveSettings(&cal,&s));
    loaded=s;loaded.motor_reversed=2;assert(Settings_Error(&loaded));loaded=s;
    loaded.encoder_reversed=2;assert(Settings_Error(&loaded));

    /* Version 10 has arbitrary padding where saved-height metadata now lives. */
    uint8_t v10[128];memcpy(v10,v9,128);version=10;memcpy(v10+4,&version,4);
    previous.motor_reversed=1;previous.encoder_reversed=1;
    previous.limits_swapped=previous.limits_nc=0;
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
           !loaded.decel_distance_mm&&!loaded.sound_muted);
    assert(TouchCal_SaveSettings(&cal,&s));

    /* Version 12 retains its deceleration and height, with the new floor off. */
    uint8_t v12[128];memcpy(v12,v11,128);version=12;memcpy(v12+4,&version,4);
    previous.decel_distance_mm=50;previous.min_pwm_pct=0;previous.sound_muted=0;
    memcpy(v12+48,&previous,48);memset(v12+96,0xa5,16);
    crc=record_crc(v12,112);memcpy(v12+112,&crc,4);memset(flash+128,255,1920);memcpy(flash+128,v12,128);
    assert(TouchCal_LoadSettings(&loaded)&&loaded.height_saved&&loaded.saved_height_centi_cm==9000&&
           loaded.motor_reversed&&loaded.encoder_reversed&&loaded.decel_distance_mm==50&&!loaded.min_pwm_pct);
    assert(TouchCal_SaveSettings(&cal,&s));

    /* Version 13 padding must not become a random time limit. Preserve its prefix. */
    uint8_t v13[128];memcpy(v13,v12,128);version=13;memcpy(v13+4,&version,4);
    previous.min_pwm_pct=25;memcpy(v13+48,&previous,48);memset(v13+96,0xa5,16);
    crc=record_crc(v13,112);memcpy(v13+112,&crc,4);memset(flash+128,255,1920);memcpy(flash+128,v13,128);
    assert(TouchCal_LoadSettings(&loaded)&&loaded.max_run_seconds==120&&!loaded.startup_clip_flags&&
           loaded.min_pwm_pct==25&&loaded.decel_distance_mm==50&&loaded.height_saved&&
           loaded.saved_height_centi_cm==9000&&loaded.motor_reversed&&loaded.encoder_reversed);
    assert(TouchCal_SaveSettings(&cal,&loaded));
    loaded.max_run_seconds=3600;assert(TouchCal_SaveSettings(&cal,&loaded));
    assert(TouchCal_LoadSettings(&s)&&s.max_run_seconds==3600);
    loaded.max_run_seconds=0;assert(!TouchCal_SaveSettings(&cal,&loaded));
    loaded.max_run_seconds=3601;assert(!TouchCal_SaveSettings(&cal,&loaded));
    assert(TouchCal_LoadSettings(&loaded)&&loaded.max_run_seconds==3600);

    /* Version 14 uses only the 52-byte prefix. Ignore all twelve old padding
       bytes, rather than inventing a ramp, physical bounds or learned scale. */
    uint8_t v14[128];memcpy(v14,v13,128);version=14;memcpy(v14+4,&version,4);
    previous.max_run_seconds=3600;previous.startup_clip_flags=0;
    memcpy(v14+48,&previous,52);memset(v14+100,0xa5,12);
    crc=record_crc(v14,112);memcpy(v14+112,&crc,4);memset(flash+128,255,1920);memcpy(flash+128,v14,128);
    assert(TouchCal_LoadSettings(&loaded)&&loaded.max_run_seconds==3600&&!loaded.ramp_up_ds&&
           !loaded.cal_valid&&!loaded.scale_manual&&!loaded.learned_scale_centi&&
           loaded.min_pwm_pct==25&&loaded.height_saved&&loaded.saved_height_centi_cm==9000);
    assert(Settings_Teach(&loaded,0,180,18000));loaded.ramp_up_ds=50;
    assert(TouchCal_SaveSettings(&cal,&loaded));
    assert(TouchCal_LoadSettings(&s)&&s.ramp_up_ds==50&&s.cal_valid&&s.learned_scale_centi==10000&&
           s.cal_low_cm==0&&s.cal_high_cm==180&&!s.scale_manual);
    assert(Settings_Set(&s,SET_ENCODER_SCALE,20000)&&TouchCal_SaveSettings(&cal,&s));
    assert(TouchCal_LoadSettings(&loaded)&&loaded.scale_manual&&loaded.learned_scale_centi==10000&&loaded.counts_per_cm_centi==20000);
    assert(Settings_RestoreScale(&loaded)&&TouchCal_SaveSettings(&cal,&loaded));
    assert(TouchCal_LoadSettings(&s)&&!s.scale_manual&&s.counts_per_cm_centi==10000&&s.ramp_up_ds==50);

    /* v15 reserved direction bytes cannot turn into switch settings on upgrade.
       Preserve ramp/calibration/height and the complete legacy prefix. */
    uint8_t v15[128];memcpy(v15,v14,128);version=15;memcpy(v15+4,&version,4);
    DeviceSettings prior=s;prior.limits_swapped=prior.limits_nc=0;
    memcpy(v15+48,&prior,64);crc=record_crc(v15,112);memcpy(v15+112,&crc,4);
    memset(flash+128,255,1920);memcpy(flash+128,v15,128);
    assert(TouchCal_LoadSettings(&loaded)&&!memcmp(&loaded,&prior,sizeof prior));
    loaded.limits_swapped=loaded.limits_nc=1;assert(TouchCal_SaveSettings(&cal,&loaded));
    assert(TouchCal_LoadSettings(&s)&&s.limits_swapped&&s.limits_nc&&s.cal_valid&&s.ramp_up_ds==50);
    loaded.limits_nc=2;assert(Settings_Error(&loaded));loaded.limits_nc=1;
    loaded.limits_swapped=2;assert(Settings_Error(&loaded));loaded.limits_swapped=1;

    /* v16 keeps switch flags/calibration while v17 adds valid saver OFF and
       changes no offsets, size or CRC location. */
    uint8_t v16[128];memcpy(v16,v15,128);version=16;memcpy(v16+4,&version,4);
    DeviceSettings before17=s;memcpy(v16+48,&before17,64);
    crc=record_crc(v16,112);memcpy(v16+112,&crc,4);memset(flash+128,255,1920);memcpy(flash+128,v16,128);
    assert(TouchCal_LoadSettings(&loaded)&&!memcmp(&loaded,&before17,sizeof loaded));
    assert(Settings_Set(&loaded,SET_SAVER_TIME,0)&&!Settings_Error(&loaded));
    assert(TouchCal_SaveSettings(&cal,&loaded));assert(TouchCal_LoadSettings(&s)&&s.saver_seconds==0&&s.limits_nc&&s.limits_swapped&&s.cal_valid);
    assert(Settings_Parse(SET_SAVER_TIME,"0",&value)&&value==0);
    assert(!Settings_Parse(SET_SAVER_TIME,"9",&value));assert(Settings_Parse(SET_SAVER_TIME,"10",&value)&&value==10);
    assert(!Settings_Parse(SET_SAVER_TIME,"301",&value));
    loaded.saver_seconds=9;assert(Settings_Error(&loaded));loaded.saver_seconds=0;

    /* Touch navigation is now exercised by test_layered_hmi.py. Preserve all
       storage/range/migration cases above and interruption/rollover cases below. */
    assert(TouchCal_LoadSettings(&loaded));
    loaded.lower_pct=25;assert(TouchCal_SaveSettings(&cal,&loaded));
    unsigned old_erases=erases;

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
    SettingField currents[]={SET_RAISE_CURRENT,SET_LOWER_CURRENT,SET_RAISE_I1,SET_RAISE_I2,SET_LOWER_I1,SET_LOWER_I2};
    for(unsigned i=0;i<6;++i)assert(Settings_Set(&loaded,currents[i],80));
    assert(TouchCal_SaveSettings(&cal,&loaded)&&TouchCal_LoadSettings(&s));
    for(unsigned i=0;i<6;++i)assert(Settings_Get(&s,currents[i])==80);
    puts("PASS: settings ranges, legacy migration, calibration preservation, interrupted appends and journal rollover");
}
'''

if __name__ == '__main__':
    run_test(fixture.replace('int main(void){','int calibration_suite_main(void){')+extra)
