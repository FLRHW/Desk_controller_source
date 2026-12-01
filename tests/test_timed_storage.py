"""Independent v19 prefix migration, v20 timing/profile persistence and failed append recovery."""
from test_touch_calibration import fixture,run_test
extra=r'''
static uint32_t crc(const uint8_t*p,unsigned n){uint32_t c=~0U;while(n--){c^=*p++;for(unsigned b=0;b<8;++b)c=(c>>1)^(0xedb88320U&(0U-(c&1)));}return ~c;}
int main(void){
 _Static_assert(sizeof(DeviceSettings)==104&&sizeof(TimedSettings)==24,"layout");
 flash=mmap((void*)0x0800f000,4096,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_ANONYMOUS|MAP_FIXED,-1,0);assert(flash!=MAP_FAILED);flash+=2048;memset(flash,255,2048);
 uint16_t raw[3][2];TouchCalibration cal;for(unsigned i=0;i<3;++i)raw_for(0,target[i][0],target[i][1],raw[i]);assert(TouchCal_Build(&cal,raw,target));
 DeviceSettings cfg,saved;Settings_Default(&cfg);cfg.sound_muted=1;cfg.raise_current_da=80;
 uint8_t legacy[144]={0};uint32_t head[]={0x4445534b,19,320,240,0x28,0};
 memcpy(legacy,head,24);memcpy(legacy+24,&cal,24);memcpy(legacy+48,&cfg,80);
 uint32_t sum=crc(legacy,128);uint64_t commit=0x43414c4942524154ULL;
 memcpy(legacy+128,&sum,4);memcpy(legacy+136,&commit,8);memcpy(flash+128,legacy,144);
 assert(TouchCal_LoadSettings(&saved)&&!memcmp(&saved,&cfg,sizeof cfg));
 cfg.timed.mode=1;cfg.timed.low_cm=0;cfg.timed.high_cm=180;cfg.timed.area[0]=900000;cfg.timed.area[1]=1800000;
 cfg.ramp_up_ds=5;cfg.decel_distance_mm=20;cfg.min_pwm_pct=10;Settings_TimedProfile(&cfg,true);
 cfg.saved_height_centi_cm=7500;cfg.height_saved=cfg.height_dirty=1;cfg.timed.uncertain=1;
 uint8_t v20[168]={0};uint32_t h20[]={0x4445534b,20,320,240,0x28,0};
 memcpy(v20,h20,24);memcpy(v20+24,&cal,24);memcpy(v20+48,&cfg,104);v20[48+42]=0;
 sum=crc(v20,152);memcpy(v20+152,&sum,4);memcpy(v20+160,&commit,8);
 memset(flash,255,2048);memcpy(flash+128,v20,168);
 assert(TouchCal_LoadSettings(&saved)&&saved.sound_current_da==30&&!memcmp(&saved.timed,&cfg.timed,sizeof cfg.timed));
 memset(flash,255,2048);memcpy(flash+128,legacy,144);

 assert(TouchCal_SaveSettings(&cal,&cfg)&&TouchCal_LoadSettings(&saved)&&!memcmp(&cfg,&saved,sizeof cfg));
 assert(!memcmp(flash+128,legacy,144));
 DeviceSettings changed=cfg;assert(Settings_Set(&changed,SET_RAMP_UP,6)&&changed.timed.status==2);
 fail_after=4;assert(!TouchCal_SaveSettings(&cal,&changed));fail_after=-1;
 assert(TouchCal_LoadSettings(&saved)&&saved.timed.status==1&&saved.ramp_up_ds==5);
 assert(TouchCal_SaveSettings(&cal,&changed)&&TouchCal_LoadSettings(&saved)&&saved.timed.status==2);
 assert(Settings_Set(&saved,SET_RAMP_UP,5)&&saved.timed.status==2);
 Settings_TimedProfile(&saved,true);assert(saved.timed.status==1);
 assert(Settings_Set(&saved,SET_SOUND_CURRENT,12)&&saved.timed.status==1);
 for(unsigned i=0;i<25;++i){saved.saver_seconds=10+i;assert(TouchCal_SaveSettings(&cal,&saved));}
 assert(TouchCal_LoadSettings(&cfg)&&cfg.saver_seconds==34&&cfg.timed.area[1]==1800000&&cfg.sound_current_da==12);
 puts("PASS: independent v19/80-byte prefix to v20/104-byte settings, exact profile/timing/uncertainty, partial append fallback and rollover");
}
'''
if __name__=='__main__':run_test(fixture.replace('int main(void){','int calibration_suite_main(void){')+extra)
