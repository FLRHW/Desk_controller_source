#ifndef DEVICE_SETTINGS_H
#define DEVICE_SETTINGS_H
#include <stdbool.h>
#include <stdint.h>

#define SETTINGS_CURRENT_MAX_DA 80U /* 8.0 A, in0.1-A steps. */
#define SETTINGS_SOUND_DUTY_MAX 20U
#define SETTINGS_SOUND_DUTY_DEFAULT 4U
#define SETTINGS_COLOUR_COUNT 12U
#define SETTINGS_SAVER_TYPES 4U
#define SETTINGS_TEXT_CAPACITY 11U /* 1000000.00 plus terminator. */
#define SETTINGS_SCALE_MIN_CENTI 10U
#define SETTINGS_SCALE_MAX_CENTI 100000000U

typedef struct {
    uint16_t current_da[2]; /* Point 1:0=Unlimited; otherwise0.1..8 A. Point2:0.1..8 A. */
    uint16_t time_ms[2]; /* Absolute elapsed excitation times,0..5000 ms,T1<=T2. */
} CurrentEnvelope;
typedef struct {
    uint32_t area[2]; /* Integral of applied duty-percent*ms across physical span. */
    uint16_t low_cm, high_cm, ramp_ds, decel_mm;
    uint8_t lower_pct, raise_pct, min_pwm, status; /* status:0 absent,1 valid,2 recalibrate. */
    uint8_t mode, uncertain; /* mode:0 encoder,1 timed. */
    uint16_t reserved;
} TimedSettings;
typedef struct {
    uint32_t counts_per_cm_centi; /* Hundredths of decoded encoder counts/cm. */
    uint16_t raise_current_da, lower_current_da; /* Tenths of an amp; 1..80 means 0.1..8.0 A. */
    uint16_t min_cm, max_cm, memory_cm[3];
    uint8_t lower_pct, raise_pct;
    uint32_t colour_index; /* Swatch index: left to right, top to bottom. */
    uint16_t saver_seconds; /* 0 disables; otherwise 10..300 seconds without touch. */
    uint8_t saver_type; /* Time travel (former Blank ID), bounce, rain, stars. */
    uint8_t counts_configured; /* Scale explicitly set in counts/cm. */
    uint8_t text_colour_index, highlight_colour_index, value_colour_index;
    uint8_t light_mode; /* Zero: dark background. One: light background. */
    uint8_t motor_reversed, encoder_reversed; /* Independent logical directions. */
    uint8_t limits_swapped, limits_nc; /* Swap roles independently of NO/NC contact polarity. */
    int32_t saved_height_centi_cm; /* Last stopped position, 0.01 cm units. */
    uint8_t height_saved, height_dirty; /* Dirty means movement was not checkpointed. */
    uint8_t sound_current_da, sound_duty_pct; /* Independent0.1..8.0 A; shared1..20% duty, v22 byte43. */
    uint16_t decel_distance_mm; /* 0..1800 mm (0.0..180.0 cm); zero disables. */
    uint8_t min_pwm_pct; /* Approach floor, capped at the direction's cruise duty. */
    uint8_t sound_muted; /* Zero: notifications ON (legacy/default); one: OFF. */
    uint16_t max_run_seconds; /* Full configured-height-span travel time, 1..3600 s; default 120. */
    uint16_t startup_clip_flags; /* Development exception:bit0 Raise,bit1 Lower; only before T1. */
    uint16_t ramp_up_ds; /* 0..50 tenths of a second, zero disables. */
    uint16_t cal_low_cm, cal_high_cm;
    uint8_t cal_valid, scale_manual;
    uint32_t learned_scale_centi;
    CurrentEnvelope envelope[2]; /* Raise, Lower; Point3 uses existing steady limits. */
    TimedSettings timed;
} DeviceSettings;

typedef enum {
    SET_RAISE_CURRENT, SET_LOWER_CURRENT, SET_ENCODER_SCALE, SET_MIN, SET_MAX, SET_LOWER, SET_RAISE,
    SET_M1, SET_M2, SET_M3, SET_SAVER_TIME, SET_DECEL_DISTANCE, SET_MIN_PWM, SET_MAX_RUN_TIME, SET_RAMP_UP,
    SET_RAISE_I1, SET_RAISE_T1, SET_RAISE_I2, SET_RAISE_T2,
    SET_LOWER_I1, SET_LOWER_T1, SET_LOWER_I2, SET_LOWER_T2, SET_SOUND_CURRENT, SET_SOUND_DUTY, SET_COUNT
} SettingField;

typedef enum { THEME_BOXES, THEME_TEXT, THEME_HIGHLIGHT, THEME_VALUES, THEME_ROLES } ThemeRole;
unsigned Settings_ThemeIndex(const DeviceSettings *s, ThemeRole role);
bool Settings_SetTheme(DeviceSettings *s, ThemeRole role, unsigned index);
uint16_t Settings_Colour(unsigned index);
uint16_t Settings_ThemeColour(const DeviceSettings *s, ThemeRole role);
void Settings_Default(DeviceSettings *s);
void Settings_TimedProfile(DeviceSettings *s, bool accept);
const char *Settings_Error(const DeviceSettings *s);
uint32_t Settings_Get(const DeviceSettings *s, SettingField field);
bool Settings_Set(DeviceSettings *s, SettingField field, uint32_t value);
bool Settings_Parse(SettingField field, const char *text, uint32_t *value);
/* Accept only a valid value or a partial decimal that can become one. */
bool Settings_InputAllowed(SettingField field, const char *text);
/* Compute from decoded counts, never multiply x4 again. Does not change limits/presets. */
bool Settings_Teach(DeviceSettings *s, unsigned low, unsigned high, int64_t delta);
bool Settings_RestoreScale(DeviceSettings *s);
bool Settings_EnvelopeField(SettingField f);
bool Settings_EnvelopeTime(SettingField f);
bool Settings_EnvelopeUnlimited(SettingField f);
void Settings_InitEnvelopes(DeviceSettings *s);
unsigned Settings_Decimals(SettingField field);
void Settings_Format(SettingField field, uint32_t value, char text[SETTINGS_TEXT_CAPACITY]);
#endif

