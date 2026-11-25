#ifndef MOTOR_CONTROL_H
#define MOTOR_CONTROL_H
#include <stdbool.h>
#include <stdint.h>

#define MOTOR_PWM_HZ 15000U
#define MOTOR_PWM_COUNTS 10000U
#define MOTOR_SETUP_MS 2U
#define MOTOR_REVERSE_MS 250U
#define MOTOR_COMMAND_LEASE_MS 50U

typedef enum { MOTOR_STOP, MOTOR_RAISE, MOTOR_LOWER } MotorDirection;
typedef enum {
    MOTOR_STOPPED, MOTOR_STARTING, MOTOR_RAISING, MOTOR_LOWERING,
    MOTOR_REVERSING, MOTOR_FAULT
} MotorState;
typedef enum {
    MOTOR_FAULT_NONE, MOTOR_FAULT_TIMEOUT, MOTOR_FAULT_CLOCK, MOTOR_FAULT_EMERGENCY
} MotorFault;

typedef struct {
    MotorState state;
    MotorFault fault;
    MotorDirection command, direction;
    unsigned duty_percent; /* Applied PWM duty; zero during setup/reversal/stop. */
} MotorStatus;

typedef enum { MOTOR_CURRENT_UNAVAILABLE, MOTOR_CURRENT_OFF, MOTOR_CURRENT_VALID,
               MOTOR_CURRENT_CLIPPED } MotorCurrentState;
typedef struct {
    MotorCurrentState state;
    uint32_t milliamps;
    uint16_t adc_raw;
} MotorCurrent;
/* Diagnostic estimate: 820-ohm R11, nominal VNH7070 K=1540 and VDDA=3300 mV. */
#define MOTOR_CURRENT_SENSE_OHMS 820U
#define MOTOR_CURRENT_RATIO 1540U
#define MOTOR_CURRENT_VDDA_MV 3300U
void Motor_CurrentInit(void);
void Motor_ReadCurrent(MotorCurrent *current);
void Motor_ReadStatus(MotorStatus *status);
/* Initialize only after MX_GPIO_Init. No output is enabled by initialization. */
void Motor_Init(void);
/* Renew only from a fresh validated reading of a held manual-control button. Zero percent means stop. */
void Motor_Request(MotorDirection direction, unsigned percent);
/* Stop before changing physical polarity; logical speeds/directions stay the same. */
void Motor_SetReversed(bool reversed);
void Motor_Stop(void);
/* A real release acknowledges a timeout; a fresh press is then required. */
void Motor_Release(void);
void Motor_EmergencyStop(void);
/* Called from SysTick after HAL_IncTick; no display/SPI calls or delays. */
void Motor_Tick1ms(uint32_t now);
MotorState Motor_GetState(void);
MotorFault Motor_GetFault(void);
#endif

