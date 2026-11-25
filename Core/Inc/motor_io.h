#ifndef MOTOR_IO_H
#define MOTOR_IO_H
#include "motor_control.h"
bool MotorIO_Init(void);
bool MotorIO_CurrentInit(void);
bool MotorIO_ReadCurrent(uint16_t *raw, bool *clipped);
void MotorIO_Off(void);
void MotorIO_Direction(MotorDirection direction);
void MotorIO_PWM(unsigned percent);
uint32_t MotorIO_Millis(void);
uint32_t MotorIO_Lock(void);
void MotorIO_Unlock(uint32_t saved);
#endif

