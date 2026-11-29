"""Full-span proportional preset budget, margin, measured startup and independent guards."""
from test_touch_calibration import fixture,run_test
extra=r'''
static DeviceSettings cfg;
static void setup(unsigned seconds,uint32_t start){
 tick=start;physical_limits=0;current_adc_ok=true;current_adc_clipped=false;current_adc_raw=0;
 Motor_Init();Encoder_Init();Motor_CurrentInit();Settings_Default(&cfg);
 assert(Settings_Set(&cfg,SET_MAX_RUN_TIME,seconds));
 assert(Settings_Set(&cfg,SET_ENCODER_SCALE,SETTINGS_SCALE_MAX_CENTI));
 cfg.raise_current_da=cfg.lower_current_da=50;Motor_Configure(&cfg);assert(Motor_SetHeight(0));
}
static void advance(unsigned ms,bool service,bool manual,bool edges){while(ms--){
 if(manual)Motor_Request(MOTOR_RAISE,50);
 if(edges){MotorStatus s;Motor_ReadStatus(&s);encoder_counter=(uint16_t)(encoder_counter+(s.command==MOTOR_LOWER?-1:1));}
 ++tick;Encoder_Tick1ms(tick);host_adc_tick();Motor_Tick1ms(tick);if(service)Motor_Service();
}}
static void cutoff(unsigned allowance){
 advance(allowance-1,true,false,true);assert(Motor_MovingTo()&&!Motor_GetFault());
 advance(1,true,false,true);assert(!motor_output&&!Motor_MovingTo()&&Motor_GetFault()==MOTOR_FAULT_RUN_TIME);
}
int main(void){
 Settings_Default(&cfg);assert(cfg.max_run_seconds==120&&Settings_Error(&cfg)==NULL);
 uint32_t v;assert(Settings_Parse(SET_MAX_RUN_TIME,"1",&v)&&v==1);assert(Settings_Parse(SET_MAX_RUN_TIME,"3600",&v)&&v==3600);
 const char*bad[]={"0","3601","36000","1.5","-1"};for(unsigned i=0;i<5;++i)assert(!Settings_Parse(SET_MAX_RUN_TIME,bad[i],&v));
 assert(!Settings_InputAllowed(SET_MAX_RUN_TIME,"36000"));assert(!Settings_Set(&cfg,SET_MAX_RUN_TIME,0));assert(!Settings_Set(&cfg,SET_MAX_RUN_TIME,3601));
 /* Whole span includes10% margin plus actual three-tick initial startup. */
 for(unsigned i=0;i<3;++i){unsigned seconds[]={1,120,3600};setup(seconds[i],0);assert(Motor_MoveTo(180));cutoff(seconds[i]*1100U+3U);}
 setup(1,UINT32_MAX-500U);assert(Motor_MoveTo(180));cutoff(1103);
 /*100 s for180cm means18cm gets11 s. Physical calibration bounds are irrelevant. */
 setup(100,0);cfg.cal_valid=1;cfg.cal_low_cm=0;cfg.cal_high_cm=180;cfg.learned_scale_centi=cfg.counts_per_cm_centi;
 cfg.min_cm=20;cfg.max_cm=100;cfg.memory_cm[0]=40;cfg.memory_cm[1]=60;cfg.memory_cm[2]=80;
 Motor_Configure(&cfg);assert(Motor_SetHeight(20));assert(Motor_MoveTo(28));cutoff(11003);
 /* Lower direction uses same proportional distance, plus actual reversal wait. */
 setup(1,0);assert(Motor_SetHeight(90));Motor_Request(MOTOR_LOWER,50);advance(4,true,false,false);Motor_Stop();
 assert(Motor_SetHeight(0));assert(Motor_MoveTo(180));cutoff(1100+MOTOR_REVERSE_MS+MOTOR_SETUP_MS);
 setup(1,0);assert(Motor_SetHeight(90));Motor_Request(MOTOR_LOWER,50);advance(4,true,false,false);Motor_Stop();
 advance(100,true,false,false);assert(Motor_SetHeight(0));assert(Motor_MoveTo(180));cutoff(1100+150+MOTOR_SETUP_MS);
 /* Ramp budget is added once, measured from setup completion even with zero PWM. */
 setup(1,0);cfg.ramp_up_ds=50;Motor_Configure(&cfg);assert(Motor_MoveTo(180));cutoff(1100+5000+3);
 /* Very short move retains subsecond precision and can energize for one tick. */
 setup(1,0);cfg.counts_per_cm_centi=10000;Motor_Configure(&cfg);assert(Motor_RestoreHeight(99));assert(Motor_MoveTo(1));
 advance(3,true,false,false);assert(motor_output&&Motor_MovingTo());advance(1,true,false,false);assert(Motor_GetFault()==MOTOR_FAULT_RUN_TIME&&!motor_output);
 /* Fractional start position is measured in counts, not rounded whole cm. */
 setup(120,0);cfg.counts_per_cm_centi=10000;Motor_Configure(&cfg);assert(Motor_SetHeight(0));encoder_counter=1;Encoder_Tick1ms(tick);
 assert(Motor_MoveTo(1));advance(728,true,false,false);assert(Motor_MovingTo());advance(1,true,false,false);assert(Motor_GetFault()==MOTOR_FAULT_RUN_TIME);
 /* Slight overtravel may return inward; no clipping ratio to a whole span. */
 setup(100,0);cfg.min_cm=20;cfg.max_cm=100;cfg.memory_cm[0]=40;cfg.memory_cm[1]=60;cfg.memory_cm[2]=80;Motor_Configure(&cfg);
 assert(Motor_RestoreHeight(11000));assert(Motor_MoveTo(100));cutoff(13750+3);
 /* Already-reached targets never drive and do not need current or a budget. */
 setup(1,0);assert(Motor_MoveTo(0)&&!Motor_MovingTo()&&!motor_output);
 /* Manual scope, stalled foreground, current and progress guards stay independent. */
 setup(1,0);advance(2000,true,true,true);assert(motor_output&&!Motor_GetFault());Motor_Stop();
 setup(3600,0);assert(Motor_MoveTo(180));advance(60,false,false,true);assert(Motor_GetFault()==MOTOR_FAULT_TIMEOUT&&!motor_output);
 setup(100,0);assert(Motor_MoveTo(180));advance(1100,true,false,false);assert(Motor_GetFault()==MOTOR_FAULT_STALL);
 setup(100,0);cfg.raise_current_da=1;Motor_Configure(&cfg);current_adc_raw=1000;assert(Motor_MoveTo(180));advance(50,true,false,true);assert(Motor_GetFault()==MOTOR_FAULT_CURRENT);
 puts("PASS: proportional distance/configured span,10% margin, exact1/120/3600 full-time cutoffs, subsecond/fractional starts, actual reversal/startup+ramp, overtravel, tick wrap and independent guards");
}
'''
if __name__=='__main__':run_test(fixture.replace('int main(void){','int calibration_suite_main(void){')+extra)
