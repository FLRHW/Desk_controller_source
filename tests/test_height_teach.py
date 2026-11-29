"""Two-point arithmetic, guarded teaching, real touch wizard and NVM anchoring."""
from test_touch_calibration import fixture, run_test
extra=r'''
static DeviceSettings cfg;
static void setup(void){
 tick=0;current_adc_ok=true;current_adc_raw=0;current_adc_clipped=false;
 Motor_Init();Encoder_Init();Motor_CurrentInit();Settings_Default(&cfg);
 Settings_Set(&cfg,SET_ENCODER_SCALE,10000);cfg.raise_current_da=cfg.lower_current_da=50;
 Motor_Configure(&cfg);assert(Motor_SetHeight(0));
}
static void held(MotorDirection d,unsigned ms){while(ms--){Motor_Request(d,50);++tick;Encoder_Tick1ms(tick);host_adc_tick();Motor_Tick1ms(tick);Motor_Service();}}
typedef struct {unsigned at,duration,x,y;} Event;
static Event events[100];static unsigned n,next_at;
static bool inject_save_failure;
static int cal_view;static char last_count[24],last_height[24];
static bool saw_endpoint_summary,saw_limit_summary,saw_preset_summary;
static void cal_glyph(uint16_t x,uint16_t y,const char *s){
 if(y==2&&x==8){
  cal_view=(!strcmp(s,"LOW POSITION")||!strcmp(s,"HIGH POSITION"))?1:!strcmp(s,"REVIEW CALIBRATION")?2:0;
  last_count[0]=last_height[0]=0;
 }
 if(cal_view==1&&x==110&&(y==28||y==53)){
  char *last=y==28?last_count:last_height;assert(strcmp(last,s));strcpy(last,s);
 }
 if(cal_view==2){
  if(!strcmp(s,"LOW 20  HIGH 150 cm"))saw_endpoint_summary=true;
  if(!strcmp(s,"LIMITS 20 - 150 cm"))saw_limit_summary=true;
  if(!strcmp(s,"M1 70 M2 100 M3 120"))saw_preset_summary=true;
 }
}
static void cal_clear(uint16_t x,uint16_t y,uint16_t w,uint16_t h){
 if(cal_view==1&&x==110&&(y==28||y==53))assert(w!=198); /* No blank-before-value. */
}
static bool moving_sim,saw_invalid,saw_results,saw_cal,saw_combined_test;
static unsigned jog_calls,entry_count,teach_stage;static bool entry_seen[2];static int64_t entered_counts[2];
static void tap(unsigned x,unsigned y){events[n++]=(Event){next_at,90,x,y};next_at+=700;}
static void jog(unsigned x){events[n++]=(Event){next_at,300,x,155};next_at+=700;}
static void key(unsigned k){tap(43+(k%4)*78,95+(k/4)*39);}
static void number(const char *s){key(7);for(;*s;++s){unsigned k=*s=='0'?13:(unsigned)(*s-'1')/3*4+(unsigned)(*s-'1')%3;key(k);}key(11);}
static bool point(uint16_t *x,uint16_t *y){for(unsigned i=0;i<n;++i)if(tick>=events[i].at&&tick<events[i].at+events[i].duration){*x=events[i].x;*y=events[i].y;return true;}return false;}
static bool pressed(void){uint16_t x,y;return point(&x,&y);}
static void label(const char *s){
 if(!strcmp(s,"HEIGHT LIMITS OUTSIDE CAL"))saw_invalid=true;
 if(!strcmp(s,"CALIBRATION RESULTS"))saw_results=true;
 if(inject_save_failure&&!strcmp(s,"REVIEW CALIBRATION"))fail_after=3;
 if(!strcmp(s,"CAL SAVE FAILED")){fail_after=-1;inject_save_failure=false;}
 if(!strcmp(s,"CAL"))saw_cal=true;
 if(!strcmp(s,"MOTOR TEST"))saw_combined_test=true;
 if(!strcmp(s,"LOW POSITION"))teach_stage=0;
 if(!strcmp(s,"HIGH POSITION"))teach_stage=1;
 if(!strcmp(s,"SET CURRENT HEIGHT")&&!entry_seen[teach_stage]){EncoderSnapshot e;Encoder_Read(&e);entered_counts[teach_stage]=e.counts;entry_seen[teach_stage]=true;++entry_count;}
}
static void simulate(void){if(moving_sim&&motor_output){encoder_counter=(uint16_t)(encoder_counter+(motor_direction==MOTOR_RAISE?5:-5));++jog_calls;}}
static void reset_events(void){n=0;next_at=100;saw_invalid=saw_results=saw_cal=saw_combined_test=false;entry_count=jog_calls=teach_stage=0;entry_seen[0]=entry_seen[1]=false;}
static void open_cal(void){tap(20,20);tap(240,140);tap(60,64);tap(150,217);}
static void run_ui(void){tick=ready_at=0;step=-1;ready_count=0;goal=2;boot_hold=menu_test=0;
 point_override=point;pressed_override=pressed;label_override=label;moving_sim=true;
 if(setjmp(stop)==0)hmi_main();
 assert(!motor_output&&ready_count==2);moving_sim=false;point_override=NULL;pressed_override=NULL;label_override=NULL;
}
int main(void){
 DeviceSettings s;Settings_Default(&s);
 assert(!Settings_Teach(&s,20,20,100));assert(!Settings_Teach(&s,20,181,100));
 assert(!Settings_Teach(&s,20,150,0));assert(!Settings_Teach(&s,20,150,-100));
 assert(!Settings_Teach(&s,20,150,INT64_MAX));assert(!Settings_Teach(&s,0,180,1));
 assert(!Settings_Teach(&s,0,1,1000001));
 assert(Settings_Teach(&s,20,150,13000));assert(s.learned_scale_centi==10000&&s.cal_valid&&!s.scale_manual);
 assert(Settings_Error(&s)); /* Preserve and flag old limits, never clamp them. */
 s.min_cm=20;s.max_cm=150;assert(!Settings_Error(&s));
 s.memory_cm[1]=151;assert(Settings_Error(&s));s.memory_cm[1]=100;
 assert(Settings_Set(&s,SET_ENCODER_SCALE,20000)&&s.scale_manual&&s.learned_scale_centi==10000);
 assert(Settings_RestoreScale(&s)&&s.counts_per_cm_centi==10000&&!s.scale_manual);
 /* Only explicit teaching bypasses software bounds; current and lease still act. */
 setup();held(MOTOR_LOWER,20);assert(!motor_output);
 assert(Motor_BeginTeach());assert(!strcmp(Motor_MoveError(70),"CALIBRATION ACTIVE"));
 held(MOTOR_LOWER,30);assert(motor_output);encoder_counter=(uint16_t)-1000;held(MOTOR_LOWER,30);assert(motor_output);
 Motor_EndTeach();int32_t height;assert(!motor_output&&!Motor_GetHeight(&height));
 setup();assert(Motor_BeginTeach());cfg.lower_current_da=1;Motor_EndTeach();Motor_Configure(&cfg);assert(Motor_BeginTeach());
 current_adc_raw=1000;held(MOTOR_LOWER,100);assert(Motor_GetFault()==MOTOR_FAULT_CURRENT&&!motor_output);Motor_EndTeach();
 setup();assert(Motor_BeginTeach());held(MOTOR_LOWER,20);tick+=50;host_adc_tick();Motor_Tick1ms(tick);assert(Motor_GetFault()==MOTOR_FAULT_TIMEOUT&&!motor_output);Motor_EndTeach();
 /* Restore an endpoint captured before a flash write, retaining later edges. */
 setup();EncoderSnapshot e;Encoder_Read(&e);encoder_counter=100;Encoder_Tick1ms(++tick);
 assert(Motor_RestoreHeightAt(15000,e.counts,e.epoch));assert(Motor_GetHeight(&height)&&height==15100);
 assert(!Motor_RestoreHeightAt(15000,0,e.epoch+1));
 flash=mmap((void*)0x0800f000,4096,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_ANONYMOUS|MAP_FIXED,-1,0);assert(flash!=MAP_FAILED);flash+=2048;memset(flash,255,2048);
 uint16_t raw[3][2];TouchCalibration cal;for(unsigned i=0;i<3;++i)raw_for(0,target[i][0],target[i][1],raw[i]);assert(TouchCal_Build(&cal,raw,target));
 Settings_Default(&cfg);cfg.raise_current_da=cfg.lower_current_da=50;assert(TouchCal_SaveSettings(&cal,&cfg));
 /* Actual screen sequence: held Low/High jogging, measured heights, explicit
    correction of invalid limits, Save, Results, CAL source and normal menu Save. */
 reset_events();open_cal();jog(60);tap(260,217);number("20");tap(150,217);
 jog(240);tap(260,217);number("150");tap(150,217);
 tap(260,217);tap(40,217); /* Cannot Save until limits corrected. */
 tap(150,217);tap(30,64);number("20");tap(30,140);number("150");tap(40,217);
 tap(260,217);tap(60,140);tap(40,217);tap(40,217); /* Results -> Calibration -> Root. */
 tap(60,140);tap(150,217);tap(60,140);tap(260,217);run_ui();
 DeviceSettings loaded;assert(TouchCal_LoadSettings(&loaded)&&loaded.cal_valid&&!loaded.scale_manual);
 assert(loaded.cal_low_cm==20&&loaded.cal_high_cm==150&&loaded.min_cm==20&&loaded.max_cm==150);
 assert(saw_invalid&&saw_results&&saw_cal&&entry_count==2&&jog_calls);
 assert(saw_endpoint_summary&&saw_limit_summary&&saw_preset_summary);
 uint32_t expected=(uint32_t)(((entered_counts[1]-entered_counts[0])*100+65)/130);
 assert(loaded.learned_scale_centi==expected&&loaded.counts_per_cm_centi==expected);
 assert(loaded.height_saved&&!loaded.height_dirty&&loaded.saved_height_centi_cm==15000);
 assert(loaded.memory_cm[0]==70&&loaded.memory_cm[1]==100&&loaded.memory_cm[2]==120);
 /* Simulated reboot restores the taught coordinate and physical results. */
 reset_events();tap(20,20);tap(240,140);tap(60,140);tap(40,217);tap(260,217);run_ui();
 assert(Motor_GetHeight(&height)&&height==15000&&saw_results);
 /* Cancelling after a jog keeps the learned scale and invalidates stale height. */
 reset_events();open_cal();jog(60);tap(40,217);tap(260,217);run_ui();
 assert(TouchCal_LoadSettings(&loaded)&&loaded.cal_valid&&loaded.learned_scale_centi==expected&&!loaded.height_saved);
 assert(!Motor_GetHeight(&height));
 /* Physical endpoint entry remains0..180, independently of configured20..150. */
 reset_events();open_cal();tap(260,217);number("0");tap(150,217);tap(40,217);tap(260,217);run_ui();
 assert(entry_count==1&&teach_stage==1);
 assert(TouchCal_LoadSettings(&loaded)&&loaded.cal_low_cm==20&&loaded.cal_high_cm==150&&!loaded.height_saved);
 /* The single combined diagnostic has Lower left / Raise right. */
 reset_events();tap(20,20);tap(60,140);tap(150,217);tap(240,140);tap(60,64);
 jog(60);jog(240);tap(40,217);tap(260,217);run_ui();assert(saw_combined_test&&jog_calls);
 /* Interrupted calibration append preserves the previous learned result. */
 assert(TouchCal_LoadSettings(&cfg));memset(flash+128,255,1920);assert(TouchCal_SaveSettings(&cal,&cfg));
 reset_events();open_cal();jog(60);tap(260,217);number("20");tap(150,217);
 jog(240);tap(260,217);number("150");tap(150,217);tap(260,217);tap(40,217);tap(260,217);
 inject_save_failure=true;run_ui();assert(!inject_save_failure&&locked);
 assert(TouchCal_LoadSettings(&loaded)&&loaded.learned_scale_centi==expected&&!loaded.height_saved);
 /* A protection trip exits the wizard; it cannot be saved as calibration. */
 cfg=loaded;cfg.lower_current_da=1;assert(TouchCal_SaveSettings(&cal,&cfg));current_adc_raw=1000;
 reset_events();open_cal();jog(60);tap(40,217);tap(260,217);run_ui();
 assert(Motor_GetFault()==MOTOR_FAULT_CURRENT&&!motor_output);
 assert(TouchCal_LoadSettings(&loaded)&&loaded.learned_scale_centi==expected&&!loaded.height_saved);
 current_adc_raw=0;
 puts("PASS: taught scale/provenance, soft-limit bypass with current/lease, count-anchored reference, actual low/high wizard, correction gate, NVM/reboot, cancellation and combined test jogging");
}
'''
if __name__=='__main__':
 source=fixture.replace('int main(void){','int calibration_suite_main(void){')
 source=source.replace('void HAL_Delay(uint32_t ms){','static void simulate(void);\nvoid HAL_Delay(uint32_t ms){').replace('++tick;host_adc_tick();Motor_Tick1ms(tick);Encoder_Tick1ms(tick);','++tick;simulate();host_adc_tick();Motor_Tick1ms(tick);Encoder_Tick1ms(tick);')
 source=source.replace('void ILI9341_DrawStringNoDMA(', 'static void cal_glyph(uint16_t,uint16_t,const char*);\nvoid ILI9341_DrawStringNoDMA(')
 source=source.replace('    if(label_override)label_override(s);','    cal_glyph(x,y,s);\n    if(label_override)label_override(s);')
 source=source.replace('void ILI9341_FillRect(', 'static void cal_clear(uint16_t,uint16_t,uint16_t,uint16_t);\nvoid ILI9341_FillRect(')
 source=source.replace('    assert(x+w<=320 && y+h<=240);','    assert(x+w<=320 && y+h<=240);cal_clear(x,y,w,h);')
 run_test(source+extra)
