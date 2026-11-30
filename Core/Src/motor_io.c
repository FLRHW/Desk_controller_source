#include "motor_io.h"
#include "main.h"

static bool ready, pwm_enabled;
static unsigned last_duty;
static volatile bool sound_running, sound_positive;
static volatile unsigned sound_result=3;
static uint32_t sound_blank, sound_cycles;
static bool current_adc_ready;
static volatile bool motion_adc;
static volatile unsigned cutoff_steps;
static unsigned cutoff_counts,cutoff_total;
static void motion_timer_stop(void);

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
    NVIC_SetPriority(TIM2_IRQn,1); NVIC_EnableIRQ(TIM2_IRQn);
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
    sound_running=false;cutoff_steps=0;
    if(current_adc_ready)motion_timer_stop();
    if(sound_result==0)sound_result=3;
    LL_TIM_DisableIT_UPDATE(TIM2);
    NVIC_ClearPendingIRQ(TIM2_IRQn);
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
        LL_TIM_OC_EnablePreload(TIM2,LL_TIM_CHANNEL_CH1);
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


/* ADC1 is owned by motion/audio supervision, PA0 = ADC1_IN1. These settings
   mirror Touch.ioc; no interrupt/DMA resource is shared with the display. */
static bool adc_pending, adc_active, audio_adc;
static uint32_t adc_at;

bool MotorIO_CurrentInit(void)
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
    LL_ADC_REG_SetContinuousMode(ADC1, LL_ADC_REG_CONV_SINGLE);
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
    adc_pending=audio_adc=motion_adc=false;
    LL_APB1_GRP1_EnableClock(LL_APB1_GRP1_PERIPH_TIM6);
    LL_APB1_GRP1_ForceReset(LL_APB1_GRP1_PERIPH_TIM6);
    LL_APB1_GRP1_ReleaseReset(LL_APB1_GRP1_PERIPH_TIM6);
    LL_TIM_SetPrescaler(TIM6,149); /*1MHz,250us updates independent of foreground. */
    LL_TIM_SetAutoReload(TIM6,MOTOR_CURRENT_SAMPLE_US-1);
    LL_TIM_GenerateEvent_UPDATE(TIM6);LL_TIM_ClearFlag_UPDATE(TIM6);
    NVIC_SetPriority(TIM6_DAC_IRQn,2);NVIC_EnableIRQ(TIM6_DAC_IRQn);
    LL_ADC_DisableIT_EOC(ADC1);
    NVIC_SetPriority(ADC1_2_IRQn,2);NVIC_EnableIRQ(ADC1_2_IRQn);
    current_adc_ready = true;
    return true;
}

/* Sample tag and trigger are atomic with respect to stop/timer interrupts.
   A sample crossing shutdown remains active; no whole block is discarded. */
int MotorIO_CurrentPoll(uint16_t *raw, bool *active, bool start)
{
    if(!current_adc_ready || !raw || !active)return -1;
    if(adc_pending) {
        if(!LL_ADC_IsActiveFlag_EOC(ADC1))
            return (uint32_t)(HAL_GetTick()-adc_at)>=2U?-1:0;
        *raw=LL_ADC_REG_ReadConversionData12(ADC1); *active=adc_active;
        adc_pending=false; return 1;
    }
    if(!start)return 2;
    uint32_t key=MotorIO_Lock();
    LL_ADC_ClearFlag_EOC(ADC1);LL_ADC_ClearFlag_EOS(ADC1);LL_ADC_ClearFlag_OVR(ADC1);
    adc_active=sound_running || (pwm_enabled && last_duty!=0);
    adc_at=HAL_GetTick();adc_pending=true;
    LL_ADC_REG_StartConversion(ADC1);
    MotorIO_Unlock(key);return 0;
}

/* Stop requests leave any in-flight conversion tagged as it began. */
static void motion_timer_stop(void)
{
    LL_TIM_DisableCounter(TIM6);LL_TIM_DisableIT_UPDATE(TIM6);
    LL_TIM_ClearFlag_UPDATE(TIM6);NVIC_ClearPendingIRQ(TIM6_DAC_IRQn);
    motion_adc=false;
}
void MotorIO_MotionCurrentStart(void)
{
    if(!current_adc_ready || audio_adc || adc_pending){Motor_CurrentError();return;}
    motion_adc=true;LL_ADC_EnableIT_EOC(ADC1);
    LL_TIM_SetCounter(TIM6,0);LL_TIM_ClearFlag_UPDATE(TIM6);
    LL_TIM_EnableIT_UPDATE(TIM6);LL_TIM_EnableCounter(TIM6);
}
bool MotorIO_CurrentRampActive(void){return cutoff_steps!=0;}
unsigned MotorIO_StopRampDuty(void)
{
    return cutoff_steps ? (cutoff_counts*cutoff_steps/cutoff_total+99U)/100U : 0;
}
bool MotorIO_CurrentRampStart(void){return MotorIO_StopRampStart(1);}
bool MotorIO_StopRampStart(unsigned milliseconds)
{
    if((milliseconds!=1 && milliseconds!=50) || !motion_adc || !pwm_enabled || !last_duty || sound_running || audio_adc)return false;
    /* A faster fault ramp starts from the existing reduced compare, never
       jumps back to the pre-stop duty. Repeated user stops are filtered above. */
    cutoff_counts=cutoff_steps ? cutoff_counts*cutoff_steps/cutoff_total : last_duty*(MOTOR_PWM_COUNTS/100U);
    cutoff_total=cutoff_steps=milliseconds*4U;
    /* Retain PWM preload: each reduced compare takes effect at the next
      15kHz boundary (<=67us), avoiding malformed mid-cycle pulses. Direction
       stays fixed; final OFF still forces the pin low at the selected deadline. */
    LL_TIM_SetCounter(TIM6,0);LL_TIM_ClearFlag_UPDATE(TIM6);
    NVIC_ClearPendingIRQ(TIM6_DAC_IRQn);
    return true;
}
void MotorIO_CurrentTimerIRQ(void)
{
    if(!LL_TIM_IsActiveFlag_UPDATE(TIM6))return;
    LL_TIM_ClearFlag_UPDATE(TIM6);
    if(!motion_adc)return;
    uint32_t key=MotorIO_Lock();
    /* A previous conversion must finish before the next scheduled trigger.
       Do not bunch catch-up readings after a delayed ISR. */
    if(adc_pending || LL_TIM_GetCounter(TIM6)>=50U)Motor_CurrentError();
    else {
        if(cutoff_steps) {
            if(Motor_Limits() || --cutoff_steps==0)MotorIO_Off();
            else LL_TIM_OC_SetCompareCH1(TIM2,cutoff_counts*cutoff_steps/cutoff_total);
        }
        if(motion_adc){uint16_t raw;bool active;(void)MotorIO_CurrentPoll(&raw,&active,true);}
    }
    MotorIO_Unlock(key);
}
bool MotorIO_ReadCurrent(uint16_t *raw,bool *clipped)
{
    /* Used only for stopped reset health checks, never steals the running ADC. */
    if(!current_adc_ready || !raw || !clipped || motion_adc || audio_adc)return false;
    uint32_t key=MotorIO_Lock();
    if(adc_pending){MotorIO_Unlock(key);return false;} /* Let tagged IRQ finish first. */
    LL_ADC_DisableIT_EOC(ADC1);NVIC_ClearPendingIRQ(ADC1_2_IRQn);
    MotorIO_Unlock(key);
    uint32_t at=HAL_GetTick();bool active;int result;
    do {result=MotorIO_CurrentPoll(raw,&active,true);
        if(result<0 || (uint32_t)(HAL_GetTick()-at)>=2U)return false;
    } while(result!=1);
    *clipped=*raw>=4090U;return true;
}

bool MotorIO_SoundAvailable(void){return ready && current_adc_ready;}
void MotorIO_SoundDirection(void){MotorIO_Direction(MOTOR_RAISE);}
unsigned MotorIO_SoundResult(void){return sound_result;}
void MotorIO_SoundRestore(void)
{
    MotorIO_Off();
    LL_ADC_DisableIT_EOC(ADC1);audio_adc=false;
    NVIC_ClearPendingIRQ(ADC1_2_IRQn);
    LL_TIM_SetAutoReload(TIM2,MOTOR_PWM_COUNTS-1U);
    LL_TIM_OC_SetMode(TIM2,LL_TIM_CHANNEL_CH1,LL_TIM_OCMODE_PWM1);
    LL_TIM_OC_SetCompareCH1(TIM2,0);
    LL_TIM_GenerateEvent_UPDATE(TIM2);LL_TIM_ClearFlag_UPDATE(TIM2);
}
void MotorIO_SoundStart(unsigned f,unsigned ms,unsigned drive_duty)
{
    uint32_t counts=150000000U/(2U*f);
    LL_TIM_SetAutoReload(TIM2,counts-1U);
    sound_blank=counts-(counts*drive_duty)/100U;
    if(sound_blank<3000U)sound_blank=3000U; /* Tested20-us minimum command blank. */
    LL_TIM_OC_SetMode(TIM2,LL_TIM_CHANNEL_CH1,LL_TIM_OCMODE_PWM2);
    LL_TIM_OC_SetCompareCH1(TIM2,sound_blank);
    LL_TIM_SetCounter(TIM2,0);LL_TIM_GenerateEvent_UPDATE(TIM2);
    LL_TIM_ClearFlag_UPDATE(TIM2);NVIC_ClearPendingIRQ(TIM2_IRQn);
    sound_positive=true;sound_cycles=(f*ms+999U)/1000U;
    sound_result=0;sound_running=true;
    LL_TIM_EnableIT_UPDATE(TIM2);LL_TIM_EnableCounter(TIM2);
    LL_GPIO_SetPinMode(PWM_GPIO_Port,PWM_Pin,LL_GPIO_MODE_ALTERNATE);
    LL_TIM_CC_EnableChannel(TIM2,LL_TIM_CHANNEL_CH1);
}
void MotorIO_SoundIRQ(void)
{
    if(!LL_TIM_IsActiveFlag_UPDATE(TIM2))return;
    LL_TIM_ClearFlag_UPDATE(TIM2);
    uint32_t key=MotorIO_Lock();
    if(!sound_running){MotorIO_Unlock(key);return;}
    if(!MotorSound_Driving() || Motor_GetFault()!=MOTOR_FAULT_NONE || Motor_Limits()) {
        MotorIO_Off();MotorIO_Unlock(key);return;
    }
    if(sound_blank && LL_TIM_GetCounter(TIM2)>=sound_blank) {
        sound_result=2;MotorIO_Off();MotorIO_Unlock(key);return;
    }
    if(!sound_positive && --sound_cycles==0U) {
        sound_result=1;MotorIO_Off();MotorIO_Unlock(key);return;
    }
    sound_positive=!sound_positive;
    GPIOB->BSRR=sound_positive ? (INa_Pin | ((uint32_t)INb_Pin<<16)) :
                                (INb_Pin | ((uint32_t)INa_Pin<<16));
    if(sound_positive)LL_GPIO_SetOutputPin(SEL0_GPIO_Port,SEL0_Pin);
    else LL_GPIO_ResetOutputPin(SEL0_GPIO_Port,SEL0_Pin);
    MotorIO_Unlock(key);
}

/* At native conversion cadence, not a1-kHz scheduler sampling grid. TIM2 IRQ
   has higher priority. Every conversion is individually tagged at its trigger. */
bool MotorIO_SoundSampleStart(void)
{
    if(!current_adc_ready)return false;
    if(adc_pending && (uint32_t)(HAL_GetTick()-adc_at)>=2U)return false;
    uint32_t key=MotorIO_Lock();
    if(!audio_adc){
        audio_adc=true;LL_ADC_EnableIT_EOC(ADC1);
        if(!adc_pending){uint16_t raw;bool active;(void)MotorIO_CurrentPoll(&raw,&active,true);}
    }
    MotorIO_Unlock(key);return true;
}
void MotorIO_SoundADCIRQ(void)
{
    if(!LL_ADC_IsActiveFlag_EOC(ADC1))return;
    uint16_t raw;bool active;
    if(adc_pending && LL_ADC_IsActiveFlag_OVR(ADC1)) {
        LL_ADC_ClearFlag_OVR(ADC1);adc_pending=false;
        if(audio_adc)MotorSound_Sample(4096,adc_active);else Motor_CurrentError();
        return;
    }
    if(MotorIO_CurrentPoll(&raw,&active,false)==1) {
        if(audio_adc)MotorSound_Sample(raw,active);
        else Motor_CurrentSample(raw,active);
    }
    if(!audio_adc){if(!motion_adc)LL_ADC_DisableIT_EOC(ADC1);return;}
    if(MotorSound_Sampling())(void)MotorIO_CurrentPoll(&raw,&active,true);
    else {audio_adc=false;LL_ADC_DisableIT_EOC(ADC1);}
}
