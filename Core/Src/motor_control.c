#include "motor_control.h"
#include "motor_io.h"
#include <stddef.h>

static volatile bool initialized;
static bool direction_reversed, current_ready;
static volatile MotorState state;
static volatile MotorFault fault;
static MotorDirection requested, active, previous;
static unsigned duty, applied_duty;
static uint32_t renewed_at, stopped_at, prepared_at;

/* Caller holds the foreground lock, or runs in SysTick. Keep the previous
   direction and original stop time across repeated stop requests. */
static void stop_at(uint32_t now)
{
    MotorIO_Off();
    applied_duty = 0;
    if (active != MOTOR_STOP) stopped_at = now;
    active = MOTOR_STOP;
    if (fault == MOTOR_FAULT_NONE) state = MOTOR_STOPPED;
}

void Motor_Init(void)
{
    uint32_t key = MotorIO_Lock();
    initialized = false;
    direction_reversed = false; current_ready = false;
    requested = active = previous = MOTOR_STOP;
    duty = applied_duty = 0;
    renewed_at = stopped_at = prepared_at = MotorIO_Millis();
    fault = MotorIO_Init() ? MOTOR_FAULT_NONE : MOTOR_FAULT_CLOCK;
    MotorIO_Off();
    state = fault == MOTOR_FAULT_NONE ? MOTOR_STOPPED : MOTOR_FAULT;
    initialized = true;
    MotorIO_Unlock(key);
}

void Motor_SetReversed(bool reversed)
{
    uint32_t key = MotorIO_Lock();
    if (direction_reversed != reversed) {
        requested = MOTOR_STOP;
        if (initialized) stop_at(MotorIO_Millis());
        /* Re-express the previous physical polarity in the new logical frame,
           retaining stopped_at so an immediate restart still waits 250 ms. */
        if (previous != MOTOR_STOP)
            previous = previous == MOTOR_RAISE ? MOTOR_LOWER : MOTOR_RAISE;
        direction_reversed = reversed;
    }
    MotorIO_Unlock(key);
}

void Motor_Stop(void)
{
    uint32_t key = MotorIO_Lock();
    requested = MOTOR_STOP;
    if (initialized) stop_at(MotorIO_Millis());
    MotorIO_Unlock(key);
}

void Motor_Release(void)
{
    uint32_t key = MotorIO_Lock();
    requested = MOTOR_STOP;
    if (initialized) {
        stop_at(MotorIO_Millis());
        if (fault == MOTOR_FAULT_TIMEOUT) { fault = MOTOR_FAULT_NONE; state = MOTOR_STOPPED; }
    }
    MotorIO_Unlock(key);
}

void Motor_EmergencyStop(void)
{
    uint32_t key = MotorIO_Lock();
    requested = MOTOR_STOP;
    if (initialized) {
        stop_at(MotorIO_Millis());
        fault = MOTOR_FAULT_EMERGENCY;
        state = MOTOR_FAULT;
    }
    MotorIO_Unlock(key);
}

void Motor_Request(MotorDirection direction, unsigned percent)
{
    uint32_t key = MotorIO_Lock();
    if (initialized && fault == MOTOR_FAULT_NONE) {
        if (direction < MOTOR_STOP || direction > MOTOR_LOWER || percent > 100) {
            stop_at(MotorIO_Millis());
            requested = MOTOR_STOP; fault = MOTOR_FAULT_EMERGENCY; state = MOTOR_FAULT;
        } else if (direction == MOTOR_STOP || percent == 0) {
            requested = MOTOR_STOP;
            stop_at(MotorIO_Millis());
        } else {
            requested = direction; duty = percent; renewed_at = MotorIO_Millis();
        }
    }
    MotorIO_Unlock(key);
}

void Motor_Tick1ms(uint32_t now)
{
    if (!initialized || fault != MOTOR_FAULT_NONE) return;
    if (requested == MOTOR_STOP) { if (active != MOTOR_STOP) stop_at(now); return; }
    if ((uint32_t)(now - renewed_at) >= MOTOR_COMMAND_LEASE_MS) {
        stop_at(now);
        requested = MOTOR_STOP; fault = MOTOR_FAULT_TIMEOUT; state = MOTOR_FAULT;
        return;
    }
    if (active != MOTOR_STOP && active != requested) stop_at(now);
    if (active == MOTOR_STOP) {
        if (previous != MOTOR_STOP && previous != requested &&
            (uint32_t)(now - stopped_at) < MOTOR_REVERSE_MS) {
            state = MOTOR_REVERSING;
            return;
        }
        MotorDirection physical = direction_reversed ?
            (requested == MOTOR_RAISE ? MOTOR_LOWER : MOTOR_RAISE) : requested;
        MotorIO_Direction(physical); /* PWM remains low throughout setup. */
        active = previous = requested; prepared_at = now; state = MOTOR_STARTING;
        return;
    }
    if ((uint32_t)(now - prepared_at) >= MOTOR_SETUP_MS) {
        MotorIO_PWM(duty);
        applied_duty = duty;
        state = active == MOTOR_RAISE ? MOTOR_RAISING : MOTOR_LOWERING;
    }
}

MotorState Motor_GetState(void) { return state; }
MotorFault Motor_GetFault(void) { return fault; }

void Motor_ReadStatus(MotorStatus *status)
{
    if (status == NULL) return;
    uint32_t key = MotorIO_Lock();
    *status = (MotorStatus){.state = state, .fault = fault, .command = requested,
                           .direction = active, .duty_percent = applied_duty};
    MotorIO_Unlock(key);
}


void Motor_CurrentInit(void)
{
    current_ready = MotorIO_CurrentInit();
}

void Motor_ReadCurrent(MotorCurrent *current)
{
    if (!current) return;
    *current = (MotorCurrent){.state = MOTOR_CURRENT_UNAVAILABLE};
    if (!current_ready) return;
    MotorStatus before, after;
    Motor_ReadStatus(&before);
    if ((before.state != MOTOR_RAISING && before.state != MOTOR_LOWERING) || !before.duty_percent) {
        current->state = MOTOR_CURRENT_OFF; return;
    }
    /* Reject startup/direction-select settling and stale samples on stop/reverse. */
    if ((uint32_t)(MotorIO_Millis() - prepared_at) < 10U) return;
    uint16_t raw; bool clipped;
    if (!MotorIO_ReadCurrent(&raw, &clipped) || raw > 4095U) return;
    Motor_ReadStatus(&after);
    if (before.state != after.state || before.direction != after.direction ||
        before.duty_percent != after.duty_percent || before.command != after.command) {
        current->state = MOTOR_CURRENT_OFF; return;
    }
    current->adc_raw = raw;
    if (clipped) { current->state = MOTOR_CURRENT_CLIPPED; return; }
    const uint32_t divisor = 4095U * MOTOR_CURRENT_SENSE_OHMS;
    current->milliamps = (uint32_t)(((uint64_t)raw * MOTOR_CURRENT_VDDA_MV * MOTOR_CURRENT_RATIO + divisor / 2U) / divisor);
    current->state = MOTOR_CURRENT_VALID;
}
