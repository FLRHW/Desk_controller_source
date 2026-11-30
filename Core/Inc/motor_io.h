#ifndef MOTOR_IO_H
#define MOTOR_IO_H
#include "motor_control.h"
bool MotorIO_Init(void);
bool MotorIO_CurrentInit(void);
bool MotorIO_ReadCurrent(uint16_t *raw, bool *clipped);
void MotorIO_MotionCurrentStart(void);
/* Timer-paced stop ramps; hard stops always win. */
bool MotorIO_CurrentRampStart(void); /*1ms ordinary overcurrent. */
bool MotorIO_StopRampStart(unsigned milliseconds); /*1 or50ms. */
unsigned MotorIO_StopRampDuty(void);
bool MotorIO_CurrentRampActive(void);
void MotorIO_CurrentTimerIRQ(void);
/* Grounded physical BOT/TOP pins: bit0 BOT, bit1 TOP; controller decodes NO/NC. */
uint8_t MotorIO_Limits(void);
void MotorIO_Off(void);
void MotorIO_Direction(MotorDirection direction);
void MotorIO_PWM(unsigned percent);
uint32_t MotorIO_Millis(void);
uint32_t MotorIO_Lock(void);
void MotorIO_Unlock(uint32_t saved);
/* IRQ-driven, bench-tested PWM2 bipolar waveform; no four-state drive. */
bool MotorIO_SoundAvailable(void);
void MotorIO_SoundDirection(void);
void MotorIO_SoundStart(unsigned hz, unsigned ms, unsigned duty);
unsigned MotorIO_SoundResult(void); /* 0 running,1 full cycles done,2 timing,3 stopped */
void MotorIO_SoundRestore(void);
void MotorIO_SoundIRQ(void);
bool MotorIO_SoundSampleStart(void);
void MotorIO_SoundADCIRQ(void);
/* Individual acquisition-start-tagged conversion, never waits.
 * 1 sample ready,0 pending,-1 error,2 idle (when start=false). */
int MotorIO_CurrentPoll(uint16_t *raw, bool *active, bool start);
#endif

