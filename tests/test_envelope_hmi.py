"""Real nested point editors, development toggle confirmation and v17/v18 persistence."""
from test_touch_calibration import fixture,run_test
from test_layered_hmi import extra as layered
helpers=layered.split('int main(void){')[0]
extra=r'''
static uint32_t crc32(const uint8_t*p,unsigned n){uint32_t c=~0U;while(n--){c^=*p++;for(unsigned b=0;b<8;++b)c=(c>>1)^(0xedb88320U&(0U-(c&1)));}return ~c;}
static void open_point(unsigned lower,unsigned point){motion();tap(60,140);tap(lower?60:240,64);tap(point==1?240:60,point==2?140:64);}
int main(void){
 flash=mmap((void*)0x0800f000,4096,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_ANONYMOUS|MAP_FIXED,-1,0);assert(flash!=MAP_FAILED);flash+=2048;memset(flash,255,2048);
 uint16_t raw[3][2];TouchCalibration cal;for(unsigned i=0;i<3;++i)raw_for(0,target[i][0],target[i][1],raw[i]);assert(TouchCal_Build(&cal,raw,target));
 DeviceSettings cfg,loaded;Settings_Default(&cfg);cfg.raise_current_da=23;cfg.lower_current_da=17;
 /* Independent exact64-byte v17 prefix. Migration creates zero-length stages,
    preserving calibrated height, colours, directions and both steady limits. */
 uint8_t legacy[128]={0};uint32_t header[]={0x4445534b,17,320,240,0x28,0};
 memcpy(legacy,header,24);memcpy(legacy+24,&cal,24);memcpy(legacy+48,&cfg,64);
 uint32_t crc=crc32(legacy,112);uint64_t commit=0x43414c4942524154ULL;
 memcpy(legacy+112,&crc,4);memcpy(legacy+120,&commit,8);memcpy(flash+128,legacy,128);
 assert(TouchCal_LoadSettings(&loaded)&&!memcmp(&loaded,&cfg,64));
 assert(!loaded.startup_clip_flags&&!loaded.envelope[0].time_ms[0]&&!loaded.envelope[1].time_ms[1]);
 assert(loaded.envelope[0].current_da[0]==23&&loaded.envelope[1].current_da[1]==17);
 /* All times/current editors plus explicit clip warning/confirmation; deep Save. */
 reset();open_point(0,0);tap(60,64);number("0");tap(240,64);number("10");
 tap(60,140);tap(260,217); /* development prompt Proceed */
 tap(40,217);tap(240,64);tap(60,64);number("2.0");tap(240,64);number("50");
 tap(40,217);tap(60,140);tap(30,64);number("1.0");tap(260,217);run();
 assert(TouchCal_LoadSettings(&loaded)&&loaded.startup_clip_flags==1);
 assert(loaded.envelope[0].current_da[0]==0&&loaded.envelope[0].current_da[1]==20);
 assert(loaded.envelope[0].time_ms[0]==10&&loaded.envelope[0].time_ms[1]==50&&loaded.raise_current_da==10);
 assert(loaded.lower_current_da==17&&!loaded.envelope[1].time_ms[0]);
 assert(!memcmp(flash+128,legacy,128)); /* Append never overwrites old record. */
 /* Every current editor, both directions/all points, accepts and persists8.0 A. */
 for(unsigned lower=0;lower<2;++lower)for(unsigned point=0;point<3;++point){
  reset();open_point(lower,point);tap(60,64);number("8.0");tap(260,217);run();
  assert(TouchCal_LoadSettings(&loaded));
  assert((point==2?(lower?loaded.lower_current_da:loaded.raise_current_da):loaded.envelope[lower].current_da[point])==80);
 }
 DeviceSettings before=loaded;unsigned writes=programs;
 /* Cancel a lower draft; upper/lower settings remain independent. */
 reset();open_point(1,0);tap(60,64);number("2.5");for(unsigned i=0;i<5;++i){tap(40,217);}
 run();
 assert(TouchCal_LoadSettings(&loaded)&&!memcmp(&before,&loaded,sizeof loaded)&&programs==writes);
 /* Invalid ordering is accepted in a temporary draft but cannot be saved. */
 reset();open_point(1,0);tap(240,64);number("20");tap(260,217);tap(40,217);
 for(unsigned i=0;i<5;++i){tap(40,217);}
 run();
 assert(TouchCal_LoadSettings(&loaded)&&!memcmp(&before,&loaded,sizeof loaded));
 puts("PASS: v17 prefix migration, independent Raise/Lower point editors, ms/A inputs, development confirmation, v18 round trip, nested cancel and invalid timing Save rejection");
}
'''
if __name__=='__main__':run_test(fixture.replace('int main(void){','int calibration_suite_main(void){')+helpers+extra)
