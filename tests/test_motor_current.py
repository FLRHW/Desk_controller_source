"""Exercise current conversion and reject stale/clipped/unavailable readings."""
from test_touch_calibration import fixture,run_test
extra=r'''
static void hold(unsigned duration){for(unsigned i=0;i<duration;++i){Motor_Request(MOTOR_RAISE,50);++tick;Motor_Tick1ms(tick);}}
static bool stop_during_read(uint16_t *raw,bool *clipped){*raw=1000;*clipped=false;Motor_Stop();return true;}
int main(void){
 Motor_Init();MotorCurrent c;Motor_ReadCurrent(NULL);Motor_ReadCurrent(&c);assert(c.state==MOTOR_CURRENT_UNAVAILABLE);
 Motor_CurrentInit();Motor_ReadCurrent(&c);assert(c.state==MOTOR_CURRENT_OFF);
 current_adc_raw=1000;hold(4);Motor_ReadCurrent(&c);assert(c.state==MOTOR_CURRENT_UNAVAILABLE);
 hold(15);Motor_ReadCurrent(&c);assert(c.state==MOTOR_CURRENT_VALID&&c.milliamps==1513&&c.adc_raw==1000);
 current_adc_raw=0;Motor_ReadCurrent(&c);assert(c.state==MOTOR_CURRENT_VALID&&!c.milliamps);
 current_adc_clipped=true;Motor_ReadCurrent(&c);assert(c.state==MOTOR_CURRENT_CLIPPED);
 current_adc_clipped=false;current_adc_raw=4096;Motor_ReadCurrent(&c);assert(c.state==MOTOR_CURRENT_UNAVAILABLE);
 current_adc_raw=1000;current_adc_ok=false;Motor_ReadCurrent(&c);assert(c.state==MOTOR_CURRENT_UNAVAILABLE);
 current_adc_ok=true;current_read_override=stop_during_read;Motor_ReadCurrent(&c);assert(c.state==MOTOR_CURRENT_OFF&&!motor_output);
 current_read_override=NULL;Motor_SetReversed(true);hold(300);Motor_ReadCurrent(&c);
 assert(c.state==MOTOR_CURRENT_VALID&&c.milliamps==1513&&motor_direction==MOTOR_LOWER);
 current_adc_ok=false;Motor_CurrentInit();Motor_ReadCurrent(&c);assert(c.state==MOTOR_CURRENT_UNAVAILABLE);
 puts("PASS: current scaling/rounding, startup settle, zero, clipping, ADC failure, stop-during-read rejection and reversed physical motor polarity");
}
'''
if __name__=='__main__':
 source=fixture.replace('int main(void){','int calibration_suite_main(void){')
 source=source.replace('static uint16_t current_adc_raw;', 'static bool (*current_read_override)(uint16_t *,bool *);\nstatic uint16_t current_adc_raw;')
 source=source.replace('    *raw=current_adc_raw;', '    if(current_read_override)return current_read_override(raw,clipped);\n    *raw=current_adc_raw;')
 run_test(source+extra)
