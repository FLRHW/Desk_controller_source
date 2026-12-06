#include "device_settings.h"
#include <stddef.h>

uint16_t Settings_Colour(unsigned index)
{
    /* Same order as the screen: left to right, then top to bottom.
       Edit these RGB565 values directly to tune the matching swatches. */
    static const uint16_t colours[SETTINGS_COLOUR_COUNT] = {
    	0xf816, /*  0: magenta    - row 1, column 1 */
        0xF802, /*  1: red        - row 1, column 2 */
        0xFD40, /*  2: orange     - row 1, column 3 */
        0xFFE0, /*  3: yellow     - row 1, column 4 */
        0x07E0, /*  4: green      - row 2, column 1 */
        0x07FF, /*  5: cyan       - row 2, column 2 */
        0x001F, /*  6: blue       - row 2, column 3 */
		0xc81b, /*  7: violet     - row 2, column 4 */
        0x0000, /*  8: black      - row 3, column 1 */
        0x8410, /*  9: dark grey  - row 3, column 2 */
        0xD6BA, /* 10: light grey - row 3, column 3 */
        0xFFFF  /* 11: white      - row 3, column 4 */
    };
    return colours[index < SETTINGS_COLOUR_COUNT ? index : 0];
}

uint16_t Settings_ThemeColour(const DeviceSettings *s, ThemeRole role)
{
    uint16_t colour = Settings_Colour(Settings_ThemeIndex(s, role));
    /* Preserve the selected swatch exactly in either display mode. Only a
       foreground equal to the background needs the opposite neutral ink. */
    uint16_t background = s->light_mode ? 0xffffU : 0;
    return colour == background ? (uint16_t)~background : colour;
}

unsigned Settings_ThemeIndex(const DeviceSettings *s, ThemeRole role)
{
    switch (role) {
    case THEME_BOXES: return s->colour_index;
    case THEME_TEXT: return s->text_colour_index;
    case THEME_HIGHLIGHT: return s->highlight_colour_index;
    case THEME_VALUES: return s->value_colour_index;
    default: return 0;
    }
}

bool Settings_SetTheme(DeviceSettings *s, ThemeRole role, unsigned index)
{
    if (!s || index >= SETTINGS_COLOUR_COUNT) return false;
    switch (role) {
    case THEME_BOXES: s->colour_index = index; break;
    case THEME_TEXT: s->text_colour_index = (uint8_t)index; break;
    case THEME_HIGHLIGHT: s->highlight_colour_index = (uint8_t)index; break;
    case THEME_VALUES: s->value_colour_index = (uint8_t)index; break;
    default: return false;
    }
    return true;
}

bool Settings_EnvelopeField(SettingField f){return f>=SET_RAISE_I1 && f<=SET_LOWER_T2;}
bool Settings_EnvelopeTime(SettingField f){return Settings_EnvelopeField(f)&&((f-SET_RAISE_I1)&1);}
bool Settings_EnvelopeUnlimited(SettingField f){return f==SET_RAISE_I1||f==SET_LOWER_I1;}
void Settings_InitEnvelopes(DeviceSettings *s)
{
    s->startup_clip_flags=0;
    for(unsigned d=0;d<2;++d){
        uint16_t limit=d?s->lower_current_da:s->raise_current_da;
        s->envelope[d]=(CurrentEnvelope){.current_da={limit,limit},.time_ms={0,0}};
    }
}

void Settings_TimedProfile(DeviceSettings *s, bool accept)
{
    TimedSettings *t=&s->timed;
    bool same=t->raise_pct==s->raise_pct && t->lower_pct==s->lower_pct &&
        t->ramp_ds==s->ramp_up_ds && t->decel_mm==s->decel_distance_mm && t->min_pwm==s->min_pwm_pct;
    if(accept){t->raise_pct=s->raise_pct;t->lower_pct=s->lower_pct;t->ramp_ds=s->ramp_up_ds;
        t->decel_mm=s->decel_distance_mm;t->min_pwm=s->min_pwm_pct;t->status=1;}
    else if(t->status && !same)t->status=2;
}

void Settings_Default(DeviceSettings *s)
{
    *s = (DeviceSettings){.counts_per_cm_centi = 100, .raise_current_da = 1, .lower_current_da = 1, .min_cm = 0, .max_cm = 180,
                         .memory_cm = {70, 100, 120}, .lower_pct = 50, .raise_pct = 50, .saver_seconds = 60, .colour_index = 10, .text_colour_index = 11,
                         .highlight_colour_index = 4, .value_colour_index = 4, .max_run_seconds = 120, .sound_current_da = 30, .sound_duty_pct = SETTINGS_SOUND_DUTY_DEFAULT};
    Settings_InitEnvelopes(s);
}

const char *Settings_Error(const DeviceSettings *s)
{
    if (s == NULL) return "INVALID SETTINGS";
    const TimedSettings *t=&s->timed;
    if(t->mode>1 || t->uncertain>1 || t->status>2 || t->reserved)return "INVALID TIMED MODE";
    if(t->status && (t->low_cm>=t->high_cm || t->high_cm>180 || t->area[0]<1000 || t->area[1]<1000 ||
        t->area[0]>720500000U || t->area[1]>720500000U || !t->lower_pct || !t->raise_pct ||
        t->lower_pct>100 || t->raise_pct>100 || t->ramp_ds>50 || t->decel_mm>1800 || t->min_pwm>100))return "INVALID TIMED CAL";
    if(t->mode && t->status && (s->min_cm<t->low_cm || s->max_cm>t->high_cm))return "LIMITS OUTSIDE TIMED CAL";
    if ((s->saver_seconds && s->saver_seconds < 10) || s->saver_seconds > 300 || s->saver_type >= SETTINGS_SAVER_TYPES)
        return "INVALID SCREENSAVER";
    if (s->colour_index >= SETTINGS_COLOUR_COUNT || s->text_colour_index >= SETTINGS_COLOUR_COUNT ||
        s->highlight_colour_index >= SETTINGS_COLOUR_COUNT || s->value_colour_index >= SETTINGS_COLOUR_COUNT || s->light_mode > 1) return "INVALID UI COLOUR";
    if (s->max_run_seconds < 1 || s->max_run_seconds > 3600 || s->startup_clip_flags>3) return "RUN TIME: 1-3600 s";
    for(unsigned d=0;d<2;++d){
        const CurrentEnvelope *e=&s->envelope[d];
        if(e->current_da[0]>SETTINGS_CURRENT_MAX_DA || e->current_da[1]<1 || e->current_da[1]>SETTINGS_CURRENT_MAX_DA ||
           e->time_ms[0]>e->time_ms[1] || e->time_ms[1]>5000 ||
           ((!e->current_da[0] || (s->startup_clip_flags&(1U<<d))) && !e->time_ms[0]))
            return "INVALID ENVELOPE";
    }
    if (s->ramp_up_ds > 50 || s->cal_valid > 1 || s->scale_manual > 1) return "INVALID RAMP / CAL";
    if (s->cal_valid && !s->timed.mode) {
        if (s->cal_low_cm >= s->cal_high_cm || s->cal_high_cm > 180 ||
            s->learned_scale_centi < SETTINGS_SCALE_MIN_CENTI || s->learned_scale_centi > SETTINGS_SCALE_MAX_CENTI)
            return "INVALID CALIBRATION";
        if (s->min_cm < s->cal_low_cm || s->max_cm > s->cal_high_cm) return "HEIGHT LIMITS OUTSIDE CAL";
    }
    if (s->min_pwm_pct > 100) return "MIN PWM: 0-100%";
    if(s->sound_current_da<1 || s->sound_current_da>SETTINGS_CURRENT_MAX_DA)return "SOUND CURRENT: 0.1-8 A";
    if(s->sound_duty_pct<1 || s->sound_duty_pct>SETTINGS_SOUND_DUTY_MAX)return "SOUND DUTY: 1-50%";
    if(s->sound_muted>1)return "INVALID SOUND SETTING";
    if (s->decel_distance_mm > 1800) return "DECEL: 0-180 cm";
    if (s->height_saved > 1 || s->height_dirty > 1 ||
        s->saved_height_centi_cm < -18000 || s->saved_height_centi_cm > 36000) return "INVALID SAVED HEIGHT";
    if (s->motor_reversed > 1 || s->encoder_reversed > 1 ||
        s->limits_swapped > 1 || s->limits_nc > 1) return "INVALID DIRECTIONS";
    if (s->raise_current_da < 1 || s->raise_current_da > SETTINGS_CURRENT_MAX_DA ||
        s->lower_current_da < 1 || s->lower_current_da > SETTINGS_CURRENT_MAX_DA) return "CURRENT: 0.1-8 A";
    if (s->counts_configured > 1 || s->counts_per_cm_centi < SETTINGS_SCALE_MIN_CENTI ||
        s->counts_per_cm_centi > SETTINGS_SCALE_MAX_CENTI) return "INVALID ENCODER SCALE";
    if (s->min_cm > 180 || s->max_cm > 180 || s->max_cm <= s->min_cm)
        return "NEED MIN < MAX";
    if (s->lower_pct > 100 || s->raise_pct > 100) return "SPEED: 0-100%";
    static const char *errors[] = {"M1 OUTSIDE LIMITS", "M2 OUTSIDE LIMITS", "M3 OUTSIDE LIMITS"};
    for (unsigned i = 0; i < 3; ++i)
        if (s->memory_cm[i] < s->min_cm || s->memory_cm[i] > s->max_cm) return errors[i];
    return NULL;
}

uint32_t Settings_Get(const DeviceSettings *s, SettingField f)
{
    if(Settings_EnvelopeField(f)) {
        unsigned n=f-SET_RAISE_I1;const CurrentEnvelope *e=&s->envelope[n/4];
        return (n&1)?e->time_ms[(n%4)/2]:e->current_da[(n%4)/2];
    }
    switch (f) {
    case SET_SOUND_CURRENT: return s->sound_current_da;
    case SET_SOUND_DUTY: return s->sound_duty_pct;
    case SET_RAISE_CURRENT: return s->raise_current_da;
    case SET_LOWER_CURRENT: return s->lower_current_da;
    case SET_ENCODER_SCALE: return s->counts_per_cm_centi;
    case SET_SAVER_TIME: return s->saver_seconds;
    case SET_DECEL_DISTANCE: return s->decel_distance_mm;
    case SET_MIN_PWM: return s->min_pwm_pct;
    case SET_MAX_RUN_TIME: return s->max_run_seconds;
    case SET_RAMP_UP: return s->ramp_up_ds;
    case SET_MIN: return s->min_cm;
    case SET_MAX: return s->max_cm;
    case SET_LOWER: return s->lower_pct;
    case SET_RAISE: return s->raise_pct;
    case SET_M1: case SET_M2: case SET_M3: return s->memory_cm[f - SET_M1];
    default: return 0;
    }
}

bool Settings_Set(DeviceSettings *s, SettingField f, uint32_t v)
{
    if (f >= SET_COUNT || f < 0) return false;
    if(Settings_EnvelopeField(f)) {
        bool time=Settings_EnvelopeTime(f);
        if(v>(time?5000U:SETTINGS_CURRENT_MAX_DA) || (!time&&!v&&!Settings_EnvelopeUnlimited(f)))return false;
        unsigned n=f-SET_RAISE_I1;CurrentEnvelope *e=&s->envelope[n/4];
        if(time)e->time_ms[(n%4)/2]=v;else e->current_da[(n%4)/2]=v;
        return true;
    }
    bool current = f == SET_RAISE_CURRENT || f == SET_LOWER_CURRENT || f==SET_SOUND_CURRENT;
    uint32_t max = f==SET_SOUND_DUTY?SETTINGS_SOUND_DUTY_MAX:Settings_EnvelopeField(f)?(Settings_EnvelopeTime(f)?5000U:SETTINGS_CURRENT_MAX_DA): f == SET_RAMP_UP ? 50 : f == SET_MAX_RUN_TIME ? 3600 : f == SET_SAVER_TIME ? 300 : f == SET_ENCODER_SCALE ? SETTINGS_SCALE_MAX_CENTI : current ? SETTINGS_CURRENT_MAX_DA :
                   f == SET_DECEL_DISTANCE ? 1800 : (f == SET_LOWER || f == SET_RAISE || f == SET_MIN_PWM) ? 100 : 180;
    if (v > max || (f == SET_MAX_RUN_TIME && v < 1) || ((current || f==SET_SOUND_DUTY) && v < 1) || (f == SET_ENCODER_SCALE && v < SETTINGS_SCALE_MIN_CENTI) || (f == SET_SAVER_TIME && v && v < 10)) return false;
    switch (f) {
    case SET_SOUND_CURRENT: s->sound_current_da=(uint8_t)v;break;
    case SET_SOUND_DUTY: s->sound_duty_pct=(uint8_t)v;break;
    case SET_RAISE_CURRENT: s->raise_current_da = (uint16_t)v; break;
    case SET_LOWER_CURRENT: s->lower_current_da = (uint16_t)v; break;
    case SET_ENCODER_SCALE: s->counts_per_cm_centi = v; s->counts_configured = 1; s->scale_manual = 1; break;
    case SET_SAVER_TIME: s->saver_seconds = (uint16_t)v; break;
    case SET_DECEL_DISTANCE: s->decel_distance_mm = (uint16_t)v; break;
    case SET_MIN_PWM: s->min_pwm_pct = (uint8_t)v; break;
    case SET_MAX_RUN_TIME: s->max_run_seconds = (uint16_t)v; break;
    case SET_RAMP_UP: s->ramp_up_ds = (uint16_t)v; break;
    case SET_MIN: s->min_cm = v; break;
    case SET_MAX: s->max_cm = v; break;
    case SET_LOWER: s->lower_pct = (uint8_t)v; break;
    case SET_RAISE: s->raise_pct = (uint8_t)v; break;
    default: s->memory_cm[f - SET_M1] = v; break;
    }
    Settings_TimedProfile(s,false);
    return true;
}

unsigned Settings_Decimals(SettingField f)
{
    return Settings_EnvelopeField(f)?(Settings_EnvelopeTime(f)?0:1): f == SET_ENCODER_SCALE ? 2 : (f == SET_SOUND_CURRENT || f == SET_RAISE_CURRENT || f == SET_LOWER_CURRENT || f == SET_DECEL_DISTANCE || f == SET_RAMP_UP) ? 1 : 0;
}

/* Parse partial decimals without floating point. Bound each digit before the
   next multiplication, including strings supplied outside the touch keypad. */
static bool read_number(SettingField f, const char *text, uint32_t *value,
                        unsigned *fractional, bool *digit)
{
    if (text == NULL || f < 0 || f >= SET_COUNT) return false;
    unsigned precision = Settings_Decimals(f), count = 0;
    uint32_t scale = precision == 2 ? 100 : precision == 1 ? 10 : 1;
    uint32_t max = f==SET_SOUND_DUTY?SETTINGS_SOUND_DUTY_MAX:Settings_EnvelopeField(f)?(Settings_EnvelopeTime(f)?5000U:SETTINGS_CURRENT_MAX_DA): f == SET_RAMP_UP ? 50 : f == SET_MAX_RUN_TIME ? 3600 : f == SET_SAVER_TIME ? 300 : f == SET_ENCODER_SCALE ? SETTINGS_SCALE_MAX_CENTI :
                   (f == SET_SOUND_CURRENT || f == SET_RAISE_CURRENT || f == SET_LOWER_CURRENT) ? SETTINGS_CURRENT_MAX_DA :
                   f == SET_DECEL_DISTANCE ? 1800 : (f == SET_LOWER || f == SET_RAISE || f == SET_MIN_PWM) ? 100 : 180;
    uint32_t whole = 0, fraction = 0;
    bool dot = false;
    *digit = false;
    for (unsigned i = 0; text[i]; ++i) {
        char c = text[i];
        if (c == '.' && precision && !dot) { dot = true; continue; }
        if (c < '0' || c > '9') return false;
        *digit = true;
        if (dot) {
            if (++count > precision) return false;
            fraction = fraction * 10 + (unsigned)(c - '0');
        } else {
            whole = whole * 10 + (unsigned)(c - '0');
            if (whole > max / scale) return false;
        }
    }
    *fractional = count;
    for (; count < precision; ++count) fraction *= 10;
    *value = whole * scale + fraction;
    return *value <= max;
}

bool Settings_Parse(SettingField f, const char *text, uint32_t *value)
{
    uint32_t v;
    unsigned fractional;
    bool digit;
    if (value == NULL || !read_number(f, text, &v, &fractional, &digit) || !digit) return false;
    DeviceSettings test;
    Settings_Default(&test);
    if (!Settings_Set(&test, f, v)) return false;
    *value = v;
    return true;
}

bool Settings_InputAllowed(SettingField f, const char *text)
{
    uint32_t v;
    unsigned fractional;
    bool digit;
    if (!read_number(f, text, &v, &fractional, &digit)) return false;
    if (text[0] == '0' && text[1] && text[1] != '.') return false;
    unsigned precision = Settings_Decimals(f);
    uint32_t min = Settings_EnvelopeField(f)?(!Settings_EnvelopeTime(f)&&!Settings_EnvelopeUnlimited(f)): f == SET_MAX_RUN_TIME ? 1 : f == SET_ENCODER_SCALE ? SETTINGS_SCALE_MIN_CENTI :
                   (f == SET_SOUND_DUTY || f == SET_SOUND_CURRENT || f == SET_RAISE_CURRENT || f == SET_LOWER_CURRENT) ? 1 : 0;
    /* Incomplete fractions (e.g. 0.0) may still become 0.10. */
    return fractional < precision || v >= min;
}

void Settings_Format(SettingField f, uint32_t v, char text[SETTINGS_TEXT_CAPACITY])
{
    unsigned precision = Settings_Decimals(f), pos = 0;
    uint32_t scale = precision == 2 ? 100 : precision == 1 ? 10 : 1;
    uint32_t whole = v / scale;
    for (uint32_t divisor = 1000000; divisor; divisor /= 10)
        if (whole >= divisor || divisor == 1) text[pos++] = (char)('0' + (whole / divisor) % 10);
    if (precision) {
        text[pos++] = '.';
        for (uint32_t divisor = scale / 10; divisor; divisor /= 10)
            text[pos++] = (char)('0' + (v / divisor) % 10);
    }
    text[pos] = '\0';
}


bool Settings_Teach(DeviceSettings *s, unsigned low, unsigned high, int64_t delta)
{
    if (!s || low >= high || high > 180 || delta <= 0 || delta > 2000000000LL) return false;
    uint64_t scale = ((uint64_t)delta * 100U + (high-low)/2U) / (high-low);
    if (scale < SETTINGS_SCALE_MIN_CENTI || scale > SETTINGS_SCALE_MAX_CENTI) return false;
    s->cal_low_cm=low; s->cal_high_cm=high; s->cal_valid=1; s->scale_manual=0;
    s->counts_per_cm_centi=s->learned_scale_centi=(uint32_t)scale; s->counts_configured=1;
    return true;
}
bool Settings_RestoreScale(DeviceSettings *s)
{
    if (!s || !s->cal_valid) return false;
    s->counts_per_cm_centi=s->learned_scale_centi; s->counts_configured=1; s->scale_manual=0;
    return true;
}
