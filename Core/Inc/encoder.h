#ifndef ENCODER_H
#define ENCODER_H
#include <stdbool.h>
#include <stdint.h>

typedef struct {
    uint32_t epoch; /* Changes when zero/sign invalidates a height reference. */
    int64_t counts;
    int32_t counts_per_second;
    int8_t direction; /* +1 / -1 = last observed count direction; 0 = idle. */
    uint8_t ab;       /* Bit 0 = filtered A (PB6), bit 1 = filtered B (PB7). */
    bool fault, ready;
} EncoderSnapshot;

void Encoder_Init(void);
void Encoder_Tick1ms(uint32_t now);
void Encoder_Read(EncoderSnapshot *snapshot);
/* Reset the software count/rate/fault at the sampled hardware position.
   The running hardware counter is never reset, so later edges are retained. */
void Encoder_Zero(void);
/* Keep accumulated counts; reverse subsequent deltas and clear the rate window. */
void Encoder_SetReversed(bool reversed);
/* Relative travel in hundredths of cm. False for zero scale or display overflow. */
bool Encoder_TravelCentiCm(int64_t counts, uint32_t scale_centi, int32_t *travel);
#endif

