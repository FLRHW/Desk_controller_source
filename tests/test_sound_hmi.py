"""Production HMI notification edges, real flash/height handling and cancellation."""
from test_touch_calibration import fixture,run_test
from test_motor_sound import sound_mock
extra=r'''
typedef struct{unsigned at,x,y;} Event;
static Event events[80];static unsigned n,next_at,end_at;static bool simulate;
static void tap(unsigned x,unsigned y){events[n++]=(Event){next_at,x,y};next_at+=300;}
static void key(unsigned k){tap(43+(k%4)*78,95+(k/4)*39);}
static bool point(uint16_t*x,uint16_t*y){for(unsigned i=0;i<n;++i)if(tick>=events[i].at&&tick<events[i].at+90){*x=events[i].x;*y=events[i].y;return true;}return false;}
static bool pressed(void){uint16_t x,y;return point(&x,&y);}
static void reset(unsigned end){n=0;next_at=100;end_at=end;starts=restore_count=0;adc_pending=wave=clip_after_stop=stall_timer=false;wave_result=3;adc_mode=1;adc_available=true;simulate=false;current_adc_clipped=false;current_adc_raw=0;physical_limits=0;}
static void run(void){tick=ready_at=0;step=-1;ready_count=0;goal=100;boot_hold=menu_test=0;point_override=point;pressed_override=pressed;
 if(setjmp(stop)==0)hmi_main();
 assert(!motor_output&&!wave);
}
static MotorSoundStatus status(void){MotorSoundStatus s;MotorSound_ReadStatus(&s);return s;}
static void editor(void){tap(20,20);tap(60,64);tap(60,64);}
int main(void){
 flash=mmap((void*)0x0800f000,4096,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_ANONYMOUS|MAP_FIXED,-1,0);assert(flash!=MAP_FAILED);flash+=2048;memset(flash,255,2048);
 uint16_t raw[3][2];TouchCalibration cal;for(unsigned i=0;i<3;++i)raw_for(0,target[i][0],target[i][1],raw[i]);assert(TouchCal_Build(&cal,raw,target));
 DeviceSettings cfg,loaded;Settings_Default(&cfg);assert(Settings_Set(&cfg,SET_ENCODER_SCALE,10000));cfg.min_cm=70;cfg.max_cm=120;cfg.memory_cm[0]=75;cfg.memory_cm[1]=100;cfg.memory_cm[2]=110;cfg.raise_current_da=cfg.lower_current_da=50;cfg.saver_seconds=0;cfg.height_saved=1;cfg.saved_height_centi_cm=7400;
 assert(TouchCal_SaveSettings(&cal,&cfg));
 reset(4500);editor();key(7);key(6);key(13);key(11);next_at=3300;key(12);tap(40,217);tap(40,217);run();assert(status().requested[0]==1&&status().completed[0]==1&&!status().requested[2]);
 assert(TouchCal_SaveSettings(&cal,&cfg));reset(4000);editor();key(7);key(9);key(13);key(11);tap(260,217);run();assert(status().requested[2]==1&&status().completed[2]==1&&starts==2);
 assert(TouchCal_LoadSettings(&loaded)&&loaded.memory_cm[0]==80&&loaded.height_saved&&!loaded.height_dirty&&loaded.saved_height_centi_cm==7400);
 /* Failed flash Save never announces success; retry remains normal UI. */
 assert(TouchCal_SaveSettings(&cal,&cfg));reset(4300);editor();key(7);key(9);key(13);key(11);tap(260,217);tap(40,217);tap(40,217);tap(40,217);fail_after=3;run();fail_after=-1;
 assert(!status().requested[2]&&!starts&&TouchCal_LoadSettings(&loaded)&&loaded.memory_cm[0]==75);
 for(unsigned mode=0;mode<4;++mode){
  assert(TouchCal_SaveSettings(&cal,&cfg));reset(mode==3?3500:2000);simulate=true;tap(40,190);
  if(mode==1){next_at=400;tap(200,130);} /* Target sound guard: new touch cancels. */
  if(mode==2){next_at=250;tap(200,130);} /* Motion itself cancelled before target. */
  if(mode==3)current_adc_clipped=true;
  run();
  if(mode==0){assert(status().requested[3]==1&&status().completed[3]==1&&starts==3);assert(TouchCal_LoadSettings(&loaded)&&loaded.height_saved&&!loaded.height_dirty&&loaded.saved_height_centi_cm>=7500);}
  if(mode==1)assert(status().requested[3]==1&&!status().completed[3]&&!starts);
  if(mode==2)assert(!status().requested[3]&&!starts);
  if(mode==3)assert(status().requested[1]==0&&!status().completed[1]&&!starts&&Motor_GetFault()==MOTOR_FAULT_SENSE);
 }
 /* User-approved policy: notifications at Min=M1; translation limits stay. */
 cfg.min_cm=74;cfg.memory_cm[0]=74;cfg.saved_height_centi_cm=7400;assert(TouchCal_SaveSettings(&cal,&cfg));
 reset(5400);
 editor();key(7);key(8);key(2);key(11);next_at=3100;key(12);tap(40,217);tap(240,64);tap(40,217);tap(40,217);tap(40,217);run();
 assert(starts==2&&!Motor_GetFault()&&status().last_reason==MOTOR_SOUND_DONE);
 cfg.saved_height_centi_cm=7500;assert(TouchCal_SaveSettings(&cal,&cfg));
 reset(3500);simulate=true;
 tap(40,190);next_at=1400;tap(20,20);tap(240,64);tap(40,217);tap(40,217);tap(40,217);run();
 assert(starts==3&&!Motor_GetFault()&&status().requested[3]==1&&status().completed[3]==1);
 /* A strictly interior target still plays, then survives menu wake. */
 cfg.memory_cm[0]=75;cfg.saved_height_centi_cm=7600;cfg.saver_seconds=10;assert(TouchCal_SaveSettings(&cal,&cfg));
 reset(15600);simulate=true;
 tap(40,190);next_at=1400;tap(20,20);tap(240,64);next_at=13000;tap(40,217);next_at=14000;tap(40,217);tap(40,217);tap(40,217);run();
 assert(starts==3&&!Motor_GetFault()&&status().completed[3]==1);

 /* Sound tile is a draft toggle, with ordinary Back/discard and Save semantics. */
 cfg.saver_seconds=0;cfg.sound_muted=0;assert(TouchCal_SaveSettings(&cal,&cfg));
 reset(2800);tap(20,20);tap(240,64);tap(240,140);tap(60,64);tap(40,217);tap(40,217);tap(40,217);run();
 assert(TouchCal_LoadSettings(&loaded)&&!loaded.sound_muted&&!starts);
 reset(2700);tap(20,20);tap(240,64);tap(240,140);tap(60,64);tap(260,217);run();
 assert(TouchCal_LoadSettings(&loaded)&&loaded.sound_muted&&!starts);
 /* Reboot into OFF, reject invalid preset value silently. */
 reset(4500);editor();key(7);key(6);key(13);key(11);next_at=3300;key(12);tap(40,217);tap(40,217);run();
 assert(!starts&&!status().requested[0]&&TouchCal_LoadSettings(&loaded)&&loaded.sound_muted);
 /* ON + Save restores the normal confirmation melody and persists. */
 reset(2700);tap(20,20);tap(240,64);tap(240,140);tap(60,64);tap(260,217);run();
 assert(starts==2&&TouchCal_LoadSettings(&loaded)&&!loaded.sound_muted);

 /* A long outward hold at either soft bound stays silent until release, then
    plays exactly one Invalid motif. A second distinct press may notify again. */
 for(unsigned high=0;high<2;++high){
  cfg.sound_muted=0;cfg.saved_height_centi_cm=(high?cfg.max_cm:cfg.min_cm)*100;
  assert(TouchCal_SaveSettings(&cal,&cfg));reset(4200);
  for(unsigned i=0;i<15;++i){events[n++]=(Event){100+i*90,275,high?45:190};}
  events[7].at+=10; /* A10ms release glitch must not create a third notification. */
  next_at=2500;tap(275,high?45:190);run();
  assert(status().requested[0]==2&&status().completed[0]==2&&starts==4&&!Motor_GetFault());
  assert(start_times[0]>=1450&&start_times[2]>=2590);
 }
 cfg.sound_muted=1;cfg.saved_height_centi_cm=cfg.max_cm*100;assert(TouchCal_SaveSettings(&cal,&cfg));
 reset(1700);tap(275,45);run();assert(!starts&&!status().requested[0]);
 cfg.sound_muted=0;cfg.saved_height_centi_cm=9000;assert(TouchCal_SaveSettings(&cal,&cfg));
 reset(1800);tap(275,45);run();assert(!starts&&!status().requested[0]);
 puts("PASS: real HMI invalid/save/target/fault event routing once-only, save failure silence, cancelled vs reached presets, fresh-touch cancellation, stopped-only dirty marker/checkpoint/reference and unsafe latched-fault suppression");
}
'''
if __name__=='__main__':
 source=fixture.replace('int main(void){','int calibration_suite_main(void){')
 source=source.replace('static uint8_t *flash;', 'static bool wave;\nstatic uint8_t *flash;')
 source=source.replace('static bool motor_output;','static bool wave;static unsigned wave_result;\nstatic bool motor_output;')
 source=source.replace('void MotorIO_Off(void){','void MotorIO_Off(void){wave=false;if(wave_result==0)wave_result=3;')
 source=source.replace('void HAL_Delay(uint32_t ms){','static unsigned end_at;static bool simulate;\nvoid HAL_Delay(uint32_t ms){')
 source=source.replace('++tick;host_adc_tick();Motor_Tick1ms(tick);Encoder_Tick1ms(tick);','++tick;if(simulate&&motor_output)encoder_counter=(uint16_t)(encoder_counter+(motor_direction==MOTOR_RAISE?2:-2));host_adc_tick();Motor_Tick1ms(tick);Encoder_Tick1ms(tick);')
 source=source.replace('    assert(tick<120000);','    if(end_at&&tick>=end_at)longjmp(stop,1);\n    assert(tick<120000);')
 source=source.replace('    assert(!locked && addr>=','    assert(!wave);\n    assert(!locked && addr>=')
 backend=sound_mock.replace('static bool wave,','static bool ').replace('wave_result=3;','wave_result;')
 extra=extra.replace(',end_at;', ';').replace('static bool simulate;','')
 backend=backend.replace('static bool prepare_sound(void){++prepare_count;assert(!wave&&!motor_output);return can_prepare;}','').replace(',can_prepare=true','').replace('restore_count,prepare_count,starts','restore_count,starts')
 run_test(source+backend+extra, diagnostics=True)
