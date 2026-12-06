"""Sound ranges and independent v20/v21 -> v22 migration preserving the whole record."""
from test_touch_calibration import fixture, run_test
extra = r'''
#include <stddef.h>
static uint32_t config_crc(const uint8_t *p,unsigned n){uint32_t c=~0U;while(n--){c^=*p++;for(unsigned b=0;b<8;++b)c=(c>>1)^(0xedb88320U&(0U-(c&1)));}return ~c;}
static void record(uint8_t *p,unsigned version,const TouchCalibration *cal,const DeviceSettings *s){
 uint32_t h[]={0x4445534b,version,320,240,0x28,0};uint64_t commit=0x43414c4942524154ULL;
 memset(p,0,168);memcpy(p,h,24);memcpy(p+24,cal,24);memcpy(p+48,s,104);
 uint32_t crc=config_crc(p,152);memcpy(p+152,&crc,4);memcpy(p+160,&commit,8);
}
int main(void){
 _Static_assert(sizeof(DeviceSettings)==104&&offsetof(DeviceSettings,sound_duty_pct)==43,"No NVM growth");
 DeviceSettings cfg,loaded,expected;Settings_Default(&cfg);uint32_t value;
 assert(cfg.sound_current_da==30&&cfg.sound_duty_pct==4);
 for(unsigned duty=1;duty<=50;++duty){assert(Settings_Set(&cfg,SET_SOUND_DUTY,duty));assert(Settings_Get(&cfg,SET_SOUND_DUTY)==duty);}
 assert(!Settings_Set(&cfg,SET_SOUND_DUTY,0)&&!Settings_Set(&cfg,SET_SOUND_DUTY,51));
 assert(Settings_Parse(SET_SOUND_DUTY,"50",&value)&&value==50);
 assert(Settings_InputAllowed(SET_SOUND_DUTY,"50")&&!Settings_InputAllowed(SET_SOUND_DUTY,"500"));
 assert(!Settings_Parse(SET_SOUND_DUTY,"0",&value)&&!Settings_Parse(SET_SOUND_DUTY,"51",&value)&&!Settings_Parse(SET_SOUND_DUTY,"1.5",&value));
 assert(Settings_Parse(SET_SOUND_CURRENT,"8.0",&value)&&value==80&&Settings_Set(&cfg,SET_SOUND_CURRENT,value));
 assert(!Settings_Parse(SET_SOUND_CURRENT,"8.1",&value)&&!Settings_InputAllowed(SET_SOUND_CURRENT,"8.1"));
 assert(!Settings_Set(&cfg,SET_SOUND_CURRENT,0)&&!Settings_Set(&cfg,SET_SOUND_CURRENT,81));
 flash=mmap((void*)0x0800f000,4096,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_ANONYMOUS|MAP_FIXED,-1,0);assert(flash!=MAP_FAILED);flash+=2048;
 uint16_t raw[3][2];TouchCalibration cal,check;for(unsigned i=0;i<3;++i)raw_for(0,target[i][0],target[i][1],raw[i]);assert(TouchCal_Build(&cal,raw,target));
 Settings_Default(&cfg);assert(Settings_Teach(&cfg,0,180,180000));
 cfg.motor_reversed=cfg.encoder_reversed=cfg.limits_swapped=cfg.limits_nc=1;
 cfg.colour_index=1;cfg.value_colour_index=6;cfg.saved_height_centi_cm=9023;cfg.height_saved=1;cfg.sound_current_da=12;
 cfg.raise_current_da=31;cfg.lower_current_da=42;cfg.ramp_up_ds=10;cfg.decel_distance_mm=20;cfg.min_pwm_pct=15;
 cfg.timed.mode=1;cfg.timed.low_cm=0;cfg.timed.high_cm=180;cfg.timed.area[0]=123456;cfg.timed.area[1]=654321;Settings_TimedProfile(&cfg,true);
 for(unsigned version=20;version<=21;++version){
  uint8_t legacy[168];DeviceSettings old=cfg;old.sound_duty_pct=0;
  if(version==20)old.sound_current_da=0;
  record(legacy,version,&cal,&old);memset(flash,255,2048);memcpy(flash+128,legacy,168);
  expected=cfg;if(version==20)expected.sound_current_da=30;
  assert(TouchCal_LoadSettings(&loaded)&&!memcmp(&loaded,&expected,sizeof loaded));
  assert(TouchCal_Load(&check)&&!memcmp(&check,&cal,sizeof cal));
  assert(Settings_Set(&loaded,SET_SOUND_DUTY,20)&&Settings_Set(&loaded,SET_SOUND_CURRENT,80)&&loaded.timed.status==1);
  assert(TouchCal_SaveSettings(&cal,&loaded)&&TouchCal_LoadSettings(&expected)&&!memcmp(&loaded,&expected,sizeof loaded));
  assert(!memcmp(flash+128,legacy,168)); /* Successful append preserved original. */
  assert(TouchCal_Load(&check)&&!memcmp(&check,&cal,sizeof cal));
 }
 /* An existing v22 record with the user's20%/8-A settings stays unchanged. */
 DeviceSettings prior22=cfg;prior22.sound_duty_pct=20;prior22.sound_current_da=80;
 uint8_t v22[168];record(v22,22,&cal,&prior22);memset(flash,255,2048);memcpy(flash+128,v22,168);
 assert(TouchCal_LoadSettings(&loaded)&&!memcmp(&loaded,&prior22,sizeof loaded));
 assert(Settings_Set(&loaded,SET_SOUND_DUTY,50)&&TouchCal_SaveSettings(&cal,&loaded));
 assert(TouchCal_LoadSettings(&expected)&&expected.sound_duty_pct==50&&expected.sound_current_da==80&&expected.timed.status==1);
 /* Invalid latest v22 (CRC valid) cannot erase a previous usable configuration. */
 memset(flash,255,2048);expected=cfg;expected.sound_duty_pct=20;
 assert(TouchCal_SaveSettings(&cal,&expected));
 uint8_t invalid[168];DeviceSettings bad=expected;bad.sound_duty_pct=0;
 record(invalid,22,&cal,&bad);memcpy(flash+296,invalid,168);
 assert(TouchCal_LoadSettings(&loaded)&&!memcmp(&loaded,&expected,sizeof loaded));
 unsigned before=programs;assert(!TouchCal_SaveSettings(&cal,&bad)&&programs==before);
 bad.sound_duty_pct=51;assert(Settings_Error(&bad));bad=expected;bad.sound_current_da=81;assert(Settings_Error(&bad));
 puts("PASS: shared duty1..50/default4, audio current0.1..8/default3, v20/v21 migration, exact touch/encoder/timed/height preservation and invalid v22 fallback");
}
'''
if __name__ == '__main__':
    run_test(fixture.replace('int main(void){','int calibration_suite_main(void){') + extra)
