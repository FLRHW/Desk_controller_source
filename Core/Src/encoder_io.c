#include "encoder_io.h"
#include "main.h"

uint32_t EncoderIO_Millis(void) { return HAL_GetTick(); }
uint32_t EncoderIO_Lock(void) { uint32_t key = __get_PRIMASK(); __disable_irq(); return key; }
void EncoderIO_Unlock(uint32_t key) { __set_PRIMASK(key); }
uint16_t EncoderIO_Counter(void) { return (uint16_t)LL_TIM_GetCounter(TIM4); }
uint8_t EncoderIO_AB(void)
{
    uint32_t pins = LL_GPIO_ReadInputPort(GPIOB);
    return ((pins & ENCa_filt_Pin) ? 1U : 0U) | ((pins & ENCb_filt_Pin) ? 2U : 0U);
}

void EncoderIO_Init(void)
{
    LL_APB1_GRP1_EnableClock(LL_APB1_GRP1_PERIPH_TIM4);
    LL_APB1_GRP1_ForceReset(LL_APB1_GRP1_PERIPH_TIM4);
    LL_APB1_GRP1_ReleaseReset(LL_APB1_GRP1_PERIPH_TIM4);
    LL_TIM_DisableCounter(TIM4);
    LL_TIM_SetClockSource(TIM4, LL_TIM_CLOCKSOURCE_INTERNAL);
    LL_TIM_SetPrescaler(TIM4, 0);
    LL_TIM_SetClockDivision(TIM4, LL_TIM_CLOCKDIVISION_DIV1);
    LL_TIM_SetAutoReload(TIM4, 65535);
    LL_TIM_SetEncoderMode(TIM4, LL_TIM_ENCODERMODE_X4_TI12);
    LL_TIM_IC_SetActiveInput(TIM4, LL_TIM_CHANNEL_CH1, LL_TIM_ACTIVEINPUT_DIRECTTI);
    LL_TIM_IC_SetActiveInput(TIM4, LL_TIM_CHANNEL_CH2, LL_TIM_ACTIVEINPUT_DIRECTTI);
    LL_TIM_IC_SetPrescaler(TIM4, LL_TIM_CHANNEL_CH1, LL_TIM_ICPSC_DIV1);
    LL_TIM_IC_SetPrescaler(TIM4, LL_TIM_CHANNEL_CH2, LL_TIM_ICPSC_DIV1);
    /* RISING selects non-inverted inputs here; TI12 still counts both edges. */
    LL_TIM_IC_SetPolarity(TIM4, LL_TIM_CHANNEL_CH1, LL_TIM_IC_POLARITY_RISING);
    LL_TIM_IC_SetPolarity(TIM4, LL_TIM_CHANNEL_CH2, LL_TIM_IC_POLARITY_RISING);
    /* ICxF=12: eight samples at fDTS/16 (~0.85 us at the board's 150 MHz).
       Existing board RC filtering remains in circuit; neither input is driven. */
    LL_TIM_IC_SetFilter(TIM4, LL_TIM_CHANNEL_CH1, LL_TIM_IC_FILTER_FDIV16_N8);
    LL_TIM_IC_SetFilter(TIM4, LL_TIM_CHANNEL_CH2, LL_TIM_IC_FILTER_FDIV16_N8);
    LL_TIM_SetCounter(TIM4, 0);
    LL_TIM_GenerateEvent_UPDATE(TIM4);
    LL_TIM_ClearFlag_UPDATE(TIM4);
    LL_GPIO_SetAFPin_0_7(GPIOB, ENCa_filt_Pin, LL_GPIO_AF_2);
    LL_GPIO_SetAFPin_0_7(GPIOB, ENCb_filt_Pin, LL_GPIO_AF_2);
    LL_GPIO_SetPinPull(GPIOB, ENCa_filt_Pin, LL_GPIO_PULL_NO);
    LL_GPIO_SetPinPull(GPIOB, ENCb_filt_Pin, LL_GPIO_PULL_NO);
    LL_GPIO_SetPinMode(GPIOB, ENCa_filt_Pin, LL_GPIO_MODE_ALTERNATE);
    LL_GPIO_SetPinMode(GPIOB, ENCb_filt_Pin, LL_GPIO_MODE_ALTERNATE);
    LL_TIM_CC_EnableChannel(TIM4, LL_TIM_CHANNEL_CH1 | LL_TIM_CHANNEL_CH2);
    LL_TIM_EnableCounter(TIM4);
}
