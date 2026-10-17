#ifndef INC_TOUCH_H_
#define INC_TOUCH_H_

#include <stdint.h>
#include <stdbool.h>
#include "touch_calibration.h"

void Touch_Init(void);
bool Touch_IsPressed(void);
bool Touch_ReadRawPoint(uint16_t *x, uint16_t *y);
void Touch_SetCalibration(const TouchCalibration *cal);

bool Touch_GetPoint(uint16_t *x, uint16_t *y);

void Touch_GetRaw(uint16_t *x,
                  uint16_t *y,
                  uint16_t *z1,
                  uint16_t *z2);

#endif
