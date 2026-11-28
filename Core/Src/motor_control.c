#include "motor_control.h"
#include "motor_io.h"
#include "encoder.h"
#include <stddef.h>

static volatile bool initialized;
static bool direction_reversed, current_ready;
static volatile MotorState state;
static volatile MotorFault fault;
static MotorDirection requested, active, previous;
static unsigned duty, applied_duty;
static uint32_t renewed_at, stopped_at, prepared_at;
static bool supervised, over_current, teaching;
static uint8_t limit_blocked, limit_filter;
static uint32_t limit_release_at[2];
static volatile bool height_valid, moving_to;
static DeviceSettings config;
static volatile uint32_t service_at, current_at;
static uint32_t sampled_at, over_at, reference_epoch, teaching_epoch;
static int64_t reference_count, low_count, high_count, target_count, progress_count;
static int32_t reference_height;
static uint32_t move_at, progress_at, move_runtime_ms;
static bool move_clock_started;
static MotorDirection target_direction;
static uint64_t decel_counts;
static unsigned preset_cruise_duty;

static uint64_t remaining_counts(int64_t count)
{
    /* Called only before target crossing. Unsigned subtraction also avoids
       signed overflow if an abnormal count is far outside the reference. */
    return target_direction == MOTOR_RAISE ?
        (uint64_t)target_count - (uint64_t)count : (uint64_t)count - (uint64_t)target_count;
}

static unsigned preset_duty(int64_t count)
{
    uint64_t remaining = remaining_counts(count);
    if (!decel_counts || remaining >= decel_counts) return preset_cruise_duty;
    /* Linear from cruise to the chosen approach floor. Never raise a lower
       configured cruise duty, and never apply the floor to target/stop/fault.
       Ceiling retains the former 1% last-edge behavior when the floor is zero. */
    unsigned floor = config.min_pwm_pct < preset_cruise_duty ? config.min_pwm_pct : preset_cruise_duty;
    return floor + (unsigned)((remaining * (preset_cruise_duty - floor) + decel_counts - 1U) / decel_counts);
}
static unsigned ramp_duty(unsigned requested_duty, uint32_t now)
{
    uint32_t span=(uint32_t)config.ramp_up_ds*100U;
    uint32_t elapsed=(uint32_t)(now-prepared_at);
    elapsed=elapsed>MOTOR_SETUP_MS?elapsed-MOTOR_SETUP_MS:0;
    return !span || elapsed>=span ? requested_duty : (unsigned)((uint32_t)requested_duty*elapsed/span);
}
uint8_t Motor_Limits(void)
{
    uint8_t physical=MotorIO_Limits();
    if(config.limits_nc)physical^=3U; /* NC opens GND at the stop; NO closes it. */
    return config.limits_swapped ? ((physical & 1U)<<1) | ((physical & 2U)>>1) : physical;
}
static uint8_t direction_limit(MotorDirection direction)
{
    return direction==MOTOR_RAISE?2U:direction==MOTOR_LOWER?1U:0U;
}
/* Stop at the first asserted sample. Inactive must stay stable for 20 ms before
   a released/new command can re-enable that direction. The opposite stays usable. */
static uint8_t held_limits(uint32_t now)
{
    uint8_t active=Motor_Limits();
    for(unsigned i=0;i<2;++i) {
        uint8_t bit=1U<<i;
        if(active & bit) {limit_release_at[i]=now;limit_filter|=bit;}
        else if(limit_filter & bit) {
            if((uint32_t)(now-limit_release_at[i])<20U)active|=bit;
            else limit_filter&=(uint8_t)~bit;
        }
    }
    return active;
}
static unsigned limit_approach(unsigned cruise,int64_t count,MotorDirection direction)
{
    uint64_t span=((uint64_t)config.decel_distance_mm*config.counts_per_cm_centi+999U)/1000U;
    if(!span)return cruise;
    uint64_t remaining=direction==MOTOR_RAISE?(uint64_t)high_count-(uint64_t)count:
                                               (uint64_t)count-(uint64_t)low_count;
    if(remaining>=span)return cruise;
    unsigned floor=config.min_pwm_pct<cruise?config.min_pwm_pct:cruise;
    return floor+(unsigned)((remaining*(cruise-floor)+span-1U)/span);
}
static void trip(MotorFault reason, uint32_t now);
static bool position_sample(EncoderSnapshot *e);
static void supervise_tick(uint32_t now);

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
    supervised = height_valid = moving_to = over_current = teaching = false;
    requested = active = previous = MOTOR_STOP;
    duty = applied_duty = 0;
    renewed_at = stopped_at = prepared_at = MotorIO_Millis();
    limit_blocked=limit_filter=0;
    limit_release_at[0]=limit_release_at[1]=MotorIO_Millis()-20U;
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
        moving_to = false;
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
    moving_to = false;
    requested = MOTOR_STOP;
    if (initialized) stop_at(MotorIO_Millis());
    MotorIO_Unlock(key);
}

void Motor_Release(void)
{
    uint32_t key = MotorIO_Lock();
    limit_blocked=0;
    moving_to = false;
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
    moving_to = false;
    requested = MOTOR_STOP;
    if (initialized) {
        stop_at(MotorIO_Millis());
        fault = MOTOR_FAULT_EMERGENCY;
        state = MOTOR_FAULT;
    }
    MotorIO_Unlock(key);
}

bool Motor_ResetFault(void)
{
    Motor_Stop();
    MotorFault reason = fault;
    if (!initialized || reason == MOTOR_FAULT_CLOCK || reason == MOTOR_FAULT_EMERGENCY) return false;
    EncoderSnapshot encoder; Encoder_Read(&encoder);
    uint16_t raw; bool clipped;
    /* Read fresh samples with PWM off; do not clear the encoder's own fault or
       silently zero its count. Ongoing sensor trouble leaves the latch intact. */
    if (!encoder.ready || encoder.fault || !current_ready ||
        !MotorIO_ReadCurrent(&raw, &clipped) || raw > 4095U || clipped) return false;
    uint32_t key = MotorIO_Lock();
    Encoder_Read(&encoder);
    bool safe = fault == reason && encoder.ready && !encoder.fault &&
        requested == MOTOR_STOP && active == MOTOR_STOP && !applied_duty;
    if (safe) {
        uint32_t now = MotorIO_Millis();
        moving_to = over_current = false; requested = MOTOR_STOP; duty = applied_duty = 0;
        renewed_at = service_at = sampled_at = current_at = now;
        fault = MOTOR_FAULT_NONE; state = MOTOR_STOPPED;
    }
    MotorIO_Unlock(key); return safe;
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
            uint32_t now=MotorIO_Millis();
            uint8_t bit=direction_limit(direction);
            if((held_limits(now)|limit_blocked)&bit) {
                limit_blocked|=bit;requested=MOTOR_STOP;moving_to=false;stop_at(now);
            } else {requested = direction; duty = percent; renewed_at = now;}
        }
    }
    MotorIO_Unlock(key);
}

void Motor_Tick1ms(uint32_t now)
{
    if (!initialized || fault != MOTOR_FAULT_NONE) return;
    uint8_t limits=held_limits(now);
    if(requested!=MOTOR_STOP && (limits & direction_limit(requested))) {
        limit_blocked|=direction_limit(requested);requested=MOTOR_STOP;moving_to=false;stop_at(now);return;
    }
    if (requested == MOTOR_STOP) { if (active != MOTOR_STOP) stop_at(now); return; }
    if (supervised) {
        supervise_tick(now);
        if (fault != MOTOR_FAULT_NONE || requested == MOTOR_STOP) return;
    }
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
        current_at = now; over_current = false;
        return;
    }
    if ((uint32_t)(now - prepared_at) >= MOTOR_SETUP_MS) {
        /* Start once the actual direction/setup wait has elapsed, even at
           zero PWM during ramp. Actual wait is thus added, never guessed. */
        if(moving_to&&!move_clock_started){move_at=now;move_clock_started=true;}
        unsigned output=ramp_duty(moving_to?preset_cruise_duty:duty,now);
        if (moving_to && output>duty) output=duty; /* Approach curve has priority. */
        if(supervised && !teaching && height_valid) {
            EncoderSnapshot e;
            if(!position_sample(&e)) {trip(MOTOR_FAULT_ENCODER,now);return;}
            unsigned approach=limit_approach(moving_to?preset_cruise_duty:duty,e.counts,requested);
            if(output>approach)output=approach;
        }
        if (output && !applied_duty) current_at=now;
        if (output || applied_duty) MotorIO_PWM(output);
        applied_duty = output;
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


/* All shared changes use the same interrupt lock as the low-level controller.
   ADC acquisition stays in foreground; SysTick independently enforces freshness,
   target/limit stopping, progress and run time even during LCD/foreground stalls. */
static void trip(MotorFault reason, uint32_t now)
{
    requested = MOTOR_STOP; moving_to = false;
    stop_at(now); fault = reason; state = MOTOR_FAULT;
}

static bool position_sample(EncoderSnapshot *e)
{
    Encoder_Read(e);
    if (!height_valid || !e->ready || e->fault || e->epoch != reference_epoch) {
        height_valid = false; return false;
    }
    return true;
}

bool Motor_BeginTeach(void)
{
    Motor_Stop();
    uint32_t key=MotorIO_Lock();
    EncoderSnapshot e; Encoder_Read(&e);
    bool ok=initialized && supervised && current_ready && !fault && e.ready && !e.fault;
    if (ok) { teaching=true; teaching_epoch=e.epoch; height_valid=false; }
    MotorIO_Unlock(key); return ok;
}
void Motor_EndTeach(void)
{
    Motor_Stop(); uint32_t key=MotorIO_Lock(); teaching=false; height_valid=false; MotorIO_Unlock(key);
}

void Motor_Configure(const DeviceSettings *settings)
{
    Motor_Stop();
    uint32_t key = MotorIO_Lock();
    teaching=false; limit_blocked=limit_filter=0;
    limit_release_at[0]=limit_release_at[1]=MotorIO_Millis()-20U;
    if (!settings || Settings_Error(settings)) {
        supervised = true; height_valid = false;
        trip(MOTOR_FAULT_EMERGENCY, MotorIO_Millis());
    } else {
        if (!supervised || config.counts_per_cm_centi != settings->counts_per_cm_centi ||
            config.encoder_reversed != settings->encoder_reversed ||
            config.counts_configured != settings->counts_configured) height_valid = false;
        config = *settings; supervised = true;
        service_at = sampled_at = current_at = MotorIO_Millis();
        if (height_valid) {
            low_count = reference_count + ((int64_t)config.min_cm * 100 - reference_height) * config.counts_per_cm_centi / 10000;
            high_count = reference_count + ((int64_t)config.max_cm * 100 - reference_height) * config.counts_per_cm_centi / 10000;
        }
    }
    MotorIO_Unlock(key);
}

bool Motor_RestoreHeightAt(int32_t centi_cm, int64_t count, uint32_t epoch)
{
    uint32_t key = MotorIO_Lock();
    EncoderSnapshot e; Encoder_Read(&e);
    bool valid = supervised && state == MOTOR_STOPPED && requested == MOTOR_STOP &&
        !teaching && config.counts_configured && e.epoch==epoch && count > INT64_MIN+2000000000LL &&
        count < INT64_MAX-2000000000LL && centi_cm >= -18000 && centi_cm <= 36000 &&
        e.ready && !e.fault && e.counts > INT64_MIN + 2000000000LL && e.counts < INT64_MAX - 2000000000LL;
    if (valid) {
        reference_count = count; reference_epoch = epoch; reference_height = centi_cm;
        low_count = count + ((int64_t)config.min_cm * 100 - centi_cm) * config.counts_per_cm_centi / 10000;
        high_count = count + ((int64_t)config.max_cm * 100 - centi_cm) * config.counts_per_cm_centi / 10000;
        height_valid = true;
    }
    MotorIO_Unlock(key); return valid;
}

bool Motor_RestoreHeight(int32_t centi_cm)
{
    EncoderSnapshot e; Encoder_Read(&e);
    return Motor_RestoreHeightAt(centi_cm,e.counts,e.epoch);
}

bool Motor_SetHeight(unsigned cm)
{
    return cm >= config.min_cm && cm <= config.max_cm && Motor_RestoreHeight((int32_t)cm * 100);
}

bool Motor_GetHeight(int32_t *centi_cm)
{
    if (!centi_cm) return false;
    uint32_t key = MotorIO_Lock();
    EncoderSnapshot e; int32_t travel;
    bool valid = position_sample(&e);
    if (valid) {
        /* Bound before subtraction/multiplication, including abnormal counts. */
        valid = e.counts >= reference_count - 2000000000LL && e.counts <= reference_count + 2000000000LL &&
            Encoder_TravelCentiCm(e.counts - reference_count, config.counts_per_cm_centi, &travel);
        if (valid) *centi_cm = reference_height + travel;
        else height_valid = false;
    }
    MotorIO_Unlock(key); return valid;
}

/* Full configured Min/Max span, not taught physical travel. Use decoded
   counts to retain sub-centimetre start positions. Round travel allowance up
   to milliseconds; 10% applies once, ramp is separate, no floating point. */
static bool preset_runtime(int64_t from,int64_t target,uint32_t *milliseconds)
{
    uint64_t distance=target>=from?(uint64_t)target-(uint64_t)from:(uint64_t)from-(uint64_t)target;
    if(distance>2000000000ULL)return false;
    uint64_t denominator=(uint64_t)(config.max_cm-config.min_cm)*config.counts_per_cm_centi;
    if(!denominator)return false;
    uint64_t numerator=distance*config.max_run_seconds*110000ULL;
    uint64_t budget=(numerator+denominator-1U)/denominator+(uint32_t)config.ramp_up_ds*100U;
    if(budget>UINT32_MAX/2U)return false; /* Explicitly reject unrepresentable travel. */
    *milliseconds=(uint32_t)budget;return true;
}

static const char *move_error(unsigned cm, EncoderSnapshot *e)
{
    if (!supervised) return "MOTOR NOT READY";
    if (teaching) return "CALIBRATION ACTIVE";
    if (fault != MOTOR_FAULT_NONE) return Motor_FaultText();
    if (state != MOTOR_STOPPED || requested != MOTOR_STOP) return "MOTOR IS BUSY";
    if (!config.counts_configured) return "SET ENC SCALE";
    if (!position_sample(e)) return "SET CURRENT HEIGHT";
    if (cm < config.min_cm || cm > config.max_cm) return "TARGET OUTSIDE LIMITS";
    int64_t target = reference_count + ((int64_t)cm * 100 - reference_height) * config.counts_per_cm_centi / 10000;
    if (target == e->counts) return NULL; /* Already there: no ADC or PWM needed. */
    /* A little coasting beyond a software bound must not prohibit returning
       inward to a valid target. Outward commands remain stopped by SysTick. */
    bool raising = target > e->counts;
    if ((raising && e->counts >= high_count) || (!raising && e->counts <= low_count))
        return "MOVE TOWARD LIMITS";
    if((held_limits(MotorIO_Millis())|limit_blocked)&direction_limit(raising?MOTOR_RAISE:MOTOR_LOWER))
        return raising?"UPPER SWITCH ACTIVE":"LOWER SWITCH ACTIVE";
    uint32_t budget;
    if(!preset_runtime(e->counts,target,&budget))return "MOVE DISTANCE TOO LARGE";
    if (!current_ready) return "ADC NOT READY";
    if (!(raising ? config.raise_pct : config.lower_pct))
        return raising ? "RAISE SPEED IS ZERO" : "LOWER SPEED IS ZERO";
    return NULL;
}

const char *Motor_MoveError(unsigned cm)
{
    uint32_t key = MotorIO_Lock();
    EncoderSnapshot e;
    const char *error = move_error(cm, &e);
    MotorIO_Unlock(key); return error;
}

bool Motor_MoveTo(unsigned cm)
{
    uint32_t key = MotorIO_Lock();
    EncoderSnapshot e;
    limit_blocked=0;
    bool valid = move_error(cm, &e) == NULL;
    if (valid) {
        target_count = reference_count + ((int64_t)cm * 100 - reference_height) * config.counts_per_cm_centi / 10000;
        target_direction = target_count > e.counts ? MOTOR_RAISE : MOTOR_LOWER;
        if (target_count != e.counts) {
            preset_runtime(e.counts,target_count,&move_runtime_ms);
            move_clock_started=false;
            moving_to = true; progress_count = e.counts;
            move_at = progress_at = service_at = MotorIO_Millis();
            requested = target_direction;
            preset_cruise_duty = target_direction == MOTOR_RAISE ? config.raise_pct : config.lower_pct;
            /* Convert mm to decoded counts: counts/cm is stored in hundredths.
               Round outward to one encoder count; a short move ramps over its
               whole distance and starts at its configured cruise duty. */
            decel_counts = ((uint64_t)config.decel_distance_mm * config.counts_per_cm_centi + 999U) / 1000U;
            uint64_t distance = remaining_counts(e.counts);
            if (decel_counts > distance) decel_counts = distance;
            duty = preset_duty(e.counts);
            renewed_at = move_at;
        }
    }
    MotorIO_Unlock(key); return valid;
}

bool Motor_MovingTo(void) { return moving_to; }

static void supervise_tick(uint32_t now)
{
    if ((uint32_t)(now - service_at) >= MOTOR_COMMAND_LEASE_MS) {
        trip(MOTOR_FAULT_TIMEOUT, now); return;
    }
    if ((state == MOTOR_RAISING || state == MOTOR_LOWERING) && applied_duty &&
        (uint32_t)(now - current_at) >= MOTOR_CURRENT_STALE_MS) {
        trip(MOTOR_FAULT_SENSE, now); return;
    }
    EncoderSnapshot e;
    if (teaching) {
        Encoder_Read(&e);
        if (!e.ready || e.fault || e.epoch!=teaching_epoch) trip(MOTOR_FAULT_ENCODER,now);
        return;
    }
    bool had_reference = height_valid;
    bool position = position_sample(&e);
    if ((moving_to || had_reference) && !position) { trip(MOTOR_FAULT_ENCODER, now); return; }
    if (position && ((requested == MOTOR_RAISE && e.counts >= high_count) ||
                     (requested == MOTOR_LOWER && e.counts <= low_count))) {
        requested = MOTOR_STOP; moving_to = false; stop_at(now); return;
    }
    if (!moving_to) return;
    if ((target_direction == MOTOR_RAISE && e.counts >= target_count) ||
        (target_direction == MOTOR_LOWER && e.counts <= target_count)) {
        requested = MOTOR_STOP; moving_to = false; stop_at(now); return;
    }
    duty = preset_duty(e.counts); /* Tick-level updates also cover LCD delays. */
    if (move_clock_started && (uint32_t)(now - move_at) >= move_runtime_ms) { trip(MOTOR_FAULT_RUN_TIME, now); return; }
    /* Require at least one decoded count per second. Track the best count so
       noise/oscillation cannot renew progress by returning to an old position. */
    if ((target_direction == MOTOR_RAISE && e.counts > progress_count) ||
        (target_direction == MOTOR_LOWER && e.counts < progress_count)) {
        progress_count = e.counts; progress_at = now;
    }
    int64_t wrong = (int64_t)config.counts_per_cm_centi / 1000; /* 0.1 cm. */
    if (wrong < 4) wrong = 4;
    if ((target_direction == MOTOR_RAISE && e.counts < progress_count - wrong) ||
        (target_direction == MOTOR_LOWER && e.counts > progress_count + wrong)) {
        height_valid = false; trip(MOTOR_FAULT_WRONG_DIRECTION, now); return;
    }
    uint32_t ramp_ms=(uint32_t)config.ramp_up_ds*100U;
    bool ramping = (uint32_t)(now-prepared_at) < ramp_ms+MOTOR_SETUP_MS;
    if (ramping) progress_at=now;
    if (!ramping && (state == MOTOR_RAISING || state == MOTOR_LOWERING) && (uint32_t)(now - progress_at) >= MOTOR_NO_PROGRESS_MS)
        trip(MOTOR_FAULT_STALL, now);
}

void Motor_Service(void)
{
    if (!supervised) return;
    uint32_t now = MotorIO_Millis();
    /* Do not resurrect an expired lease: SysTick owns timeout detection. */
    uint32_t key = MotorIO_Lock();
    if (requested != MOTOR_STOP && (uint32_t)(now - service_at) >= MOTOR_COMMAND_LEASE_MS)
        trip(MOTOR_FAULT_TIMEOUT, now);
    service_at = now;
    if (moving_to && fault == MOTOR_FAULT_NONE) renewed_at = now;
    bool running = state == MOTOR_RAISING || state == MOTOR_LOWERING;
    MotorDirection direction = active;
    MotorIO_Unlock(key);
    if (!running || (uint32_t)(now - sampled_at) < MOTOR_CURRENT_SAMPLE_MS) return;
    sampled_at = now;
    MotorCurrent current; Motor_ReadCurrent(&current);
    key = MotorIO_Lock();
    if (active == direction && (state == MOTOR_RAISING || state == MOTOR_LOWERING)) {
        if (current.state == MOTOR_CURRENT_CLIPPED) trip(MOTOR_FAULT_SENSE, now);
        else if (current.state == MOTOR_CURRENT_VALID) {
            current_at = now;
            unsigned limit = (direction == MOTOR_RAISE ? config.raise_current_da : config.lower_current_da) * 100U;
            if (current.milliamps > limit) {
                if (!over_current) { over_current = true; over_at = now; }
                /* Twofold overload trips at the first valid sample; modest
                   excess must remain present for 40 ms. No long inrush bypass. */
                if (current.milliamps >= limit * 2U || (uint32_t)(now - over_at) >= MOTOR_OVERCURRENT_MS)
                    trip(MOTOR_FAULT_CURRENT, now);
            } else over_current = false;
        }
    }
    MotorIO_Unlock(key);
}

const char *Motor_FaultText(void)
{
    switch (fault) {
    case MOTOR_FAULT_NONE: return "";
    case MOTOR_FAULT_TIMEOUT: return "RELEASE TO RETRY";
    case MOTOR_FAULT_CURRENT: return "OVERCURRENT: RESET";
    case MOTOR_FAULT_SENSE: return "CURRENT SENSE: RESET";
    case MOTOR_FAULT_ENCODER: return "ENCODER: RESET";
    case MOTOR_FAULT_STALL: return "NO PROGRESS: RESET";
    case MOTOR_FAULT_WRONG_DIRECTION: return "WRONG DIR: RESET";
    case MOTOR_FAULT_RUN_TIME: return "RUN TIME: RESET";
    default: return "MOTOR FAULT: RESET";
    }
}
