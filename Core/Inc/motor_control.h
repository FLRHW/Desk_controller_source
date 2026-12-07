#ifndef MOTOR_CONTROL_H
#define MOTOR_CONTROL_H
#include <stdbool.h>
#include <stdint.h>
#include "device_settings.h"

#define MOTOR_PWM_HZ 15000U
#define MOTOR_PWM_COUNTS 10000U
#define MOTOR_SETUP_MS 2U
#define MOTOR_REVERSE_MS 250U
#define MOTOR_COMMAND_LEASE_MS 50U
#define MOTOR_CURRENT_SAMPLE_US 250U
#define MOTOR_CURRENT_STALE_MS 2U
#define MOTOR_OVERCURRENT_MS 40U
#define MOTOR_NO_PROGRESS_MS 1000U
#define MOTOR_PRESET_MAX_MS 120000U /* Legacy full-span parameter only; never a direct per-move cutoff. */

typedef enum { MOTOR_STOP, MOTOR_RAISE, MOTOR_LOWER } MotorDirection;
typedef enum {
    MOTOR_STOPPED, MOTOR_STARTING, MOTOR_RAISING, MOTOR_LOWERING,
    MOTOR_REVERSING, MOTOR_FAULT, MOTOR_STOPPING
} MotorState;
typedef enum {
    MOTOR_FAULT_NONE, MOTOR_FAULT_TIMEOUT, MOTOR_FAULT_CLOCK, MOTOR_FAULT_EMERGENCY,
    MOTOR_FAULT_CURRENT, MOTOR_FAULT_SENSE, MOTOR_FAULT_ENCODER,
    MOTOR_FAULT_STALL, MOTOR_FAULT_WRONG_DIRECTION, MOTOR_FAULT_RUN_TIME, MOTOR_FAULT_SWITCH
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
    bool startup_clipped; /* Sticky until next motion; development exception was exercised. */
} MotorCurrent;
/* Last current/ADC-clip trip or sound fault. RAM only; Reset retains it,
   next newly latched fault replaces/clears it, reboot clears it. Motion point1..3
   uses a four-sample mean. sound_note!=0 identifies sound_event/note instead;
   its current is the triggering progressive active-sample mean (up to32). */
typedef struct {
    MotorFault reason;
    MotorDirection direction;
    uint32_t elapsed_ms, milliamps, limit_milliamps;
    unsigned point;
    bool clipped;
    uint8_t sound_event, sound_note; /* Zero note:ordinary motion; else1-based. */
    bool current_valid;
} MotorFaultDetail;
void Motor_ReadFaultDetail(MotorFaultDetail *detail);
/* Nominal estimate used by the display and software cutoff: 620-ohm fitted sense resistor, nominal VNH7070 K=1540 and VDDA=3300 mV. */
#define MOTOR_CURRENT_SENSE_OHMS 620U
#define MOTOR_CURRENT_RATIO 1540U
#define MOTOR_CURRENT_VDDA_MV 3300U
/* Foreground supervision must run at least every 50 ms during any movement.
   IRQ acquisition runs every250us. Configured ceilings trip; they do not regulate PWM. */
void Motor_Configure(const DeviceSettings *settings);
void Motor_Service(void);
/* Logical active switches after saved swap: bit0 Lower, bit1 Upper. */
uint8_t Motor_Limits(void);
/* Explicit held-jog calibration mode: ignores soft position bounds only.
   Caller must invalidate the persisted height before entering, and always exit. */
bool Motor_BeginTeach(void);
void Motor_EndTeach(void);
/* Timed teaching: preliminary integral or full-profile verification. */
bool Motor_BeginTimed(bool verify, unsigned anchor_cm);
uint32_t Motor_TimedArea(void);
void Motor_TimedReference(void); /* Only an unambiguous physical switch anchors height. */
bool Motor_SetHeight(unsigned cm); /* Operator-measured reference within min/max. */
bool Motor_RestoreHeight(int32_t centi_cm); /* Stopped NVM checkpoint, including small overtravel. */
/* Anchor a taught position without losing encoder edges during flash writes. */
bool Motor_RestoreHeightAt(int32_t centi_cm, int64_t count, uint32_t epoch);
const char *Motor_MoveError(unsigned cm); /* NULL if start conditions are met. */
bool Motor_GetHeight(int32_t *centi_cm);
bool Motor_MoveTo(unsigned cm);
bool Motor_MovingTo(void); /* Preset or stop taper still owns ordinary drive. */
const char *Motor_FaultText(void);
void Motor_CurrentInit(void);
/* Acquisition-start-tagged samples from the ADC IRQ. */
void Motor_CurrentSample(uint16_t raw, bool active);
void Motor_CurrentError(void);
void Motor_ReadCurrent(MotorCurrent *current);
void Motor_ReadStatus(MotorStatus *status);
/* Initialize only after MX_GPIO_Init. No output is enabled by initialization. */
void Motor_Init(void);
/* Manual renewals need fresh validated held-button readings. Presets renew only
   through Motor_Service. Zero percent requests the bounded user stop. */
void Motor_Request(MotorDirection direction, unsigned percent);
/* Stopped transition for local Motor Test only: bypass manual direction/progress inference,
   retaining current/switch/reference/lease/emergency protection. Not persisted. */
void Motor_TestMode(bool enabled);
/* Stop before changing physical polarity; logical speeds/directions stay the same. */
void Motor_SetReversed(bool reversed);
void Motor_Stop(void); /* Immediate internal/safety stop. */
void Motor_UserStop(void); /* Idempotent50ms user release/touch cancellation. */
/* A real release acknowledges a timeout; a fresh press is then required. */
void Motor_Release(void);
void Motor_EmergencyStop(void);
/* Stopped-only acknowledgement. Never resumes a command. Refuses clock/emergency,
   unhealthy encoder and unavailable/clipped ADC. Preserve reversal dead time. */
bool Motor_ResetFault(void);
/* Called from SysTick after HAL_IncTick; no display/SPI calls or delays. */
void Motor_Tick1ms(uint32_t now);
MotorState Motor_GetState(void);
MotorFault Motor_GetFault(void);
/* Production notifications use the existing motor, never a separate output. */
/* Preserve USB fault-detail event IDs; former Fault ID1 is reserved/unplayable. */
typedef enum { MOTOR_SOUND_INVALID=0, MOTOR_SOUND_SAVED=2,
               MOTOR_SOUND_TARGET, MOTOR_SOUND_COUNT } MotorSoundEvent;
typedef enum {
    MOTOR_SOUND_IDLE, MOTOR_SOUND_QUEUED, MOTOR_SOUND_PLAYING, MOTOR_SOUND_DONE,
    MOTOR_SOUND_TOUCH, MOTOR_SOUND_STOPPED, MOTOR_SOUND_NOT_READY,
    MOTOR_SOUND_LATCHED_FAULT, MOTOR_SOUND_MOTOR_BUSY, MOTOR_SOUND_TEACHING,
    MOTOR_SOUND_LIMIT_SWITCH, MOTOR_SOUND_ENCODER,
    MOTOR_SOUND_HEIGHT_SAVE, MOTOR_SOUND_ADC_ERROR, MOTOR_SOUND_ACTIVE_CLIP,
    MOTOR_SOUND_CURRENT_LIMIT, MOTOR_SOUND_TIMING, MOTOR_SOUND_LEASE,
    MOTOR_SOUND_BUSY
} MotorSoundReason;
#ifdef MOTOR_SOUND_DIAGNOSTICS
/* Host regression instrumentation; omitted from production builds. */
typedef struct {
    uint32_t requested[4], completed[4], suppressed, cancelled, off_clipped, active_samples;
    MotorSoundEvent last_event;
    MotorSoundReason last_reason;
    uint32_t notes_started;
    bool busy, driving;
} MotorSoundStatus;
void MotorSound_ReadStatus(MotorSoundStatus *status);
#endif
void MotorSound_Init(bool (*prepare_height)(void));
void MotorSound_Notify(MotorSoundEvent event);
void MotorSound_Service(bool touch_pressed);
void MotorSound_Cancel(void);
bool MotorSound_Busy(void);
bool MotorSound_Driving(void);
/* Internal ADC IRQ bridge; each sample retains its trigger-time drive tag. */
bool MotorSound_Sampling(void);
void MotorSound_Sample(uint16_t raw, bool acquired_active);
bool Motor_TakeTargetReached(void);

#endif

