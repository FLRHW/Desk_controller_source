#ifndef MOTOR_IO_H
#define MOTOR_IO_H
#include "motor_control.h"
bool MotorIO_Init(void);
bool MotorIO_CurrentInit(void);
/* Beep-only single conversion path; do not mix with continuous reads. */
bool MotorIO_CurrentInitSingle(void);
bool MotorIO_ReadCurrentSample(bool (*is_active)(void), uint16_t *raw, bool *active);
bool MotorIO_ReadCurrent(uint16_t *raw, bool *clipped);
/* Grounded physical BOT/TOP pins: bit0 BOT, bit1 TOP; controller decodes NO/NC. */
uint8_t MotorIO_Limits(void);
void MotorIO_Off(void);
void MotorIO_Direction(MotorDirection direction);
void MotorIO_PWM(unsigned percent);
uint32_t MotorIO_Millis(void);
uint32_t MotorIO_Lock(void);
void MotorIO_Unlock(uint32_t saved);
#endif

