"""Real UI/NVM integration: redraw counts, restarts, coast checkpoints and failed writes."""
from test_touch_calibration import fixture,run_test
extra=r'''
typedef struct {unsigned at,end,x,y;} Event;
static Event events[40];static unsigned n,next_at,end_at;
static unsigned prompts,numbers,clears,denied,starts;
static bool simulate_motion=true;
static void tap(unsigned x,unsigned y){events[n++]=(Event){next_at,next_at+90,x,y};next_at+=300;}
static bool point(uint16_t *x,uint16_t *y){
 for(unsigned i=0;i<n;++i)if(tick>=events[i].at&&tick<events[i].end){*x=events[i].x;*y=events[i].y;return true;}
 return false;
}
static bool pressed(void){uint16_t x,y;return point(&x,&y);}
static void labels(const char *s){
 if(!strcmp(s,"SET HEIGHT")||!strcmp(s,"CHECK HEIGHT"))++prompts;
 if(!strcmp(s,"PRESET NOT STARTED"))++denied;
 if(!strncmp(s,"MOVING TO M",11))++starts;
}
static void reset_events(void){n=prompts=numbers=clears=denied=starts=0;next_at=100;motor_runs=0;}
static void reference(void){tap(100,85);tap(199,173);tap(121,212);tap(277,173);} /* 90 cm. */
static void run_ui(unsigned end,bool power_cut){
 tick=ready_at=0;step=-1;ready_count=0;goal=100;boot_hold=menu_test=0;end_at=end;
 point_override=point;pressed_override=pressed;label_override=labels;
 if(setjmp(stop)==0)hmi_main();
 if(!power_cut)assert(!motor_output);
}
static void setup_flash(DeviceSettings *s){
 uint16_t raw[3][2];TouchCalibration cal;
 for(unsigned i=0;i<3;++i)raw_for(0,target[i][0],target[i][1],raw[i]);
 assert(TouchCal_Build(&cal,raw,target));Settings_Default(s);
 assert(Settings_Set(s,SET_ENCODER_SCALE,10000));s->raise_current_da=s->lower_current_da=50;
 memset(flash,255,2048);assert(TouchCal_SaveSettings(&cal,s));
}
int main(void){
 flash=mmap((void *)0x0800f000,4096,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_ANONYMOUS|MAP_FIXED,-1,0);
 assert(flash!=MAP_FAILED);flash+=2048;DeviceSettings s,loaded;setup_flash(&s);int32_t height;
 unsigned before=total_programs;
 reset_events();run_ui(2000,false);assert(prompts==1&&!numbers&&!clears&&total_programs==before);
 reset_events();reference();run_ui(2200,false);
 assert(Motor_GetHeight(&height)&&height==9000);
 assert(TouchCal_LoadSettings(&loaded)&&loaded.height_saved&&!loaded.height_dirty&&loaded.saved_height_centi_cm==9000);
 before=total_programs;reset_events();run_ui(2000,false);
 assert(Motor_GetHeight(&height)&&height==9000&&!prompts&&numbers==1&&!clears&&total_programs==before);
 /* Completed preset and manual stop both checkpoint once after 300ms quiet. */
 reset_events();tap(40,180);run_ui(3500,false);
 assert(Motor_GetHeight(&height)&&height==7000&&TouchCal_LoadSettings(&loaded));
 assert(loaded.height_saved&&!loaded.height_dirty&&loaded.saved_height_centi_cm==height&&loaded.memory_cm[1]==100);
 reset_events();run_ui(1000,false);assert(Motor_GetHeight(&height)&&height==7000&&!prompts&&numbers==1);
 reset_events();tap(275,45);events[0].end=500;run_ui(1600,false);
 assert(Motor_GetHeight(&height)&&height>7000&&TouchCal_LoadSettings(&loaded)&&loaded.saved_height_centi_cm==height&&!loaded.height_dirty);
 /* Cut power while moving: retain last checkpoint but do not auto-trust it. */
 reset_events();tap(115,180);run_ui(500,true);assert(motor_output&&Motor_MovingTo());
 assert(TouchCal_LoadSettings(&loaded)&&loaded.height_saved&&loaded.height_dirty);
 int32_t checkpoint=loaded.saved_height_centi_cm;Motor_Init();
 before=total_programs;reset_events();tap(115,180);run_ui(1800,false);
 assert(!Motor_GetHeight(&height)&&prompts>=1&&denied==1&&!motor_runs&&total_programs==before);
 assert(TouchCal_LoadSettings(&loaded)&&loaded.saved_height_centi_cm==checkpoint&&loaded.height_dirty);
 /* A new measured reference clears uncertainty and survives reboot. */
 reset_events();reference();run_ui(2200,false);assert(Motor_GetHeight(&height)&&height==9000);
 assert(TouchCal_LoadSettings(&loaded)&&!loaded.height_dirty&&loaded.saved_height_centi_cm==9000);
 /* The dirty marker must succeed before any outputs can start. Preserve the
    last committed clean checkpoint on an interrupted append. */
 reset_events();fail_after=3;tap(115,180);run_ui(2000,false);assert(!motor_runs&&denied==1);
 fail_after=-1;assert(TouchCal_LoadSettings(&loaded)&&!loaded.height_dirty&&loaded.saved_height_centi_cm==9000);
 reset_events();run_ui(1000,false);assert(Motor_GetHeight(&height)&&height==9000);
 /* A release during a slow flash operation is freshly sampled before PWM. */
 reset_events();flash_cost=5;tap(275,45);run_ui(1800,false);flash_cost=0;assert(!motor_runs);
 /* A long held touch still starts after a slow successful marker; refresh
    service freshness after flash instead of falsely tripping the old lease. */
 reset_events();flash_cost=5;tap(275,45);events[0].end=600;run_ui(1600,false);flash_cost=0;
 assert(motor_runs==1&&!Motor_GetFault());
 /* Saving at a stable soft bound must not cycle dirty/clean records while held. */
 setup_flash(&s);s.height_saved=1;s.saved_height_centi_cm=18000;
 TouchCalibration cal;assert(TouchCal_Load(&cal)&&TouchCal_SaveSettings(&cal,&s));before=total_programs;
 reset_events();tap(275,45);events[0].end=1500;run_ui(2000,false);
 assert(!motor_runs&&total_programs==before);
 /* A settings draft opened before coast checkpoint completion must merge
    current position metadata on SAVE instead of re-saving its dirty snapshot. */
 setup_flash(&s);s.height_saved=1;s.saved_height_centi_cm=9000;
 assert(TouchCal_Load(&cal)&&TouchCal_SaveSettings(&cal,&s));
 reset_events();tap(275,45);events[0].end=400;next_at=450;tap(20,20);next_at=1100;tap(260,217);
 run_ui(2000,false);assert(Motor_GetHeight(&height)&&height>9000);
 assert(TouchCal_LoadSettings(&loaded)&&!loaded.height_dirty&&loaded.saved_height_centi_cm==height);
 /* Scale changes explicitly invalidate the stored position on SAVE. */
 reset_events();tap(20,20);tap(60,140);tap(150,217);tap(60,140);tap(30,64);tap(260,217);
 tap(277,134);tap(121,95);tap(121,212);tap(121,212);tap(277,173);tap(260,217);
 run_ui(6500,false);assert(TouchCal_LoadSettings(&loaded)&&loaded.counts_per_cm_centi==20000&&!loaded.height_saved);
 reset_events();run_ui(1000,false);assert(!Motor_GetHeight(&height)&&prompts==1);
 /* Interrupted clean checkpoint appends leave the committed dirty marker. */
 for(int interrupted=0;interrupted<16;++interrupted){
  setup_flash(&s);s.height_saved=1;s.height_dirty=1;s.saved_height_centi_cm=9000;
  assert(TouchCal_Load(&cal)&&TouchCal_SaveSettings(&cal,&s));
  DeviceSettings clean=s;clean.height_dirty=0;clean.saved_height_centi_cm=9700;
  fail_after=interrupted;assert(!TouchCal_SaveSettings(&cal,&clean));fail_after=-1;
  assert(TouchCal_LoadSettings(&loaded)&&loaded.height_dirty&&loaded.saved_height_centi_cm==9000);
 }
 puts("PASS: no stationary redraw/flash loops, measured and moved height restores, manual checkpoints, interrupted-move confirmation, failed dirty-marker inhibition, fresh touch after flash and bound-hold wear prevention");
}
'''
if __name__=='__main__':
 source=fixture.replace('int main(void){','int calibration_suite_main(void){')
 source=source.replace('HAL_StatusTypeDef HAL_FLASH_Program(', 'static unsigned total_programs,flash_cost;static void flash_guard(void);\nHAL_StatusTypeDef HAL_FLASH_Program(')
 source=source.replace('    assert(!locked && addr>=', '    flash_guard();\n    assert(!locked && addr>=')
 source=source.replace('memcpy((void *)(uintptr_t)addr,&value,8);++programs;', 'memcpy((void *)(uintptr_t)addr,&value,8);++programs;++total_programs;if(flash_cost)HAL_Delay(flash_cost);')
 source=source.replace('static bool motor_output;', 'static bool motor_output;\nstatic void flash_guard(void){assert(!motor_output);}')
 source=source.replace('void HAL_Delay(uint32_t ms){','static unsigned end_at,numbers,clears;static bool simulate_motion=true;\nvoid HAL_Delay(uint32_t ms){')
 source=source.replace('++tick;host_adc_tick();Motor_Tick1ms(tick);Encoder_Tick1ms(tick);','++tick;if(motor_output&&simulate_motion)encoder_counter=(uint16_t)(encoder_counter+(motor_direction==MOTOR_RAISE?1:-1));host_adc_tick();Motor_Tick1ms(tick);Encoder_Tick1ms(tick);')
 source=source.replace('    assert(tick<120000);','    if(end_at&&tick>=end_at)longjmp(stop,1);\n    assert(tick<120000);')
 source=source.replace('    assert(x+w<=320 && y+h<=240);','    assert(x+w<=320 && y+h<=240);if(x==53&&y==62&&w==180&&h==64)++clears;')
 source=source.replace('void ILI9341_DrawStringScale(uint16_t x,uint16_t y,const char *s,uint8_t z,uint16_t c,uint16_t b){','void ILI9341_DrawStringScale(uint16_t x,uint16_t y,const char *s,uint8_t z,uint16_t c,uint16_t b){if(x==53&&y==58)++numbers;')
 extra=extra.replace(',end_at;', ';').replace('prompts,numbers,clears,denied','prompts,denied').replace('static bool simulate_motion=true;','')
 run_test(source+extra)
