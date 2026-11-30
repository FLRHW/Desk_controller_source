"""Production (diagnostics disabled) mute gating and active ownership cleanup."""
from test_touch_calibration import fixture, run_test
from test_motor_sound import sound_mock, extra
prefix=extra[:extra.index('static MotorSoundStatus stats(')]
main=r'''
int main(void){
 setup();assert(!cfg.sound_muted);
 cfg.sound_muted=1;Motor_Configure(&cfg);
 for(unsigned e=0;e<4;++e){MotorSound_Notify(e);advance(1400,true);assert(!MotorSound_Busy()&&!wave&&!starts);}
 Motor_Request(MOTOR_RAISE,50);advance(10,true);assert(motor_output&&!wave);Motor_Stop();
 cfg.sound_muted=0;Motor_Configure(&cfg);MotorSound_Notify(MOTOR_SOUND_SAVED);MotorSound_Service(false);
 advance(255,true);assert(wave&&starts==1);
 cfg.sound_muted=1;Motor_Configure(&cfg);assert(!wave);advance(5,true);assert(!MotorSound_Busy()&&restore_count==1);
 MotorSound_Notify(MOTOR_SOUND_TARGET);advance(1400,true);assert(starts==1);
 cfg.sound_muted=0;Motor_Configure(&cfg);MotorSound_Notify(MOTOR_SOUND_TARGET);MotorSound_Service(false);
 advance(1400,true);assert(starts==4&&!wave&&!MotorSound_Busy()&&!Motor_GetFault());
 puts("PASS: production mute gates every event, motion remains available, disable cancels/drains active sound, re-enable plays normally");
}
'''
if __name__=='__main__':
 source=fixture.replace('int main(void){','int calibration_suite_main(void){')
 source=source.replace('static bool motor_output;', 'static bool wave;\nstatic unsigned wave_result;\nstatic bool motor_output;')
 source=source.replace('void MotorIO_Off(void){','void MotorIO_Off(void){wave=false;if(wave_result==0)wave_result=3;')
 backend=sound_mock.replace('static bool wave,','static bool ').replace('wave_result=3;','wave_result;')
 run_test(source+backend+prefix+main)
