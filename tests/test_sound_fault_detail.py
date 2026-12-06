"""Independent audio threshold and sound-specific first-fault snapshots, including note tails."""
from test_touch_calibration import fixture,run_test
from test_motor_sound import sound_mock,extra
helpers=extra[:extra.index('int main(void){')]
main=r'''
static MotorFaultDetail detail(void){MotorFaultDetail d;Motor_ReadFaultDetail(&d);return d;}
int main(void){
 _Static_assert(sizeof(MotorFaultDetail)==28,"Snapshot padding reused, no new RAM block");
 /* Motion P3=1.2 A must not reduce the independent default3-A sound ceiling. */
 setup();cfg.raise_current_da=cfg.lower_current_da=12;Motor_Configure(&cfg);adc_mode=6;
 MotorSound_Notify(MOTOR_SOUND_INVALID);MotorSound_Service(false);advance(700,true);
 assert(!Motor_GetFault()&&stats().completed[0]==1&&starts==2&&!detail().reason);
 /* The same waveform can be cut off at an explicitly chosen1.2-A sound limit. */
 setup();cfg.sound_current_da=12;Motor_Configure(&cfg);adc_mode=6;
 MotorSound_Notify(MOTOR_SOUND_INVALID);MotorSound_Service(false);advance(700,true);
 MotorFaultDetail d=detail();assert(Motor_GetFault()==MOTOR_FAULT_CURRENT&&!wave);
 assert(d.reason==MOTOR_FAULT_CURRENT&&d.sound_event==MOTOR_SOUND_INVALID&&d.sound_note==1&&!d.point);
 assert(d.current_valid&&!d.clipped&&d.milliamps==1801&&d.limit_milliamps==1200&&d.elapsed_ms>=40&&d.elapsed_ms<55);
 assert(Motor_ResetFault());MotorFaultDetail kept=detail();assert(!memcmp(&d,&kept,sizeof d));
 /* Immediate2x cutoff preserves the exact triggering estimate and threshold. */
 setup();cfg.sound_current_da=12;Motor_Configure(&cfg);adc_mode=4;
 MotorSound_Notify(MOTOR_SOUND_TARGET);MotorSound_Service(false);advance(700,true);
 d=detail();assert(d.sound_event==MOTOR_SOUND_TARGET&&d.sound_note==1&&d.milliamps>5000&&d.current_valid&&d.limit_milliamps==1200&&d.elapsed_ms<10);
 /* Clipping and acquisition errors must not fabricate a numeric current. */
 setup();adc_mode=2;MotorSound_Notify(MOTOR_SOUND_SAVED);MotorSound_Service(false);advance(700,true);
 d=detail();assert(d.reason==MOTOR_FAULT_SENSE&&d.sound_note==1&&d.sound_event==MOTOR_SOUND_SAVED&&d.clipped&&!d.current_valid);
 setup();adc_mode=3;MotorSound_Notify(MOTOR_SOUND_SAVED);MotorSound_Service(false);advance(700,true);
 d=detail();assert(d.reason==MOTOR_FAULT_SENSE&&d.sound_note&&!d.current_valid&&!d.clipped);
 setup();clip_after_stop=true;MotorSound_Notify(MOTOR_SOUND_SAVED);MotorSound_Service(false);advance(700,true);
 d=detail();assert(d.clipped&&d.sound_note>=1&&d.sound_note<=2&&!d.current_valid);
 /* The8-A ceiling remains a shutdown limit, including at the maximum duty. */
 setup();cfg.sound_current_da=80;cfg.sound_duty_pct=20;Motor_Configure(&cfg);adc_mode=7;
 MotorSound_Notify(MOTOR_SOUND_TARGET);MotorSound_Service(false);advance(700,true);
 d=detail();assert(Motor_GetFault()==MOTOR_FAULT_CURRENT&&d.limit_milliamps==8000&&d.milliamps>8000&&!wave);
 setup();cfg.sound_current_da=80;cfg.sound_duty_pct=20;Motor_Configure(&cfg);adc_mode=2;
 MotorSound_Notify(MOTOR_SOUND_TARGET);MotorSound_Service(false);advance(700,true);
 assert(Motor_GetFault()==MOTOR_FAULT_SENSE&&detail().clipped&&!wave);
 uint32_t v;Settings_Default(&cfg);assert(cfg.sound_current_da==30);
 assert(Settings_Parse(SET_SOUND_CURRENT,"1.2",&v)&&v==12&&Settings_Set(&cfg,SET_SOUND_CURRENT,v));
 assert(!Settings_Parse(SET_SOUND_CURRENT,"0",&v)&&!Settings_Parse(SET_SOUND_CURRENT,"8.1",&v));
 assert(!Settings_InputAllowed(SET_SOUND_CURRENT,"8.1")&&Settings_InputAllowed(SET_SOUND_CURRENT,"8.0"));
 puts("PASS: independent3-A default versus motion1.2 A, explicit audio1.2-A fault, once-only snapshot, mean/limit/note, Reset retention and clipped/no-data tails");
}
'''
if __name__=='__main__':
 source=fixture.replace('int main(void){','int calibration_suite_main(void){').replace('static bool motor_output;', 'static bool wave;\nstatic unsigned wave_result;\nstatic bool motor_output;')
 source=source.replace('void MotorIO_Off(void){','void MotorIO_Off(void){wave=false;if(wave_result==0)wave_result=3;')
 backend=sound_mock.replace('static bool wave,','static bool ').replace('wave_result=3;','wave_result;').replace('adc_mode==4&&adc_tag?2800:0','adc_mode==7&&adc_tag?4050:adc_mode==6&&adc_tag?900:adc_mode==4&&adc_tag?2800:0')
 run_test(source+backend+helpers+main, diagnostics=True)
