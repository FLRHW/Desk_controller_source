"""Persisted preset run-time range, exact tick cutoff, wraparound and manual scope."""
from test_touch_calibration import fixture, run_test
extra=r'''
static DeviceSettings cfg;
static void setup(unsigned seconds,uint32_t start){
 tick=start;current_adc_ok=true;current_adc_clipped=false;current_adc_raw=0;
 Motor_Init();Encoder_Init();Motor_CurrentInit();Settings_Default(&cfg);
 assert(Settings_Set(&cfg,SET_MAX_RUN_TIME,seconds));
 assert(Settings_Set(&cfg,SET_ENCODER_SCALE,SETTINGS_SCALE_MAX_CENTI));
 cfg.raise_current_da=cfg.lower_current_da=50;Motor_Configure(&cfg);assert(Motor_SetHeight(0));
}
static void advance(unsigned ms,bool service,bool manual){for(unsigned i=0;i<ms;++i){
 if(manual)Motor_Request(MOTOR_RAISE,50);
 ++tick;++encoder_counter;Encoder_Tick1ms(tick);Motor_Tick1ms(tick);
 if(service)Motor_Service();
}}
int main(void){
 Settings_Default(&cfg);assert(cfg.max_run_seconds==120&&Settings_Error(&cfg)==NULL);
 uint32_t v;assert(Settings_Parse(SET_MAX_RUN_TIME,"1",&v)&&v==1);
 assert(Settings_Parse(SET_MAX_RUN_TIME,"3600",&v)&&v==3600);
 for(unsigned i=0;i<5;++i){const char *bad[]={"0","3601","36000","1.5","-1"};assert(!Settings_Parse(SET_MAX_RUN_TIME,bad[i],&v));}
 assert(!Settings_InputAllowed(SET_MAX_RUN_TIME,"36000"));
 assert(!Settings_Set(&cfg,SET_MAX_RUN_TIME,0));assert(!Settings_Set(&cfg,SET_MAX_RUN_TIME,3601));
 for(unsigned i=0;i<3;++i){unsigned seconds[]={1,120,3600};setup(seconds[i],0);assert(Motor_MoveTo(180));
 advance(seconds[i]*1000U-1,true,false);assert(Motor_MovingTo()&&!Motor_GetFault());
 advance(1,true,false);assert(!motor_output&&!Motor_MovingTo()&&Motor_GetFault()==MOTOR_FAULT_RUN_TIME);
 }
 setup(1,UINT32_MAX-500U);assert(Motor_MoveTo(180));advance(999,true,false);assert(Motor_MovingTo());advance(1,true,false);assert(Motor_GetFault()==MOTOR_FAULT_RUN_TIME);
 setup(1,0);advance(2000,true,true);assert(motor_output&&!Motor_GetFault());Motor_Stop();
 setup(3600,0);assert(Motor_MoveTo(180));advance(60,false,false);assert(Motor_GetFault()==MOTOR_FAULT_TIMEOUT&&!motor_output);
 puts("PASS: run-time defaults/range/parser, exact 1/120/3600-second preset cutoffs, wraparound, manual exclusion and lease priority");
}
'''
if __name__=='__main__':
 run_test(fixture.replace('int main(void){','int calibration_suite_main(void){')+extra)
