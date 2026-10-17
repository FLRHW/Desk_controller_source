#ifndef TOUCH_CALIBRATION_H
#define TOUCH_CALIBRATION_H

#include <stdbool.h>
#include <stdint.h>
#include "device_settings.h"

typedef struct {
    /* x = (c[0]*raw_x + c[1]*raw_y + c[2])/65536; similarly c[3..5] for y. */
    int32_t c[6];
} TouchCalibration;

bool TouchCal_Build(TouchCalibration *cal, const uint16_t raw[3][2],
                    const uint16_t screen[3][2]);
bool TouchCal_Apply(const TouchCalibration *cal, uint16_t raw_x, uint16_t raw_y,
                    uint16_t *x, uint16_t *y);
bool TouchCal_Load(TouchCalibration *cal);
bool TouchCal_Save(const TouchCalibration *cal);
bool TouchCal_LoadSettings(DeviceSettings *settings);
bool TouchCal_SaveSettings(const TouchCalibration *cal, const DeviceSettings *settings);

#endif
