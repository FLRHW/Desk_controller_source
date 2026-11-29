#include "motor_io.h"
#include "main.h"

static bool ready, pwm_enabled;
static unsigned last_duty;

uint32_t MotorIO_Millis(void) { return HAL_GetTick(); }
uint32_t MotorIO_Lock(void) { uint32_t key = __get_PRIMASK(); __disable_irq(); return key; }
void MotorIO_Unlock(uint32_t key) { __set_PRIMASK(key); }

bool MotorIO_Init(void)
{
    LL_APB1_GRP1_EnableClock(LL_APB1_GRP1_PERIPH_TIM2);
    LL_APB1_GRP1_ForceReset(LL_APB1_GRP1_PERIPH_TIM2);
    LL_APB1_GRP1_ReleaseReset(LL_APB1_GRP1_PERIPH_TIM2);
    ready = true;
    MotorIO_Off();
    /* APB1 timer clock must agree with Touch.ioc: 150 MHz / 10000 = 15 kHz. */
    if (SystemCoreClock != MOTOR_PWM_HZ * MOTOR_PWM_COUNTS ||
        LL_RCC_GetAPB1Prescaler() != LL_RCC_APB1_DIV_1) return false;
    LL_TIM_DisableCounter(TIM2);
    LL_TIM_SetPrescaler(TIM2, 0);
    LL_TIM_SetCounterMode(TIM2, LL_TIM_COUNTERMODE_UP);
    LL_TIM_SetAutoReload(TIM2, MOTOR_PWM_COUNTS - 1);
    LL_TIM_EnableARRPreload(TIM2);
    LL_TIM_SetClockSource(TIM2, LL_TIM_CLOCKSOURCE_INTERNAL);
    LL_TIM_OC_SetMode(TIM2, LL_TIM_CHANNEL_CH1, LL_TIM_OCMODE_PWM1);
    LL_TIM_OC_SetPolarity(TIM2, LL_TIM_CHANNEL_CH1, LL_TIM_OCPOLARITY_HIGH);
    LL_TIM_OC_EnablePreload(TIM2, LL_TIM_CHANNEL_CH1);
    LL_TIM_OC_SetCompareCH1(TIM2, 0);
    LL_TIM_GenerateEvent_UPDATE(TIM2);
    LL_GPIO_SetPinSpeed(PWM_GPIO_Port, PWM_Pin, LL_GPIO_SPEED_FREQ_MEDIUM);
    LL_GPIO_SetAFPin_8_15(PWM_GPIO_Port, PWM_Pin, LL_GPIO_AF_1);
    return true;
}

uint8_t MotorIO_Limits(void)
{
    /* External 10k pull-ups and RC filters; report GND level, before NO/NC mapping.
       One GPIO snapshot samples both inputs without changing their configuration. */
    uint32_t levels=LL_GPIO_ReadInputPort(GPIOA);
    return ((levels & BOT_filt_Pin) ? 0U : 1U) | ((levels & TOP_filt_Pin) ? 0U : 2U);
}

void MotorIO_Off(void)
{
    if (!ready) return;
    /* Disable the waveform and force the pin low before changing direction.
       GPIO gating also guarantees low at 100% duty, without waiting for ARR. */
    LL_TIM_CC_DisableChannel(TIM2, LL_TIM_CHANNEL_CH1);
    LL_GPIO_ResetOutputPin(PWM_GPIO_Port, PWM_Pin);
    LL_GPIO_SetPinMode(PWM_GPIO_Port, PWM_Pin, LL_GPIO_MODE_OUTPUT);
    LL_TIM_DisableCounter(TIM2);
    LL_TIM_OC_SetCompareCH1(TIM2, 0);
    LL_GPIO_ResetOutputPin(GPIOB, INa_Pin | INb_Pin);
    LL_GPIO_ResetOutputPin(SEL0_GPIO_Port, SEL0_Pin);
    pwm_enabled = false; last_duty = 0;
}

void MotorIO_Direction(MotorDirection direction)
{
    MotorIO_Off();
    if (direction == MOTOR_RAISE) {
        LL_GPIO_SetOutputPin(INa_GPIO_Port, INa_Pin);
        LL_GPIO_SetOutputPin(SEL0_GPIO_Port, SEL0_Pin); /* Select HSDA sensing. */
    } else if (direction == MOTOR_LOWER) {
        LL_GPIO_SetOutputPin(INb_GPIO_Port, INb_Pin); /* SEL0=0 selects HSDB. */
    }
}

void MotorIO_PWM(unsigned percent)
{
    if (pwm_enabled && percent == last_duty) return;
    LL_TIM_OC_SetCompareCH1(TIM2, percent * (MOTOR_PWM_COUNTS / 100));
    if (!pwm_enabled) {
        LL_TIM_SetCounter(TIM2, 0);
        LL_TIM_GenerateEvent_UPDATE(TIM2);
        /* Start counting while the GPIO still forces low. An interrupt
           between these writes cannot leave a high pulse with a stopped timer. */
        LL_TIM_EnableCounter(TIM2);
        LL_GPIO_SetPinMode(PWM_GPIO_Port, PWM_Pin, LL_GPIO_MODE_ALTERNATE);
        LL_TIM_CC_EnableChannel(TIM2, LL_TIM_CHANNEL_CH1);
        pwm_enabled = true;
    }
    last_duty = percent;
}


/* ADC1 is owned by this diagnostic path, PA0 = ADC1_IN1. These settings
   mirror Touch.ioc; no interrupt/DMA resource is shared with the display. */
static bool current_adc_ready;

static bool current_init(bool single)
{
    current_adc_ready = false;
    if (SystemCoreClock != 150000000U) return false;
    LL_AHB2_GRP1_EnableClock(LL_AHB2_GRP1_PERIPH_ADC12);
    LL_AHB2_GRP1_ForceReset(LL_AHB2_GRP1_PERIPH_ADC12);
    LL_AHB2_GRP1_ReleaseReset(LL_AHB2_GRP1_PERIPH_ADC12);
    LL_GPIO_SetPinMode(MOT_CS_GPIO_Port, MOT_CS_Pin, LL_GPIO_MODE_ANALOG);
    LL_GPIO_SetPinPull(MOT_CS_GPIO_Port, MOT_CS_Pin, LL_GPIO_PULL_NO);
    LL_RCC_SetADCClockSource(LL_RCC_ADC12_CLKSOURCE_PLL);
    LL_ADC_SetCommonClock(__LL_ADC_COMMON_INSTANCE(ADC1), LL_ADC_CLOCK_ASYNC_DIV1);
    LL_ADC_DisableDeepPowerDown(ADC1);
    LL_ADC_EnableInternalRegulator(ADC1);
    LL_mDelay(1); /* Exceeds the regulator's 20-us startup time. */
    LL_ADC_SetResolution(ADC1, LL_ADC_RESOLUTION_12B);
    LL_ADC_SetDataAlignment(ADC1, LL_ADC_DATA_ALIGN_RIGHT);
    LL_ADC_SetChannelSingleDiff(ADC1, LL_ADC_CHANNEL_1, LL_ADC_SINGLE_ENDED);
    LL_ADC_SetChannelSamplingTime(ADC1, LL_ADC_CHANNEL_1, LL_ADC_SAMPLINGTIME_247CYCLES_5);
    LL_ADC_REG_SetTriggerSource(ADC1, LL_ADC_REG_TRIG_SOFTWARE);
    LL_ADC_REG_SetSequencerLength(ADC1, LL_ADC_REG_SEQ_SCAN_DISABLE);
    LL_ADC_REG_SetSequencerRanks(ADC1, LL_ADC_REG_RANK_1, LL_ADC_CHANNEL_1);
    LL_ADC_REG_SetContinuousMode(ADC1, single ? LL_ADC_REG_CONV_SINGLE : LL_ADC_REG_CONV_CONTINUOUS);
    LL_ADC_REG_SetOverrun(ADC1, LL_ADC_REG_OVR_DATA_OVERWRITTEN);
    LL_ADC_StartCalibration(ADC1, LL_ADC_SINGLE_ENDED);
    uint32_t start = HAL_GetTick();
    while (LL_ADC_IsCalibrationOnGoing(ADC1))
        if ((uint32_t)(HAL_GetTick() - start) >= 2U) return false;
    LL_mDelay(1); /* Calibration-to-enable guard, well above four ADC cycles. */
    LL_ADC_ClearFlag_ADRDY(ADC1);
    LL_ADC_Enable(ADC1);
    start = HAL_GetTick();
    while (!LL_ADC_IsActiveFlag_ADRDY(ADC1))
        if ((uint32_t)(HAL_GetTick() - start) >= 2U) return false;
    if (!single) LL_ADC_REG_StartConversion(ADC1);
    current_adc_ready = true;
    return true;
}

bool MotorIO_CurrentInit(void) { return current_init(false); }
bool MotorIO_CurrentInitSingle(void) { return current_init(true); }

/* Single conversion: tag at trigger with interrupts masked. A conversion
   crossing a stop is conservatively active, never discarded as off-state. */
bool MotorIO_ReadCurrentSample(bool (*is_active)(void), uint16_t *raw, bool *active)
{
    if (!current_adc_ready || !is_active || !raw || !active) return false;
    uint32_t key = MotorIO_Lock();
    if (LL_ADC_REG_IsConversionOngoing(ADC1)) {
        MotorIO_Unlock(key);
        return false;
    }
    LL_ADC_ClearFlag_EOC(ADC1);
    LL_ADC_ClearFlag_EOS(ADC1);
    LL_ADC_ClearFlag_OVR(ADC1);
    *active = is_active();
    LL_ADC_REG_StartConversion(ADC1);
    MotorIO_Unlock(key);
    uint32_t at = HAL_GetTick();
    while (!LL_ADC_IsActiveFlag_EOC(ADC1))
        if ((uint32_t)(HAL_GetTick()-at)>=2U) return false;
    *raw = LL_ADC_REG_ReadConversionData12(ADC1);
    return true;
}

bool MotorIO_ReadCurrent(uint16_t *raw, bool *clipped)
{
    if (!current_adc_ready || !raw || !clipped) return false;
    uint32_t start = HAL_GetTick(), sum = 0;
    *clipped = false;
    LL_ADC_ClearFlag_EOC(ADC1);
    LL_ADC_ClearFlag_OVR(ADC1);
    /* 32 fresh asynchronous samples span about 0.55 ms at 15 MHz ADC clock,
       averaging several 15-kHz PWM periods. HS sensing stays selected during
       PWM recirculation. A single timeout bounds the whole read to 2 ms. */
    for (unsigned i = 0; i < 32; ++i) {
        while (!LL_ADC_IsActiveFlag_EOC(ADC1))
            if ((uint32_t)(HAL_GetTick() - start) >= 2U) return false;
        uint16_t sample = LL_ADC_REG_ReadConversionData12(ADC1);
        if (sample >= 4090U) *clipped = true;
        sum += sample;
    }
    *raw = (uint16_t)((sum + 16U) / 32U);
    return true;
}
