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
static bool supervised, teaching, diagnostic;
static uint8_t limit_blocked, limit_filter;
static uint32_t limit_release_at[2];
static volatile bool height_valid, moving_to;
static DeviceSettings config;
static volatile uint32_t service_at, current_at;
static uint32_t reference_epoch, motion_epoch;
static int64_t timed_height_q;
static uint64_t timed_remainder;
static uint32_t timed_tick_at,timed_area,timed_drive_ms;
static bool timed_verify;
static uint32_t motion_scale(void){return config.timed.mode?10000U:config.counts_per_cm_centi;}
static volatile MotorCurrent motion_current;
static MotorFaultDetail fault_detail;
static uint32_t excitation_at,cutoff_at;
static unsigned cutoff_ms;
static volatile bool user_stopping;
static bool ramp_target;
static bool excitation_started, motion_sample_valid;
static unsigned motion_direction;
static uint16_t current_ring[4];
static unsigned ring_at,ring_count,last_stage;
static uint32_t current_sum;
static int64_t reference_count, low_count, high_count, target_count, progress_count;
static int32_t reference_height;
static uint32_t move_at, progress_at, move_runtime_ms;
static bool move_clock_started;
static MotorDirection target_direction;
static uint64_t decel_counts;
static unsigned preset_cruise_duty;
static volatile bool target_reached;
static void sound_tick(uint32_t now);
static bool sound_motion_guard(uint32_t now);
static void sound_reset(void);
static void trip(MotorFault reason,uint32_t now);
static void timed_anchor(unsigned cm)
{
    timed_height_q=(int64_t)cm*100*65536;timed_remainder=0;
    reference_count=reference_height=0;height_valid=true;
    low_count=(teaching&&timed_verify?config.timed.low_cm:config.min_cm)*100;
    high_count=(teaching&&timed_verify?config.timed.high_cm:config.max_cm)*100;
}
void Motor_TimedReference(void)
{
    uint32_t key=MotorIO_Lock();unsigned limits=Motor_Limits();
    if(config.timed.mode && config.timed.status && (limits==1 || limits==2))
        timed_anchor(limits==1?config.timed.low_cm:config.timed.high_cm);
    MotorIO_Unlock(key);
}
static void timed_tick(uint32_t now)
{
    uint32_t dt=now-timed_tick_at;timed_tick_at=now;
    if(!config.timed.mode || !initialized || MotorSound_Driving())return;
    unsigned pct=(user_stopping || fault || MotorIO_CurrentRampActive())?MotorIO_StopRampDuty():applied_duty;
    if(teaching && active!=MOTOR_STOP)timed_drive_ms+=dt;
    if(active!=MOTOR_STOP && pct && dt) {
        if(dt>1000){trip(MOTOR_FAULT_TIMEOUT,now);return;}
        unsigned d=active==MOTOR_LOWER;uint32_t area=pct*dt;
        if(teaching)timed_area+=area;
        if(height_valid && config.timed.status) {
            uint64_t n=(uint64_t)(config.timed.high_cm-config.timed.low_cm)*100U*65536U*area+timed_remainder;
            unsigned den=config.timed.area[d];
            int64_t delta=n/den;timed_remainder=n%den;
            timed_height_q+=d?-delta:delta;
            if(timed_height_q<-(int64_t)18000*65536)timed_height_q=-(int64_t)18000*65536;
            if(timed_height_q>(int64_t)36000*65536)timed_height_q=(int64_t)36000*65536;
        }
    }
    Motor_TimedReference();
}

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
    uint64_t span=((uint64_t)config.decel_distance_mm*motion_scale()+999U)/1000U;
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
    MotorSound_Cancel();
    MotorIO_Off();
    applied_duty = 0; excitation_started=user_stopping=ramp_target=false;
    if (active != MOTOR_STOP) stopped_at = now;
    active = MOTOR_STOP;
    if (fault == MOTOR_FAULT_NONE) state = MOTOR_STOPPED;
}

void Motor_Init(void)
{
    uint32_t key = MotorIO_Lock();
    initialized = false;timed_tick_at=MotorIO_Millis();timed_height_q=0;timed_remainder=0;timed_area=timed_drive_ms=0;timed_verify=false; motion_current=(MotorCurrent){0};excitation_started=motion_sample_valid=false;
    sound_reset();fault_detail=(MotorFaultDetail){0};target_reached=false;user_stopping=ramp_target=false;
    direction_reversed = false; current_ready = false;
    supervised = height_valid = moving_to = teaching = diagnostic = false;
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
    moving_to = target_reached = false;
    requested = MOTOR_STOP;
    MotorSound_Cancel();
    if (initialized) stop_at(MotorIO_Millis());
    MotorIO_Unlock(key);
}

void Motor_UserStop(void)
{
    uint32_t key=MotorIO_Lock();
    bool was_target=moving_to;
    moving_to=target_reached=false;requested=MOTOR_STOP;
    MotorSound_Cancel();
    if(initialized) {
        if(fault) {if(!MotorIO_CurrentRampActive())stop_at(MotorIO_Millis());}
        else if(MotorSound_Driving())stop_at(MotorIO_Millis());
        else if(user_stopping) {if(!MotorIO_CurrentRampActive())stop_at(MotorIO_Millis());}
        else {
            if(active!=MOTOR_STOP && applied_duty && MotorIO_StopRampStart(50)) {
                user_stopping=true;ramp_target=was_target;cutoff_at=MotorIO_Millis();cutoff_ms=50;
                state=MOTOR_STOPPING;
            } else stop_at(MotorIO_Millis());
        }
    }
    MotorIO_Unlock(key);
}

void Motor_Release(void)
{
    uint32_t key = MotorIO_Lock();
    limit_blocked=0;
    if (initialized) {
        /* Keep the preset's target guard when release cancels it; idle
           release polling must not cancel queued/playing notifications. */
        if(moving_to || requested!=MOTOR_STOP || active!=MOTOR_STOP || user_stopping || MotorIO_CurrentRampActive() || fault)Motor_UserStop();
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
        trip(MOTOR_FAULT_EMERGENCY,MotorIO_Millis());
    }
    MotorIO_Unlock(key);
}

bool Motor_ResetFault(void)
{
    Motor_Stop();
    MotorFault reason = fault;
    if (!initialized || MotorSound_Driving() || reason == MOTOR_FAULT_CLOCK || reason == MOTOR_FAULT_EMERGENCY) return false;
    EncoderSnapshot encoder; Encoder_Read(&encoder);
    uint16_t raw; bool clipped;
    /* Read fresh samples with PWM off; do not clear the encoder's own fault or
       silently zero its count. Ongoing sensor trouble leaves the latch intact. */
    if ((!config.timed.mode && (!encoder.ready || encoder.fault)) || (config.timed.mode && Motor_Limits()==3) || !current_ready ||
        !MotorIO_ReadCurrent(&raw, &clipped) || raw > 4095U || clipped) return false;
    uint32_t key = MotorIO_Lock();
    Encoder_Read(&encoder);
    bool safe = fault == reason && (config.timed.mode || (encoder.ready && !encoder.fault)) &&
        requested == MOTOR_STOP && active == MOTOR_STOP && !applied_duty;
    if (safe) {
        uint32_t now = MotorIO_Millis();
        moving_to = false; requested = MOTOR_STOP; duty = applied_duty = 0;
        renewed_at = service_at = current_at = now;
        fault = MOTOR_FAULT_NONE; state = MOTOR_STOPPED;
    }
    MotorIO_Unlock(key); return safe;
}

void Motor_Request(MotorDirection direction, unsigned percent)
{
    MotorSound_Cancel();
    uint32_t key = MotorIO_Lock();
    if (initialized && fault == MOTOR_FAULT_NONE && !user_stopping) {
        if (direction < MOTOR_STOP || direction > MOTOR_LOWER || percent > 100) {
            stop_at(MotorIO_Millis());
            trip(MOTOR_FAULT_EMERGENCY,MotorIO_Millis());
        } else if (direction == MOTOR_STOP || percent == 0) {
            Motor_UserStop();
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

void Motor_TestMode(bool enabled)
{
    Motor_Stop();
    uint32_t key=MotorIO_Lock();
    diagnostic=enabled;
    MotorIO_Unlock(key);
}

static void motor_tick(uint32_t now)
{
    timed_tick(now);
    uint32_t sound_key=MotorIO_Lock();sound_tick(now);MotorIO_Unlock(sound_key);
    if(MotorIO_CurrentRampActive()) {
        EncoderSnapshot e;
        bool had_height=height_valid;
        bool valid=!had_height || position_sample(&e);
        bool bound=(!diagnostic || ramp_target) && had_height && valid &&
            ((active==MOTOR_RAISE && e.counts>=high_count) || (active==MOTOR_LOWER && e.counts<=low_count));
        bool target=ramp_target && had_height && valid &&
            ((target_direction==MOTOR_RAISE && e.counts>=target_count) ||
             (target_direction==MOTOR_LOWER && e.counts<=target_count));
        bool stale=(uint32_t)(now-current_at)>=MOTOR_CURRENT_STALE_MS;
        bool deadline=(uint32_t)(now-cutoff_at)>=cutoff_ms+1U;
        if(!valid && !fault)trip(MOTOR_FAULT_ENCODER,now);
        else if((stale || deadline) && !fault)trip(MOTOR_FAULT_SENSE,now);
        else if(Motor_Limits() || !valid || bound || target || stale || deadline)MotorIO_Off();
    }
    if((user_stopping || fault!=MOTOR_FAULT_NONE) && active!=MOTOR_STOP && !MotorIO_CurrentRampActive())stop_at(now);
    if (!initialized || fault != MOTOR_FAULT_NONE || MotorSound_Driving()) return;
    uint8_t limits=held_limits(now);
    if(config.timed.mode && limits==3){trip(MOTOR_FAULT_SWITCH,now);return;}
    if(requested!=MOTOR_STOP && (limits & direction_limit(requested))) {
        limit_blocked|=direction_limit(requested);requested=MOTOR_STOP;moving_to=false;stop_at(now);return;
    }
    if(user_stopping){if(supervised)supervise_tick(now);return;}
    if (requested == MOTOR_STOP) { if (active != MOTOR_STOP) stop_at(now); return; }
    if (supervised) {
        supervise_tick(now);
        if (fault != MOTOR_FAULT_NONE || requested == MOTOR_STOP) return;
    }
    if ((uint32_t)(now - renewed_at) >= MOTOR_COMMAND_LEASE_MS) {
        trip(MOTOR_FAULT_TIMEOUT,now);
        return;
    }
    if (active != MOTOR_STOP && active != requested) stop_at(now);
    if (active == MOTOR_STOP) {
        if(sound_motion_guard(now)){state=MOTOR_REVERSING;return;}
        if (previous != MOTOR_STOP && previous != requested &&
            (uint32_t)(now - stopped_at) < MOTOR_REVERSE_MS) {
            state = MOTOR_REVERSING;
            return;
        }
        MotorDirection physical = direction_reversed ?
            (requested == MOTOR_RAISE ? MOTOR_LOWER : MOTOR_RAISE) : requested;
        if(supervised && !moving_to && !teaching && !diagnostic && !config.timed.mode) {
            EncoderSnapshot e;Encoder_Read(&e);
            if(!e.ready || e.fault){trip(MOTOR_FAULT_ENCODER,now);return;}
            progress_count=e.counts;progress_at=now;motion_epoch=e.epoch;
        }
        if(previous!=requested)timed_remainder=0; /* Directional denominators differ. */
        MotorIO_Direction(physical); /* PWM remains low throughout setup. */
        active = previous = requested; prepared_at = now; state = MOTOR_STARTING;
        current_at = now;
        return;
    }
    if ((uint32_t)(now - prepared_at) >= MOTOR_SETUP_MS) {
        /* Start once the actual direction/setup wait has elapsed, even at
           zero PWM during ramp. Actual wait is thus added, never guessed. */
        if(moving_to&&!move_clock_started){move_at=now;move_clock_started=true;}
        unsigned output=ramp_duty(moving_to?preset_cruise_duty:duty,now);
        if (moving_to && output>duty) output=duty; /* Approach curve has priority. */
        if(supervised && (!diagnostic || moving_to) && (!teaching || timed_verify) && height_valid) {
            EncoderSnapshot e;
            if(!position_sample(&e)) {trip(MOTOR_FAULT_ENCODER,now);return;}
            unsigned approach=limit_approach(moving_to?preset_cruise_duty:duty,e.counts,requested);
            if(output>approach)output=approach;
        }
        if (output && !excitation_started) {
            excitation_started=motion_sample_valid=true;motion_direction=active==MOTOR_LOWER;excitation_at=current_at=now;
            ring_at=ring_count=current_sum=0;last_stage=3;
            motion_current=(MotorCurrent){0};
            MotorIO_MotionCurrentStart(); /* Arm before the first PWM edge. */
            if(fault)return;
        }
        if (output || applied_duty) MotorIO_PWM(output);
        applied_duty = output;
        state = active == MOTOR_RAISE ? MOTOR_RAISING : MOTOR_LOWERING;
    }
}

/* ADC faults must not preempt a state transition and allow its remaining
   writes to re-enable PWM after stop. Nested existing locks preserve PRIMASK. */
void Motor_Tick1ms(uint32_t now)
{
    uint32_t key=MotorIO_Lock();motor_tick(now);MotorIO_Unlock(key);
}

MotorState Motor_GetState(void) { return state; }
MotorFault Motor_GetFault(void) { return fault; }

void Motor_ReadStatus(MotorStatus *status)
{
    if (status == NULL) return;
    uint32_t key = MotorIO_Lock();
    *status = (MotorStatus){.state = state, .fault = fault, .command = requested,
                           .direction = active, .duty_percent = MotorIO_CurrentRampActive()?MotorIO_StopRampDuty():applied_duty};
    MotorIO_Unlock(key);
}


void Motor_CurrentInit(void)
{
    current_ready = MotorIO_CurrentInit();
}

void Motor_ReadCurrent(MotorCurrent *current)
{
    if (!current) return;
    *current = (MotorCurrent){.state = MOTOR_CURRENT_UNAVAILABLE,.startup_clipped=motion_current.startup_clipped};
    if (!current_ready || MotorSound_Driving()) return;
    MotorStatus before, after;
    Motor_ReadStatus(&before);
    if ((before.state != MOTOR_RAISING && before.state != MOTOR_LOWERING && before.state != MOTOR_STOPPING) || !before.duty_percent) {
        current->state = MOTOR_CURRENT_OFF; return;
    }
    uint32_t key=MotorIO_Lock();*current=motion_current;MotorIO_Unlock(key);
    Motor_ReadStatus(&after);
    if(before.state!=after.state || before.direction!=after.direction || before.command!=after.command)
        current->state=MOTOR_CURRENT_OFF;
}


/* All shared changes use the same interrupt lock as the low-level controller.
   ADC acquisition/protection run in timer/ADC IRQs; SysTick independently enforces freshness,
   target/limit stopping, progress and run time even during LCD/foreground stalls. */
static void trip(MotorFault reason, uint32_t now)
{
    bool was_target=moving_to;
    requested = MOTOR_STOP; moving_to = false;user_stopping=false;
    bool fresh=fault==MOTOR_FAULT_NONE;
    if(fresh || reason!=fault)fault_detail=(MotorFaultDetail){0};
    unsigned duration=reason==MOTOR_FAULT_CURRENT?1:reason==MOTOR_FAULT_RUN_TIME?50:0;
    bool ramp=fresh && duration && !MotorSound_Driving() && applied_duty &&
              (duration==1?MotorIO_CurrentRampStart():MotorIO_StopRampStart(duration));
    if(ramp) {
        /* Latch first and reject every new command. Keep acquisition running
           during the bounded taper; internal preset cleanup waits for its end. */
        MotorSound_Cancel();cutoff_at=now;cutoff_ms=duration;stopped_at=now;ramp_target=was_target;
        /* Keep applied direction visible until physical OFF, so checkpoints
           cannot treat the taper as already stopped. */
    } else stop_at(now);
    fault = reason; state = MOTOR_FAULT;
}

void Motor_ReadFaultDetail(MotorFaultDetail *out)
{
    if(!out)return;
    uint32_t key=MotorIO_Lock();*out=fault_detail;MotorIO_Unlock(key);
}
static void current_trip(MotorFault reason,uint32_t now,unsigned d,unsigned stage,
                         uint32_t elapsed,unsigned limit,bool clipped)
{
    bool fresh=fault==MOTOR_FAULT_NONE;
    MotorFaultDetail detail={.reason=reason,.direction=d?MOTOR_LOWER:MOTOR_RAISE,
        .elapsed_ms=elapsed,.milliamps=clipped?0:motion_current.milliamps,
        .limit_milliamps=limit,.point=stage+1,.clipped=clipped,.current_valid=!clipped};
    trip(reason,now);
    if(fresh)fault_detail=detail; /* Capture before taper samples can change it. */
}

void Motor_CurrentError(void)
{
    uint32_t key=MotorIO_Lock();
    if(fault && MotorIO_CurrentRampActive())MotorIO_Off(); /* Preserve original latch. */
    else if(!fault && supervised && excitation_started && !MotorSound_Driving())
        trip(MOTOR_FAULT_SENSE,MotorIO_Millis());
    MotorIO_Unlock(key);
}
void Motor_CurrentSample(uint16_t raw,bool energized)
{
    uint32_t key=MotorIO_Lock(),now=MotorIO_Millis();
    if(fault && MotorIO_CurrentRampActive() && energized) {
        current_at=now;
        /* Startup permissions do not excuse clipping during a fault taper. */
        if(raw>=4090U){motion_current.state=MOTOR_CURRENT_CLIPPED;MotorIO_Off();}
    }
    bool runtime_taper=fault==MOTOR_FAULT_RUN_TIME && MotorIO_CurrentRampActive() && cutoff_ms==50;
    if(!energized || !motion_sample_valid || (fault && !runtime_taper) || MotorSound_Driving()) {
        MotorIO_Unlock(key);return;
    }
    current_at=now;
    unsigned d=motion_direction;
    const CurrentEnvelope *e=&config.envelope[d];
    uint32_t elapsed=now-excitation_at;
    unsigned stage=elapsed<e->time_ms[0]?0:elapsed<e->time_ms[1]?1:2;
    unsigned limit=stage<2?e->current_da[stage]*100U:
                   (d?config.lower_current_da:config.raise_current_da)*100U;
    bool bypass=!user_stopping && !runtime_taper && stage==0 && (config.startup_clip_flags&(1U<<d));
    if(stage!=last_stage){ring_count=ring_at=current_sum=0;last_stage=stage;}
    if(raw>4095 || (raw>=4090 && !bypass)) {
        motion_current.state=MOTOR_CURRENT_CLIPPED;
        if(raw<=4095)current_trip(MOTOR_FAULT_SENSE,now,d,stage,elapsed,limit,true);
        else trip(MOTOR_FAULT_SENSE,now);
        MotorIO_Unlock(key);return;
    }
    if(raw>=4090)motion_current.startup_clipped=true;
    if(ring_count==4)current_sum-=current_ring[ring_at];else ++ring_count;
    current_ring[ring_at]=raw;current_sum+=raw;ring_at=(ring_at+1)&3;
    motion_current.adc_raw=(current_sum+ring_count/2)/ring_count;
    const uint32_t divisor=4095U*MOTOR_CURRENT_SENSE_OHMS;
    motion_current.milliamps=((uint64_t)motion_current.adc_raw*MOTOR_CURRENT_VDDA_MV*MOTOR_CURRENT_RATIO+divisor/2)/divisor;
    motion_current.state=MOTOR_CURRENT_VALID;
    /* Four freshly acquired samples (~1ms), no old40ms overload delay.
       Unlimited is legal only during timed Point1; clipping is independent. */
    if(supervised && ring_count==4 && limit && motion_current.milliamps>limit) {
        if(runtime_taper) {
            if(MotorIO_CurrentRampStart()){cutoff_at=now;cutoff_ms=1;}
            else MotorIO_Off(); /* Retain original runtime fault. */
        } else {
            bool clipped=false;for(unsigned i=0;i<4;++i)if(current_ring[i]>=4090)clipped=true;
            current_trip(MOTOR_FAULT_CURRENT,now,d,stage,elapsed,limit,clipped);
        }
    }
    MotorIO_Unlock(key);
}

static bool position_sample(EncoderSnapshot *e)
{
    if(config.timed.mode){*e=(EncoderSnapshot){.ready=true,.counts=timed_height_q/65536};return height_valid && config.timed.status;}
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
    bool ok=initialized && supervised && current_ready && !fault && (config.timed.mode || (e.ready && !e.fault));
    if (ok) { teaching=true; motion_epoch=e.epoch; height_valid=false;timed_drive_ms=timed_area=0;timed_verify=false; }
    MotorIO_Unlock(key); return ok;
}
bool Motor_BeginTimed(bool verify,unsigned anchor_cm)
{
    if(!config.timed.mode || (verify && !config.timed.status) || !Motor_BeginTeach())return false;
    uint32_t key=MotorIO_Lock();timed_verify=verify;
    if(config.timed.status)timed_anchor(anchor_cm);
    MotorIO_Unlock(key);return true;
}
uint32_t Motor_TimedArea(void)
{
    uint32_t key=MotorIO_Lock();uint32_t value=timed_area;MotorIO_Unlock(key);return value;
}
void Motor_EndTeach(void)
{
    Motor_Stop(); uint32_t key=MotorIO_Lock(); teaching=false; height_valid=false; MotorIO_Unlock(key);
}

void Motor_Configure(const DeviceSettings *settings)
{
    Motor_Stop();
    uint32_t key = MotorIO_Lock();
    teaching=diagnostic=false; limit_blocked=limit_filter=0;
    limit_release_at[0]=limit_release_at[1]=MotorIO_Millis()-20U;
    if (!settings || Settings_Error(settings)) {
        supervised = true; height_valid = false;
        trip(MOTOR_FAULT_EMERGENCY, MotorIO_Millis());
    } else {
        if (!supervised || config.timed.mode != settings->timed.mode || config.counts_per_cm_centi != settings->counts_per_cm_centi ||
            config.encoder_reversed != settings->encoder_reversed ||
            config.counts_configured != settings->counts_configured) height_valid = false;
        config = *settings;Settings_TimedProfile(&config,false);supervised = true;timed_tick_at=MotorIO_Millis();
        if(config.timed.mode && !config.timed.status)height_valid=false;
        service_at = current_at = MotorIO_Millis();
        if(height_valid && config.timed.mode){low_count=config.min_cm*100;high_count=config.max_cm*100;}
        else if (height_valid) {
            low_count = reference_count + ((int64_t)config.min_cm * 100 - reference_height) * motion_scale() / 10000;
            high_count = reference_count + ((int64_t)config.max_cm * 100 - reference_height) * motion_scale() / 10000;
        }
    }
    MotorIO_Unlock(key);
}

bool Motor_RestoreHeightAt(int32_t centi_cm, int64_t count, uint32_t epoch)
{
    uint32_t key = MotorIO_Lock();
    if(config.timed.mode) {
        bool ok=supervised && config.timed.status && !MotorSound_Busy() && state==MOTOR_STOPPED && requested==MOTOR_STOP && !teaching && centi_cm>=-18000 && centi_cm<=36000;
        if(ok){timed_anchor(0);timed_height_q=(int64_t)centi_cm*65536;}
        MotorIO_Unlock(key);return ok;
    }
    EncoderSnapshot e; Encoder_Read(&e);
    bool valid = supervised && !MotorSound_Busy() && state == MOTOR_STOPPED && requested == MOTOR_STOP &&
        !teaching && config.counts_configured && e.epoch==epoch && count > INT64_MIN+2000000000LL &&
        count < INT64_MAX-2000000000LL && centi_cm >= -18000 && centi_cm <= 36000 &&
        e.ready && !e.fault && e.counts > INT64_MIN + 2000000000LL && e.counts < INT64_MAX - 2000000000LL;
    if (valid) {
        reference_count = count; reference_epoch = epoch; reference_height = centi_cm;
        low_count = count + ((int64_t)config.min_cm * 100 - centi_cm) * motion_scale() / 10000;
        high_count = count + ((int64_t)config.max_cm * 100 - centi_cm) * motion_scale() / 10000;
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
            Encoder_TravelCentiCm(e.counts - reference_count, motion_scale(), &travel);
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
    uint64_t denominator=(uint64_t)(config.max_cm-config.min_cm)*motion_scale();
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
    if(config.timed.mode && config.timed.status!=1)return "RECALIBRATE TIMED MODE";
    if (!config.timed.mode && !config.counts_configured) return "SET ENC SCALE";
    if (!position_sample(e)) return "SET CURRENT HEIGHT";
    if (cm < config.min_cm || cm > config.max_cm) return "TARGET OUTSIDE LIMITS";
    int64_t target = reference_count + ((int64_t)cm * 100 - reference_height) * motion_scale() / 10000;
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
    MotorSound_Cancel();target_reached=false;
    uint32_t key = MotorIO_Lock();
    EncoderSnapshot e;
    limit_blocked=0;
    bool valid = move_error(cm, &e) == NULL;
    if (valid) {
        target_count = reference_count + ((int64_t)cm * 100 - reference_height) * motion_scale() / 10000;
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
            decel_counts = ((uint64_t)config.decel_distance_mm * motion_scale() + 999U) / 1000U;
            uint64_t distance = remaining_counts(e.counts);
            if (decel_counts > distance) decel_counts = distance;
            duty = preset_duty(e.counts);
            renewed_at = move_at;
        }
    }
    MotorIO_Unlock(key); return valid;
}

bool Motor_MovingTo(void) { return moving_to || MotorIO_CurrentRampActive(); }
bool Motor_TakeTargetReached(void)
{
    uint32_t key=MotorIO_Lock();bool reached=target_reached;target_reached=false;
    MotorIO_Unlock(key);return reached;
}

static void supervise_tick(uint32_t now)
{
    if ((uint32_t)(now - service_at) >= MOTOR_COMMAND_LEASE_MS) {
        trip(MOTOR_FAULT_TIMEOUT, now); return;
    }
    if ((state == MOTOR_RAISING || state == MOTOR_LOWERING || state == MOTOR_STOPPING) && applied_duty &&
        (uint32_t)(now - current_at) >= MOTOR_CURRENT_STALE_MS) {
        trip(MOTOR_FAULT_SENSE, now); return;
    }
    EncoderSnapshot e;
    if (teaching) {
        if(config.timed.mode){
            if(timed_drive_ms>(uint32_t)config.max_run_seconds*2000U+5000U)trip(MOTOR_FAULT_RUN_TIME,now);
            return;
        }
        Encoder_Read(&e);
        if (!e.ready || e.fault || e.epoch!=motion_epoch) trip(MOTOR_FAULT_ENCODER,now);
        return;
    }
    bool had_reference = height_valid;
    bool position = position_sample(&e);
    if ((moving_to || had_reference) && !position) { trip(MOTOR_FAULT_ENCODER, now); return; }
    if (moving_to && position &&
        ((target_direction == MOTOR_RAISE && e.counts >= target_count) ||
         (target_direction == MOTOR_LOWER && e.counts <= target_count))) {
        requested = MOTOR_STOP; moving_to = false; stop_at(now);target_reached=true;return;
    }
    if (position && (!diagnostic || moving_to) && ((requested == MOTOR_RAISE && e.counts >= high_count) ||
                     (requested == MOTOR_LOWER && e.counts <= low_count))) {
        requested = MOTOR_STOP; moving_to = false; stop_at(now); return;
    }
    bool jog=!moving_to;
    if(jog) {
        /* Test mode bypasses direction/progress and soft height bounds only.
           Check decoded sign even without an absolute height reference. */
        if(diagnostic || config.timed.mode || active==MOTOR_STOP || requested==MOTOR_STOP)return;
        if(!e.ready || e.fault || e.epoch!=motion_epoch){trip(MOTOR_FAULT_ENCODER,now);return;}
    } else {
        duty = preset_duty(e.counts); /* Tick-level updates also cover LCD delays. */
        if (move_clock_started && (uint32_t)(now - move_at) >= move_runtime_ms) { trip(MOTOR_FAULT_RUN_TIME, now); return; }
        if(config.timed.mode)return; /* Time estimates cannot prove physical progress. */
    }
    MotorDirection expected=jog?active:target_direction;
    /* Require at least one decoded count per second. Track the best count so
       noise/oscillation cannot renew progress by returning to an old position. */
    if ((expected == MOTOR_RAISE && e.counts > progress_count) ||
        (expected == MOTOR_LOWER && e.counts < progress_count)) {
        progress_count = e.counts; progress_at = now;
    }
    uint32_t wrong = motion_scale() / 1000U; /* 0.1 cm. */
    if (wrong < 4) wrong = 4;
    /* Updating the best count above makes this backward distance nonnegative.
       Unsigned subtraction remains defined at either end of the64-bit range. */
    uint64_t backward=expected==MOTOR_RAISE ? (uint64_t)progress_count-(uint64_t)e.counts :
                                               (uint64_t)e.counts-(uint64_t)progress_count;
    if (backward>(uint64_t)wrong) {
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
    if (!supervised || MotorSound_Driving()) return;
    uint32_t now = MotorIO_Millis();
    /* Do not resurrect an expired lease: SysTick owns timeout detection. */
    uint32_t key = MotorIO_Lock();
    if (requested != MOTOR_STOP && (uint32_t)(now - service_at) >= MOTOR_COMMAND_LEASE_MS)
        trip(MOTOR_FAULT_TIMEOUT, now);
    service_at = now;
    if (moving_to && fault == MOTOR_FAULT_NONE) renewed_at = now;
    MotorIO_Unlock(key);
}

const char *Motor_FaultText(void)
{
    switch (fault) {
    case MOTOR_FAULT_SWITCH: return "LIMIT SWITCHES: RESET";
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

/* Parameters accepted on beep5861c76d; generator remains PWM2 bipolar. */
typedef struct {uint16_t hz,ms;} SoundNote;
static const SoundNote sound_notes[]={
    {160,55},{110,55},{1200,55},{1600,65},{900,90},{1200,90},{1600,180}
};
static const uint8_t sound_first[]={0,0,2,4},sound_lengths[]={2,0,2,3};
enum {SOUND_IDLE,SOUND_GUARD,SOUND_SETUP,SOUND_RUN,SOUND_GAP,SOUND_TAIL,SOUND_CLEANUP};
static volatile unsigned sound_phase,sound_pending,sound_event,sound_note;
static volatile bool sound_owned;
static bool sound_completed;
static bool (*sound_prepare)(void);
static uint32_t sound_at,sound_lease,sound_started,sound_epoch,sound_off_at;
static bool sound_guard, sound_excess;
static uint32_t sound_over_at,sound_sum;
static unsigned sound_samples;
#ifdef MOTOR_SOUND_DIAGNOSTICS
static MotorSoundStatus sound_stats;
#define SOUND_RECORD(statement) do { statement; } while(0)
#else
#define SOUND_RECORD(statement) do {} while(0)
#endif

bool MotorSound_Busy(void){return sound_owned || sound_pending!=0;}
bool MotorSound_Driving(void){return sound_owned;}
#ifdef MOTOR_SOUND_DIAGNOSTICS
void MotorSound_ReadStatus(MotorSoundStatus *out)
{
    if(!out)return;
    uint32_t key=MotorIO_Lock();*out=sound_stats;
    out->busy=MotorSound_Busy();out->driving=sound_owned;MotorIO_Unlock(key);
}
#endif
void MotorSound_Cancel(void)
{
    uint32_t key=MotorIO_Lock();
    if(sound_owned || sound_pending)SOUND_RECORD(sound_stats.last_reason=MOTOR_SOUND_STOPPED);
    sound_pending=0;
    if(sound_owned && (sound_phase!=SOUND_CLEANUP || sound_completed)) {
        MotorIO_Off();sound_off_at=MotorIO_Millis();
        sound_phase=SOUND_CLEANUP;sound_completed=false;SOUND_RECORD(++sound_stats.cancelled);
    }
    MotorIO_Unlock(key);
}
void MotorSound_Init(bool (*prepare)(void))
{
    MotorSound_Cancel();sound_prepare=prepare;
}
void MotorSound_Notify(MotorSoundEvent event)
{
    if((unsigned)event>=MOTOR_SOUND_COUNT || !sound_lengths[event] || config.sound_muted)return;
    uint32_t key=MotorIO_Lock();SOUND_RECORD(++sound_stats.requested[event]);
    SOUND_RECORD(sound_stats.last_event=event);
    /* All current latched faults are unsafe/unverified excitation conditions. */
    MotorSoundReason why=!sound_prepare || !MotorIO_SoundAvailable()?MOTOR_SOUND_NOT_READY:
        fault!=MOTOR_FAULT_NONE?MOTOR_SOUND_LATCHED_FAULT:
        requested!=MOTOR_STOP || active!=MOTOR_STOP?MOTOR_SOUND_MOTOR_BUSY:
        teaching?MOTOR_SOUND_TEACHING:
        sound_owned || sound_pending?MOTOR_SOUND_BUSY:MOTOR_SOUND_QUEUED;
    SOUND_RECORD(sound_stats.last_reason=why);
    if(why!=MOTOR_SOUND_QUEUED)SOUND_RECORD(++sound_stats.suppressed);
    else sound_pending=(unsigned)event+1U;
    MotorIO_Unlock(key);
}
static MotorSoundReason sound_blocked(EncoderSnapshot *encoder)
{
    Encoder_Read(encoder);
    if(!initialized || !supervised || !current_ready)return MOTOR_SOUND_NOT_READY;
    if(fault!=MOTOR_FAULT_NONE)return MOTOR_SOUND_LATCHED_FAULT;
    if(requested!=MOTOR_STOP || active!=MOTOR_STOP)return MOTOR_SOUND_MOTOR_BUSY;
    if(teaching)return MOTOR_SOUND_TEACHING;
    if(!config.timed.mode && (!encoder->ready || encoder->fault || (height_valid && encoder->epoch!=reference_epoch)))return MOTOR_SOUND_ENCODER;
    if(held_limits(MotorIO_Millis()))return MOTOR_SOUND_LIMIT_SWITCH;
    /* Operating Min/Max constrain translation, not the accepted short bipolar
       notifications. Keep physical end stops, reference epoch and all electrical
       protection; encoder counts still track any observed movement. */
    return MOTOR_SOUND_IDLE;
}
static unsigned sound_current_limit(void)
{
    return config.sound_current_da*100U;
}

static void sound_trip(MotorFault reason,uint32_t now,MotorSoundReason why,uint32_t milliamps);
void MotorSound_Service(bool touch_pressed)
{
    uint32_t key=MotorIO_Lock();
    if(touch_pressed){
        bool busy=MotorSound_Busy();(void)busy;MotorSound_Cancel();
        if(busy)SOUND_RECORD(sound_stats.last_reason=MOTOR_SOUND_TOUCH);
        MotorIO_Unlock(key);return;
    }
    uint32_t now=MotorIO_Millis();
    if(sound_owned) {
        if(sound_phase!=SOUND_CLEANUP && (uint32_t)(now-sound_lease)>=MOTOR_COMMAND_LEASE_MS)
            {sound_trip(MOTOR_FAULT_TIMEOUT,now,MOTOR_SOUND_LEASE,0);}
        else sound_lease=now;
        MotorIO_Unlock(key);return;
    }
    unsigned pending=sound_pending;
    if(!pending){MotorIO_Unlock(key);return;}
    EncoderSnapshot encoder;
    MotorSoundReason blocked=sound_blocked(&encoder);
    MotorIO_Unlock(key);
    if(blocked!=MOTOR_SOUND_IDLE || !sound_prepare()) {
        key=MotorIO_Lock();sound_pending=0;SOUND_RECORD(++sound_stats.suppressed);
        SOUND_RECORD(sound_stats.last_reason=blocked!=MOTOR_SOUND_IDLE?blocked:MOTOR_SOUND_HEIGHT_SAVE);
        MotorIO_Unlock(key);return;
    }
    /* Flash was stopped-only and completed before taking ownership. Recheck
       after it: interrupts may have stopped/invalidated the request meanwhile. */
    key=MotorIO_Lock();
    blocked=sound_blocked(&encoder);
    if(sound_pending==pending && blocked==MOTOR_SOUND_IDLE) {
        sound_pending=0;sound_owned=true;sound_completed=false;sound_event=pending-1U;sound_note=0;
        sound_phase=SOUND_GUARD;sound_at=sound_lease=MotorIO_Millis();
        sound_epoch=encoder.epoch;sound_excess=false;sound_sum=sound_samples=0;
        MotorIO_Off();
    } else {sound_pending=0;SOUND_RECORD(++sound_stats.suppressed);SOUND_RECORD(sound_stats.last_reason=blocked!=MOTOR_SOUND_IDLE?blocked:MOTOR_SOUND_STOPPED);}
    MotorIO_Unlock(key);
}
static void sound_trip(MotorFault reason,uint32_t now,MotorSoundReason why,uint32_t milliamps)
{
    if(fault==MOTOR_FAULT_NONE) {
        unsigned note=sound_note;
        if(sound_phase==SOUND_GAP && note)--note; /* Drain the preceding note. */
        if(note>=sound_lengths[sound_event])note=sound_lengths[sound_event]-1U;
        MotorFaultDetail detail={.reason=reason,.direction=MOTOR_STOP,
            .elapsed_ms=(sound_phase==SOUND_GUARD || sound_phase==SOUND_SETUP)?0:now-sound_started,
            .milliamps=milliamps,.limit_milliamps=sound_current_limit(),
            .clipped=why==MOTOR_SOUND_ACTIVE_CLIP,.sound_event=sound_event,.sound_note=note+1U,
            .current_valid=why==MOTOR_SOUND_CURRENT_LIMIT};
        trip(reason,now);fault_detail=detail;
    } else MotorSound_Cancel(); /* Never overwrite an emergency/earlier latch. */
    SOUND_RECORD(sound_stats.last_reason=why);
}

bool MotorSound_Sampling(void){return sound_owned && sound_phase!=SOUND_CLEANUP;}
void MotorSound_Sample(uint16_t raw,bool acquired_active)
{
    uint32_t key=MotorIO_Lock(),now=MotorIO_Millis();
    if(raw>4095U)sound_trip(MOTOR_FAULT_SENSE,now,MOTOR_SOUND_ADC_ERROR,0);
    else if(acquired_active) {
        SOUND_RECORD(++sound_stats.active_samples);
        if(raw>=4090U)sound_trip(MOTOR_FAULT_SENSE,now,MOTOR_SOUND_ACTIVE_CLIP,0);
        else {
            if(sound_samples==32){sound_samples=0;sound_sum=0;}
            sound_sum+=raw;++sound_samples;
            unsigned mean=(sound_sum+sound_samples/2U)/sound_samples;
            uint32_t mA=(uint32_t)(((uint64_t)mean*MOTOR_CURRENT_VDDA_MV*MOTOR_CURRENT_RATIO+
                (4095U*MOTOR_CURRENT_SENSE_OHMS)/2U)/(4095U*MOTOR_CURRENT_SENSE_OHMS));
            unsigned limit=sound_current_limit(); /* Independent saved audio ceiling. */
            if(mA>limit) {
                if(!sound_excess){sound_excess=true;sound_over_at=now;}
                if(mA>=limit*2U || (uint32_t)(now-sound_over_at)>=MOTOR_OVERCURRENT_MS)
                    sound_trip(MOTOR_FAULT_CURRENT,now,MOTOR_SOUND_CURRENT_LIMIT,mA);
            } else sound_excess=false;
        }

    } else if(raw>=4090U)SOUND_RECORD(++sound_stats.off_clipped);
    MotorIO_Unlock(key);
}
static void sound_tick(uint32_t now)
{
    if(!sound_owned)return;
    /* ADC IRQ continuously samples during playback. Drain a conversion which
       spans cancellation before restoring ordinary motion ownership. */
    int sample=2;
    if(sound_phase==SOUND_CLEANUP) {
        uint16_t raw;bool active;sample=MotorIO_CurrentPoll(&raw,&active,false);
        if(sample==1)MotorSound_Sample(raw,active);
        if(sample<0){sound_trip(MOTOR_FAULT_SENSE,now,MOTOR_SOUND_ADC_ERROR,0);sample=2;}
    } else if(!MotorIO_SoundSampleStart())sound_trip(MOTOR_FAULT_SENSE,now,MOTOR_SOUND_ADC_ERROR,0);
    if(sound_phase==SOUND_CLEANUP) {
        if(sample==0)return;
        MotorIO_SoundRestore();
        if(sound_completed && fault==MOTOR_FAULT_NONE){SOUND_RECORD(++sound_stats.completed[sound_event]);SOUND_RECORD(sound_stats.last_event=(MotorSoundEvent)sound_event);SOUND_RECORD(sound_stats.last_reason=MOTOR_SOUND_DONE);}
        sound_completed=false;sound_owned=false;sound_phase=SOUND_IDLE;
        /* A newly accepted motion command has not owned the service clock
           during audio. Begin its ordinary lease at this stopped handoff. */
        service_at=current_at=now;
        sound_guard=true;return;
    }
    EncoderSnapshot encoder;
    MotorSoundReason blocked=sound_blocked(&encoder);
    if(blocked!=MOTOR_SOUND_IDLE || (!config.timed.mode && encoder.epoch!=sound_epoch)) {
        if(!config.timed.mode && (!encoder.ready || encoder.fault || encoder.epoch!=sound_epoch))
            sound_trip(MOTOR_FAULT_ENCODER,now,MOTOR_SOUND_ENCODER,0);
        else {MotorSound_Cancel();SOUND_RECORD(sound_stats.last_reason=blocked);}
        return;
    }
    if((uint32_t)(now-sound_lease)>=MOTOR_COMMAND_LEASE_MS) {
        sound_trip(MOTOR_FAULT_TIMEOUT,now,MOTOR_SOUND_LEASE,0);return;
    }
    if(sound_phase==SOUND_RUN) {
        unsigned result=MotorIO_SoundResult();
        if(result==2 || (uint32_t)(now-sound_started)>=sound_notes[sound_first[sound_event]+sound_note].ms+22U) {
            sound_trip(MOTOR_FAULT_TIMEOUT,now,MOTOR_SOUND_TIMING,0);return;
        }
        if(result==3){MotorSound_Cancel();return;}
        if(result==1) {
            sound_at=sound_off_at=now;
            if(++sound_note==sound_lengths[sound_event])sound_phase=SOUND_TAIL;
            else sound_phase=SOUND_GAP;
        }
    } else if(sound_phase==SOUND_TAIL && (uint32_t)(now-sound_at)>=2U) {
        /* Complete only after the tagged last active conversion and off tail.
           Every note already ended at the negative-to-positive cycle boundary. */
        sound_completed=true;sound_phase=SOUND_CLEANUP;
    } else if((sound_phase==SOUND_GUARD && (uint32_t)(now-sound_at)>=250U) ||
              (sound_phase==SOUND_GAP && (uint32_t)(now-sound_at)>=28U)) {
        MotorIO_SoundDirection();sound_started=now;sound_phase=SOUND_SETUP;
    } else if(sound_phase==SOUND_SETUP && (uint32_t)(now-sound_started)>=2U) {
        const SoundNote *note=&sound_notes[sound_first[sound_event]+sound_note];
        MotorIO_SoundStart(note->hz,note->ms,config.sound_duty_pct);
        sound_started=now;sound_sum=sound_samples=0;sound_excess=false;
        sound_phase=SOUND_RUN;SOUND_RECORD(++sound_stats.notes_started);SOUND_RECORD(sound_stats.last_reason=MOTOR_SOUND_PLAYING);
    }
}

static bool sound_motion_guard(uint32_t now)
{
    if(sound_guard && (uint32_t)(now-sound_off_at)<MOTOR_REVERSE_MS)return true;
    sound_guard=false;return false;
}
static void sound_reset(void)
{
    sound_owned=false;sound_completed=false;sound_pending=0;sound_phase=SOUND_IDLE;sound_prepare=NULL;
    sound_guard=false;SOUND_RECORD(sound_stats=(MotorSoundStatus){.last_event=MOTOR_SOUND_COUNT});
}
