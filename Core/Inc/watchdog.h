#ifndef WATCHDOG_H
#define WATCHDOG_H
#include <stdbool.h>
/* USER CODE owns IWDG; no generated HAL init or ISR refresh. */
void Watchdog_Init(void); /* Once, before clock/peripheral waits; outputs low. */
void Watchdog_Tick(void); /* After both motor and encoder safety ticks return. */
void Watchdog_Service(void); /* Foreground only; requires new safety progress. */
bool Watchdog_WasReset(void); /* Captured before clearing RCC reset flags. */
#endif
