#ifndef DEVICE_SETTINGS_H
#define DEVICE_SETTINGS_H
#include <stdbool.h>
#include <stdint.h>

#define SETTINGS_COLOUR_COUNT 8U
#define SETTINGS_SAVER_TYPES 4U

typedef struct {
    uint32_t ratio_centi; /* Hundredths of rev/cm; 10..100000. */
    uint16_t raise_current_da, lower_current_da; /* Tenths of an amp; 1..50 means 0.1..5.0 A. */
    uint16_t min_cm, max_cm, memory_cm[3];
    uint8_t lower_pct, raise_pct;
    uint32_t colour_index; /* Palette index; zero preserves the original grey. */
    uint16_t saver_seconds; /* 10..300 seconds without touch. */
    uint8_t saver_type, reserved; /* Blank, bounce, sweep, stars. */
} DeviceSettings;

typedef enum {
    SET_RAISE_CURRENT, SET_LOWER_CURRENT, SET_RATIO, SET_MIN, SET_MAX, SET_LOWER, SET_RAISE,
    SET_M1, SET_M2, SET_M3, SET_SAVER_TIME, SET_COUNT
} SettingField;

uint16_t Settings_Colour(unsigned index);
void Settings_Default(DeviceSettings *s);
const char *Settings_Error(const DeviceSettings *s);
uint32_t Settings_Get(const DeviceSettings *s, SettingField field);
bool Settings_Set(DeviceSettings *s, SettingField field, uint32_t value);
bool Settings_Parse(SettingField field, const char *text, uint32_t *value);
/* Accept only a valid value or a partial decimal that can become one. */
bool Settings_InputAllowed(SettingField field, const char *text);
unsigned Settings_Decimals(SettingField field);
void Settings_Format(SettingField field, uint32_t value, char text[8]);
#endif
