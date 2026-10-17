#include "device_settings.h"
#include <stddef.h>

void Settings_Default(DeviceSettings *s)
{
    *s = (DeviceSettings){.current_da = 1, .min_cm = 0, .max_cm = 180,
                         .memory_cm = {70, 100, 120}, .lower_pct = 50, .raise_pct = 50};
}

const char *Settings_Error(const DeviceSettings *s)
{
    if (s == NULL) return "INVALID SETTINGS";
    if (s->current_da < 1 || s->current_da > 50) return "CURRENT: 0.1-5 A";
    if (s->min_cm > 180 || s->max_cm > 180 || s->max_cm <= s->min_cm)
        return "NEED MIN < MAX";
    if (s->lower_pct > 100 || s->raise_pct > 100) return "SPEED: 0-100%";
    static const char *errors[] = {"M1 OUTSIDE LIMITS", "M2 OUTSIDE LIMITS", "M3 OUTSIDE LIMITS"};
    for (unsigned i = 0; i < 3; ++i)
        if (s->memory_cm[i] < s->min_cm || s->memory_cm[i] > s->max_cm) return errors[i];
    return NULL;
}

uint16_t Settings_Get(const DeviceSettings *s, SettingField f)
{
    switch (f) {
    case SET_CURRENT: return s->current_da;
    case SET_MIN: return s->min_cm;
    case SET_MAX: return s->max_cm;
    case SET_LOWER: return s->lower_pct;
    case SET_RAISE: return s->raise_pct;
    case SET_M1: case SET_M2: case SET_M3: return s->memory_cm[f - SET_M1];
    default: return 0;
    }
}

bool Settings_Set(DeviceSettings *s, SettingField f, uint16_t v)
{
    if (f >= SET_COUNT || f < 0) return false;
    uint16_t max = f == SET_CURRENT ? 50 : (f == SET_LOWER || f == SET_RAISE) ? 100 : 180;
    if (v > max || (f == SET_CURRENT && v < 1)) return false;
    switch (f) {
    case SET_CURRENT: s->current_da = v; break;
    case SET_MIN: s->min_cm = v; break;
    case SET_MAX: s->max_cm = v; break;
    case SET_LOWER: s->lower_pct = (uint8_t)v; break;
    case SET_RAISE: s->raise_pct = (uint8_t)v; break;
    default: s->memory_cm[f - SET_M1] = v; break;
    }
    return true;
}

bool Settings_Parse(SettingField f, const char *text, uint16_t *value)
{
    if (text == NULL || value == NULL || f < 0 || f >= SET_COUNT) return false;
    uint32_t whole = 0, tenth = 0;
    bool dot = false, digit = false, fractional = false;
    for (unsigned i = 0; text[i]; ++i) {
        char c = text[i];
        if (c == '.' && f == SET_CURRENT && !dot) { dot = true; continue; }
        if (c < '0' || c > '9') return false;
        digit = true;
        if (dot) {
            if (fractional) return false;
            tenth = (unsigned)(c - '0'); fractional = true;
        } else {
            whole = whole * 10 + (unsigned)(c - '0');
            if (whole > 180) return false;
        }
    }
    if (!digit) return false;
    uint32_t v = f == SET_CURRENT ? whole * 10 + tenth : whole;
    DeviceSettings test;
    Settings_Default(&test);
    if (!Settings_Set(&test, f, (uint16_t)v)) return false;
    *value = (uint16_t)v;
    return true;
}

bool Settings_InputAllowed(SettingField f, const char *text)
{
    if (text == NULL || f < 0 || f >= SET_COUNT) return false;
    if (text[0] == '\0') return true;
    if (text[0] == '0' && text[1] && text[1] != '.') return false;
    unsigned whole = 0, fractional = 0;
    bool dot = false;
    for (unsigned i = 0; text[i]; ++i) {
        char c = text[i];
        if (c == '.' && f == SET_CURRENT && !dot) { dot = true; continue; }
        if (c < '0' || c > '9') return false;
        if (dot) {
            if (++fractional > 1) return false;
            unsigned tenths = whole * 10 + (unsigned)(c - '0');
            if (tenths < 1 || tenths > 50) return false;
        } else {
            whole = whole * 10 + (unsigned)(c - '0');
            unsigned max = f == SET_CURRENT ? 5 : (f == SET_LOWER || f == SET_RAISE) ? 100 : 180;
            if (whole > max) return false;
        }
    }
    return true;
}

void Settings_Format(SettingField f, uint16_t v, char text[8])
{
    unsigned pos = 0;
    uint16_t whole = f == SET_CURRENT ? v / 10 : v;
    if (whole >= 100) text[pos++] = (char)('0' + whole / 100);
    if (whole >= 10) text[pos++] = (char)('0' + (whole / 10) % 10);
    text[pos++] = (char)('0' + whole % 10);
    if (f == SET_CURRENT) {
        text[pos++] = '.'; text[pos++] = (char)('0' + v % 10);
    }
    text[pos] = '\0';
}
