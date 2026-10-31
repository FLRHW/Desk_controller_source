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
