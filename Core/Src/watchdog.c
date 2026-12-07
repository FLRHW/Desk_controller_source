#include "main.h"
#include "watchdog.h"

static volatile uint32_t ticks;
static uint32_t observed;
static bool watchdog_reset;

void Watchdog_Init(void)
{
    /* Preload OFF before enabling GPIO outputs, even before crystal startup.
       SWD pins are untouched. MX_GPIO_Init/Motor_Init retain these safe levels. */
    LL_AHB2_GRP1_EnableClock(LL_AHB2_GRP1_PERIPH_GPIOA | LL_AHB2_GRP1_PERIPH_GPIOB);
    LL_GPIO_ResetOutputPin(GPIOA, PWM_Pin | SEL0_Pin);
    LL_GPIO_ResetOutputPin(GPIOB, INa_Pin | INb_Pin);
    LL_GPIO_SetPinMode(GPIOA, PWM_Pin, LL_GPIO_MODE_OUTPUT);
    LL_GPIO_SetPinMode(GPIOA, SEL0_Pin, LL_GPIO_MODE_OUTPUT);
    LL_GPIO_SetPinMode(GPIOB, INa_Pin, LL_GPIO_MODE_OUTPUT);
    LL_GPIO_SetPinMode(GPIOB, INb_Pin, LL_GPIO_MODE_OUTPUT);
    watchdog_reset = LL_RCC_IsActiveFlag_IWDGRST() != 0;
    LL_RCC_ClearResetFlags();
#ifdef WATCHDOG_DEBUG_FREEZE
    LL_DBGMCU_APB1_GRP1_FreezePeriph(LL_DBGMCU_APB1_GRP1_IWDG_STOP);
#else
    LL_DBGMCU_APB1_GRP1_UnFreezePeriph(LL_DBGMCU_APB1_GRP1_IWDG_STOP);
#endif
    /* Start first: a stuck update wait is itself covered. Software-started
       IWDG starts LSI automatically. PR=3 divides by32, RLR=1999: 2s at32kHz,
       1.882..2.170s for the datasheet29.5..34kHz range. Window disabled. */
    IWDG->KR = 0xCCCCU;
    IWDG->KR = 0x5555U;
    IWDG->PR = 3U;
    IWDG->RLR = 1999U;
    IWDG->WINR = 4095U;
    while (IWDG->SR != 0U) {}
    IWDG->KR = 0xAAAAU;
    observed = ticks;
}

void Watchdog_Tick(void) { ++ticks; }
bool Watchdog_WasReset(void) { return watchdog_reset; }
void Watchdog_Service(void)
{
    uint32_t progress = ticks;
    if (progress != observed) {
        observed = progress;
        IWDG->KR = 0xAAAAU;
    }
}
