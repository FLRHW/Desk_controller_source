"""Production stepped ceilings, bounded development exceptions and fresh sample supervision."""
from test_touch_calibration import fixture,run_test
extra=r'''
static DeviceSettings cfg;
static void setup(void){
 tick=0;physical_limits=0;current_adc_ok=true;current_adc_clipped=false;current_adc_raw=0;host_adc_enabled=false;
 Motor_Init();Encoder_Init();Motor_CurrentInit();Settings_Default(&cfg);
 cfg.raise_current_da=cfg.lower_current_da=10;
 cfg.envelope[0]=(CurrentEnvelope){.current_da={40,20},.time_ms={10,50}};
 cfg.envelope[1]=(CurrentEnvelope){.current_da={30,15},.time_ms={5,20}};
 Motor_Configure(&cfg);
}
static void start(MotorDirection d){
 for(unsigned i=0;i<4&&!motor_output;++i){Motor_Request(d,95);++tick;Motor_Tick1ms(tick);}
 assert(motor_output&&!Motor_GetFault());
}
static void sample_ms(unsigned n,uint16_t raw){
 while(n--){++tick;Motor_Request(motor_direction,95);for(unsigned i=0;i<4;++i)Motor_CurrentSample(raw,true);Motor_Tick1ms(tick);Motor_Service();}
}
int main(void){
 setup();start(MOTOR_RAISE);
 sample_ms(9,1800);assert(!Motor_GetFault()); /*3.60A below4A with620ohm. */
 sample_ms(1,900);assert(!Motor_GetFault()); /*T1 now2A. */
 sample_ms(39,900);assert(!Motor_GetFault());
 sample_ms(1,700);assert(Motor_GetFault()==MOTOR_FAULT_CURRENT&&!motor_output); /*T2 now1A. */
 setup();start(MOTOR_RAISE);sample_ms(10,2000);assert(Motor_GetFault()==MOTOR_FAULT_CURRENT);
 setup();start(MOTOR_LOWER);sample_ms(4,1300);assert(!Motor_GetFault());sample_ms(1,1100);assert(Motor_GetFault()==MOTOR_FAULT_CURRENT);
 /* Unlimited does not implicitly ignore active clipping. */
 setup();cfg.envelope[0].current_da[0]=0;Motor_Configure(&cfg);start(MOTOR_RAISE);
 Motor_CurrentSample(4095,true);assert(Motor_GetFault()==MOTOR_FAULT_SENSE);
 /* Explicit exception records clipping; reset at T1, not on repeated requests. */
 setup();cfg.envelope[0].current_da[0]=0;cfg.startup_clip_flags=1;Motor_Configure(&cfg);start(MOTOR_RAISE);
 sample_ms(9,4095);assert(!Motor_GetFault());MotorCurrent c;Motor_ReadCurrent(&c);assert(c.startup_clipped);
 sample_ms(1,4095);assert(Motor_GetFault()==MOTOR_FAULT_SENSE&&!motor_output);
 /* Finite ceiling still applies if clipping is allowed. */
 setup();cfg.startup_clip_flags=1;Motor_Configure(&cfg);start(MOTOR_RAISE);
 sample_ms(1,4095);assert(Motor_GetFault()==MOTOR_FAULT_CURRENT);
 /* Conversion failure is never bypassed. */
 setup();cfg.envelope[0].current_da[0]=0;cfg.startup_clip_flags=1;Motor_Configure(&cfg);start(MOTOR_RAISE);
 Motor_CurrentSample(4096,true);assert(Motor_GetFault()==MOTOR_FAULT_SENSE);
 /* An off-state sample cannot create an active clipping trip or renew freshness. */
 setup();start(MOTOR_RAISE);Motor_CurrentSample(4095,false);assert(!Motor_GetFault());
 tick+=2;Motor_Tick1ms(tick);assert(Motor_GetFault()==MOTOR_FAULT_SENSE&&!motor_output);
 /* Active sample finishing after STOP retains its protection classification. */
 setup();start(MOTOR_RAISE);Motor_Stop();Motor_CurrentSample(4095,true);assert(Motor_GetFault()==MOTOR_FAULT_SENSE);
 /* Sliding4-sample average and immediate individual clipping. */
 setup();start(MOTOR_RAISE);
 for(unsigned i=0;i<3;++i){Motor_CurrentSample(3000,true);}
 assert(!Motor_GetFault());
 Motor_CurrentSample(3000,true);assert(Motor_GetFault()==MOTOR_FAULT_CURRENT);
 setup();start(MOTOR_RAISE);Motor_CurrentSample(4095,true);assert(Motor_GetFault()==MOTOR_FAULT_SENSE);
 /* Exception is direction-specific and physical switches still stop. */
 setup();cfg.envelope[0].current_da[0]=0;cfg.startup_clip_flags=1;Motor_Configure(&cfg);start(MOTOR_LOWER);
 Motor_CurrentSample(4095,true);assert(Motor_GetFault()==MOTOR_FAULT_SENSE);
 setup();cfg.envelope[0].current_da[0]=0;cfg.startup_clip_flags=1;Motor_Configure(&cfg);start(MOTOR_RAISE);
 physical_limits=2;++tick;Motor_Tick1ms(tick);assert(!motor_output&&!Motor_GetFault());
 /* Same stage selection across tick wrap. */
 setup();tick=UINT32_MAX-8;Motor_Configure(&cfg);start(MOTOR_RAISE);sample_ms(10,2000);assert(Motor_GetFault()==MOTOR_FAULT_CURRENT);
 uint32_t v;Settings_Default(&cfg);
 assert(Settings_Parse(SET_RAISE_I1,"0",&v)&&v==0);
 assert(!Settings_Parse(SET_RAISE_I2,"0",&v));
 assert(Settings_Parse(SET_LOWER_T2,"5000",&v)&&v==5000);
 assert(!Settings_InputAllowed(SET_RAISE_T1,"5001"));
 assert(Settings_Set(&cfg,SET_RAISE_I1,0)&&Settings_Error(&cfg));
 assert(Settings_Set(&cfg,SET_RAISE_T1,10)&&Settings_Error(&cfg));
 assert(Settings_Set(&cfg,SET_RAISE_T2,50)&&!Settings_Error(&cfg));
 cfg.startup_clip_flags=4;assert(Settings_Error(&cfg));
 puts("PASS: all3 timed constant stages, both directions, Unlimited versus clip exception, expiry, tagged stop,4-sample cutoff, no stale-data renewal, physical limits, malformed ADC, wrap and validation");
}
'''
if __name__=='__main__':run_test(fixture.replace('int main(void){','int calibration_suite_main(void){')+extra)
