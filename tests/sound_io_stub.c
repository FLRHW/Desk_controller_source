/* Only linked by host tests without the real TIM2/ADC backend. New sound tests
 * override these weak seams; production does not compile this file. */
#include "motor_io.h"
#include "device_settings.h"
#define WEAK __attribute__((weak))
WEAK void MotorIO_MotionCurrentStart(void){}
WEAK bool MotorIO_CurrentRampStart(void){return false;}
WEAK bool MotorIO_StopRampStart(unsigned ms){return false;}
WEAK unsigned MotorIO_StopRampDuty(void){return 0;}
WEAK bool MotorIO_CurrentRampActive(void){return false;}
WEAK bool MotorIO_SoundAvailable(void){return false;}
WEAK void MotorIO_SoundDirection(void){}
WEAK void MotorIO_SoundStart(unsigned f,unsigned ms,unsigned duty){}
WEAK unsigned MotorIO_SoundResult(void){return 3;}
WEAK void MotorIO_SoundRestore(void){}
WEAK int MotorIO_CurrentPoll(uint16_t *r,bool *a,bool start){return 2;}

WEAK bool MotorIO_SoundSampleStart(void){return false;}

WEAK void Settings_TimedProfile(DeviceSettings *s,bool accept){}
