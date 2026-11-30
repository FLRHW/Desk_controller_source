"""Cached current comes from IRQ samples; no startup exclusion or foreground ADC read."""
from test_touch_calibration import fixture,run_test
extra=r'''
static void hold(unsigned duration){for(unsigned i=0;i<duration;++i){Motor_Request(MOTOR_RAISE,50);++tick;host_adc_tick();Motor_Tick1ms(tick);}}
int main(void){
 Motor_Init();MotorCurrent c;Motor_ReadCurrent(NULL);Motor_ReadCurrent(&c);assert(c.state==MOTOR_CURRENT_UNAVAILABLE);
 Motor_CurrentInit();Motor_ReadCurrent(&c);assert(c.state==MOTOR_CURRENT_OFF);
 current_adc_raw=1000;hold(4);Motor_ReadCurrent(&c);
 assert(c.state==MOTOR_CURRENT_VALID&&c.milliamps==2002&&c.adc_raw==1000);
 /* Cached reads do not initiate or replace acquisition. */
 current_adc_raw=0;Motor_ReadCurrent(&c);assert(c.adc_raw==1000);
 host_adc_tick();Motor_ReadCurrent(&c);assert(c.state==MOTOR_CURRENT_VALID&&!c.milliamps);
 Motor_Stop();Motor_ReadCurrent(&c);assert(c.state==MOTOR_CURRENT_OFF&&!motor_output);
 Motor_SetReversed(true);hold(260);Motor_ReadCurrent(&c);
 assert(c.state==MOTOR_CURRENT_VALID&&motor_direction==MOTOR_LOWER);
 current_adc_clipped=true;host_adc_tick();assert(Motor_GetFault()==MOTOR_FAULT_SENSE&&!motor_output);
 Motor_Init();Motor_CurrentInit();current_adc_clipped=false;current_adc_raw=4096;hold(4);
 assert(Motor_GetFault()==MOTOR_FAULT_SENSE&&!motor_output);
 Motor_Init();current_adc_ok=false;Motor_CurrentInit();Motor_ReadCurrent(&c);assert(c.state==MOTOR_CURRENT_UNAVAILABLE);
 puts("PASS: IRQ current scaling/cache, no startup exclusion, zero, clipping, ADC failure and reversed physical polarity");
}
'''
if __name__=='__main__':run_test(fixture.replace('int main(void){','int calibration_suite_main(void){')+extra)
