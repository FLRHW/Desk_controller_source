"""Timed height follows production TIM2/TIM6 taper, without relying on encoder snapshots."""
from test_user_stop_backend import helpers,extra
from test_fault_restart_backend import run_backend
prefix=extra[:extra.index('int main(void){')]
main=r'''
static int32_t height(void){int32_t h;assert(Motor_GetHeight(&h));return h;}
int main(void){
 setup(80);cfg.timed.mode=1;cfg.timed.high_cm=180;cfg.timed.area[0]=cfg.timed.area[1]=1000000;
 Settings_TimedProfile(&cfg,true);encoder_ok=false;Motor_Configure(&cfg);assert(Motor_SetHeight(90));
 manual(MOTOR_RAISE);int32_t before=height();Motor_UserStop();phases=0;
 for(unsigned i=0;i<200;++i){encoder_epoch++;count+=100;quarter();}
 assert(!output()&&!Motor_GetFault()&&height()>before&&height()<before+100);
 int32_t stopped=height();advance(100,false);assert(height()==stopped);
 manual(MOTOR_RAISE);Motor_UserStop();phases=0;injected_raw=4095;quarter();assert(!output()&&Motor_GetFault()==MOTOR_FAULT_SENSE);
 puts("PASS: timed applied-duty height includes actual50ms taper, ignores encoder faults/counts, stays still after OFF and keeps clipping hard-stop");
}
'''
if __name__=='__main__':run_backend(helpers+prefix+main)
