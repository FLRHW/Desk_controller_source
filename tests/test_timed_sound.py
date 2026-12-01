"""Native sound scheduler remains safe and usable without an encoder in timed mode."""
from test_touch_calibration import fixture,run_test
from test_motor_sound import sound_mock,extra
helpers=extra[:extra.index('int main(void){')]
main=r'''
int main(void){
 tick=0;current_adc_ok=true;current_adc_raw=0;Motor_Init();Motor_CurrentInit();Settings_Default(&cfg);
 cfg.timed.mode=1;cfg.raise_current_da=cfg.lower_current_da=80;Motor_Configure(&cfg);MotorSound_Init(prepare_sound);
 EncoderSnapshot e;Encoder_Read(&e);assert(!e.ready);
 adc_mode=1;MotorSound_Notify(MOTOR_SOUND_SAVED);MotorSound_Service(false);advance(1000,true);
 assert(starts==2&&!Motor_GetFault()&&stats().completed[MOTOR_SOUND_SAVED]==1&&stats().off_clipped);
 adc_mode=2;MotorSound_Notify(MOTOR_SOUND_TARGET);MotorSound_Service(false);advance(500,true);
 assert(Motor_GetFault()==MOTOR_FAULT_SENSE&&!wave&&!MotorSound_Busy());
 puts("PASS: no-encoder timed sound completion, tagged off clips and active-clipping hard fault");
}
'''
if __name__=='__main__':
 source=fixture.replace('int main(void){','int calibration_suite_main(void){').replace('static bool motor_output;', 'static bool wave;\nstatic unsigned wave_result;\nstatic bool motor_output;')
 source=source.replace('void MotorIO_Off(void){','void MotorIO_Off(void){wave=false;if(wave_result==0)wave_result=3;')
 backend=sound_mock.replace('static bool wave,','static bool ').replace('wave_result=3;','wave_result;')
 run_test(source+backend+helpers+main, diagnostics=True)
