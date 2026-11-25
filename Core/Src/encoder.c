#include "encoder.h"
#include "encoder_io.h"
#include <stddef.h>

static volatile bool initialized, fault;
static bool direction_reversed;
static uint32_t epoch;
static volatile uint16_t previous;
static volatile int64_t total, window_delta;
static volatile int32_t rate;
static volatile int8_t last_direction;
static volatile uint32_t last_edge, window_at;

/* Hardware counts every qualified edge. SysTick extends its 16-bit count with
   signed modular differences: fewer than 32768 net counts between samples. */
static void sample(uint32_t now)
{
    uint16_t current = EncoderIO_Counter();
    uint16_t difference = (uint16_t)(current - previous);
    previous = current;
    if (difference == 0x8000U) { fault = true; return; } /* Ambiguous half-wrap. */
    int32_t delta = difference < 0x8000U ? difference : (int32_t)difference - 65536;
    if (direction_reversed) delta = -delta;
    if ((delta > 0 && total > INT64_MAX - delta) ||
        (delta < 0 && total < INT64_MIN - delta)) { fault = true; return; }
    total += delta;
    window_delta += delta;
    if (delta) { last_direction = delta > 0 ? 1 : -1; last_edge = now; }
    uint32_t elapsed = now - window_at;
    if (elapsed >= 100U) {
        int64_t speed = window_delta * 1000 / elapsed;
        rate = speed > INT32_MAX ? INT32_MAX : speed < INT32_MIN ? INT32_MIN : (int32_t)speed;
        window_delta = 0; window_at = now;
    }
}

void Encoder_Init(void)
{
    uint32_t key = EncoderIO_Lock();
    initialized = false; direction_reversed = false; ++epoch;
    EncoderIO_Init();
    previous = EncoderIO_Counter(); total = window_delta = 0;
    rate = last_direction = 0; fault = false;
    last_edge = window_at = EncoderIO_Millis();
    initialized = true;
    EncoderIO_Unlock(key);
}

void Encoder_Tick1ms(uint32_t now)
{
    if (initialized) sample(now);
}

void Encoder_Read(EncoderSnapshot *snapshot)
{
    if (snapshot == NULL) return;
    uint32_t key = EncoderIO_Lock(), now = EncoderIO_Millis();
    if (initialized) sample(now);
    *snapshot = (EncoderSnapshot){
        .epoch = epoch, .counts = total, .counts_per_second = rate, .fault = fault,
        .ready = initialized, .ab = initialized ? EncoderIO_AB() : 0,
        .direction = initialized && (uint32_t)(now - last_edge) < 250U ? last_direction : 0
    };
    EncoderIO_Unlock(key);
}

void Encoder_SetReversed(bool reversed)
{
    uint32_t key = EncoderIO_Lock(), now = EncoderIO_Millis();
    if (direction_reversed != reversed) {
        if (initialized) sample(now); /* Account for existing edges using the old sign. */
        direction_reversed = reversed; ++epoch;
        window_delta = 0; rate = last_direction = 0;
        window_at = last_edge = now;
    }
    EncoderIO_Unlock(key);
}

void Encoder_Zero(void)
{
    uint32_t key = EncoderIO_Lock();
    if (initialized) {
        ++epoch;
        previous = EncoderIO_Counter(); total = window_delta = 0;
        rate = last_direction = 0; fault = false;
        last_edge = window_at = EncoderIO_Millis();
    }
    EncoderIO_Unlock(key);
}

bool Encoder_TravelCentiCm(int64_t counts, uint32_t scale_centi, int32_t *travel)
{
    if (travel == NULL || scale_centi == 0 ||
        counts > INT64_MAX / 10000 || counts < INT64_MIN / 10000) return false;
    int64_t value = counts * 10000 / scale_centi;
    if (value > 999999999 || value < -999999999) return false;
    *travel = (int32_t)value;
    return true;
}

