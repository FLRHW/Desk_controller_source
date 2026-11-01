#ifndef ENCODER_IO_H
#define ENCODER_IO_H
#include <stdint.h>
void EncoderIO_Init(void);
uint16_t EncoderIO_Counter(void);
uint8_t EncoderIO_AB(void);
uint32_t EncoderIO_Millis(void);
uint32_t EncoderIO_Lock(void);
void EncoderIO_Unlock(uint32_t saved);
#endif
