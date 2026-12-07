#include "touch_calibration.h"
#include "main.h"
#include "ILI9341_driver.h"
#include <stddef.h>
#include <string.h>
#include <limits.h>

#define Q16 65536LL
#define CAL_VERSION 1U
#define CAL_ORIENTATION ILI9341_ORIENTATION
#define CAL_MAGIC 0x5443414CU
#define CAL_COMMIT 0x43414C4942524154ULL

/* Linker-reserved last page, bank 1/page 31 of the 64 KB STM32G431K8. */
extern const uint8_t _touch_calibration_start[];
typedef struct {
    uint32_t magic, version;
    TouchCalibration cal;
    uint32_t width, height, orientation, reserved;
    uint32_t crc, reserved2;
    uint64_t commit;
} CalibrationRecord;
_Static_assert(sizeof(CalibrationRecord) == 64, "Flash record must be 64 bytes");
_Static_assert(offsetof(CalibrationRecord, commit) == 56, "Commit must be last");

static int64_t magnitude(int64_t v) { return v < 0 ? -v : v; }

static bool valid_matrix(const TouchCalibration *cal)
{
    if (cal == NULL) return false;
    for (unsigned i = 0; i < 6; ++i) {
        int64_t limit = (i == 2 || i == 5) ? 4096 * Q16 : 4 * Q16;
        if (magnitude(cal->c[i]) > limit) return false;
    }
    return magnitude((int64_t)cal->c[0] * cal->c[4] -
                     (int64_t)cal->c[1] * cal->c[3]) >= Q16;
}

bool TouchCal_Build(TouchCalibration *cal, const uint16_t raw[3][2],
                    const uint16_t screen[3][2])
{
    if (cal == NULL || raw == NULL || screen == NULL) return false;
    for (unsigned i = 0; i < 3; ++i) {
        if (raw[i][0] > 4095 || raw[i][1] > 4095 ||
            screen[i][0] >= DISPWIDTH || screen[i][1] >= DISPHEIGHT) return false;
    }
    int64_t dx1 = (int32_t)raw[1][0] - raw[0][0];
    int64_t dy1 = (int32_t)raw[1][1] - raw[0][1];
    int64_t dx2 = (int32_t)raw[2][0] - raw[0][0];
    int64_t dy2 = (int32_t)raw[2][1] - raw[0][1];
    int64_t det = dx1 * dy2 - dx2 * dy1;
    if (magnitude(det) < 100000) return false; /* Repeated/near-collinear taps. */
    TouchCalibration next;
    for (unsigned axis = 0; axis < 2; ++axis) {
        int64_t ds1 = (int32_t)screen[1][axis] - screen[0][axis];
        int64_t ds2 = (int32_t)screen[2][axis] - screen[0][axis];
        int64_t a = (ds1 * dy2 - ds2 * dy1) * Q16 / det;
        int64_t b = (dx1 * ds2 - dx2 * ds1) * Q16 / det;
        int64_t c = screen[0][axis] * Q16 - a * raw[0][0] - b * raw[0][1];
        if (a < INT32_MIN || a > INT32_MAX || b < INT32_MIN || b > INT32_MAX ||
            c < INT32_MIN || c > INT32_MAX) return false;
        next.c[axis * 3] = (int32_t)a;
        next.c[axis * 3 + 1] = (int32_t)b;
        next.c[axis * 3 + 2] = (int32_t)c;
    }
    if (!valid_matrix(&next)) return false;
    *cal = next;
    return true;
}

bool TouchCal_Apply(const TouchCalibration *cal, uint16_t raw_x, uint16_t raw_y,
                    uint16_t *x, uint16_t *y)
{
    if (!valid_matrix(cal) || raw_x > 4095 || raw_y > 4095 || x == NULL || y == NULL)
        return false;
    int64_t sx = ((int64_t)cal->c[0] * raw_x + (int64_t)cal->c[1] * raw_y + cal->c[2]) / Q16;
    int64_t sy = ((int64_t)cal->c[3] * raw_x + (int64_t)cal->c[4] * raw_y + cal->c[5]) / Q16;
    /* Allow small edge excursions, but never turn far-off readings into button hits. */
    if (sx < -12 || sy < -12 || sx >= DISPWIDTH + 12 || sy >= DISPHEIGHT + 12)
        return false;
    *x = sx < 0 ? 0 : sx >= DISPWIDTH ? DISPWIDTH - 1 : (uint16_t)sx;
    *y = sy < 0 ? 0 : sy >= DISPHEIGHT ? DISPHEIGHT - 1 : (uint16_t)sy;
    return true;
}

static uint32_t crc_bytes(const void *record, unsigned length)
{
    const uint8_t *p = (const uint8_t *)record;
    uint32_t crc = 0xffffffffU;
    for (unsigned i = 0; i < length; ++i) {
        crc ^= p[i];
        for (unsigned bit = 0; bit < 8; ++bit)
            crc = (crc >> 1) ^ (0xedb88320U & (0U - (crc & 1U)));
    }
    return ~crc;
}

/* Append-only configuration slots share the reserved page with the original
   64-byte calibration record. Existing boards keep their calibration on upgrade. */
#define CONFIG_MAGIC 0x4445534bU
#define CONFIG_VERSION 22U
#define CONFIG_START 128U
#define CONFIG_SLOTS 11U
typedef struct {
    uint32_t magic, version, width, height, orientation, reserved;
    TouchCalibration cal;
    DeviceSettings settings;
    uint32_t crc, reserved2;
    uint64_t commit;
} ConfigRecord;
_Static_assert(sizeof(TimedSettings)==24 && offsetof(DeviceSettings,timed)==80,"Timed extension layout changed");
_Static_assert(sizeof(DeviceSettings) == 104, "Settings storage layout changed");
_Static_assert(offsetof(DeviceSettings, counts_per_cm_centi) == 0 &&
               offsetof(DeviceSettings, colour_index) == 20 &&
               offsetof(DeviceSettings, saver_seconds) == 24 &&
               offsetof(DeviceSettings, counts_configured) == 27 &&
               offsetof(DeviceSettings, text_colour_index) == 28 &&
               offsetof(DeviceSettings, light_mode) == 31 &&
               offsetof(DeviceSettings, motor_reversed) == 32 &&
               offsetof(DeviceSettings, limits_swapped) == 34 &&
               offsetof(DeviceSettings, limits_nc) == 35 &&
               offsetof(DeviceSettings, saved_height_centi_cm) == 36 &&
               offsetof(DeviceSettings, sound_current_da) == 42 &&
               offsetof(DeviceSettings, sound_duty_pct) == 43 &&
               offsetof(DeviceSettings, decel_distance_mm) == 44 &&
               offsetof(DeviceSettings, min_pwm_pct) == 46 &&
               offsetof(DeviceSettings, sound_muted) == 47 &&
               offsetof(DeviceSettings, max_run_seconds) == 48 &&
               offsetof(DeviceSettings, startup_clip_flags) == 50 &&
               offsetof(DeviceSettings, ramp_up_ds) == 52 &&
               offsetof(DeviceSettings, learned_scale_centi) == 60, "Legacy settings prefix changed");
_Static_assert(sizeof(ConfigRecord) == 168, "Configuration must fit a slot");
_Static_assert(offsetof(ConfigRecord, crc) == 152, "Unexpected record padding");

/* Version 1 stored one shared current limit and no rotation ratio. */
typedef struct {
    uint16_t current_da, min_cm, max_cm, memory_cm[3];
    uint8_t lower_pct, raise_pct;
} SettingsV1;
typedef struct {
    uint32_t magic, version, width, height, orientation, reserved;
    TouchCalibration cal;
    SettingsV1 settings;
    uint8_t padding[50];
    uint32_t crc, reserved2;
    uint64_t commit;
} ConfigRecordV1;
_Static_assert(sizeof(SettingsV1) == 14, "Legacy settings layout changed");
_Static_assert(sizeof(ConfigRecordV1) == 128 && offsetof(ConfigRecordV1, crc) == 112,
               "Legacy record layout changed");

static bool latest_config(ConfigRecord *record)
{
    /* v1..17 use128-byte records; v18..19 use144; v20..22 use168. Scan aligned starts in
       descending address order, so mixed append histories and failed writes work. */
    for (int offset=2048-128; offset>=CONFIG_START; offset-=8) {
        const uint8_t *bytes=_touch_calibration_start+offset;
        uint32_t magic,version;memcpy(&magic,bytes,4);memcpy(&version,bytes+4,4);
        if(magic!=CONFIG_MAGIC || version<1 || version>CONFIG_VERSION)continue;
        unsigned size=version<18?128:version<20?144:sizeof(*record),crc_at=version<18?112:version<20?128:offsetof(ConfigRecord,crc);
        if((unsigned)offset+size>2048)continue;
        uint64_t commit;uint32_t crc;
        memcpy(&commit,bytes+size-8,8);memcpy(&crc,bytes+crc_at,4);
        if(commit!=CAL_COMMIT || crc!=crc_bytes(bytes,crc_at))continue;
        memset(record,0,sizeof(*record));
        memcpy(record,bytes,version<18?112:version<20?128:sizeof(*record));
        if(record->width!=DISPWIDTH || record->height!=DISPHEIGHT ||
           record->orientation!=CAL_ORIENTATION || !valid_matrix(&record->cal))continue;
        if (record->version == 1U) {
            ConfigRecordV1 old;
            memcpy(&old, bytes, sizeof(old));
            Settings_Default(&record->settings);
            record->settings.colour_index = 0; /* Version-1 grey in the old palette. */
            record->settings.raise_current_da = old.settings.current_da;
            record->settings.lower_current_da = old.settings.current_da;
            record->settings.min_cm = old.settings.min_cm;
            record->settings.max_cm = old.settings.max_cm;
            memcpy(record->settings.memory_cm, old.settings.memory_cm, sizeof(old.settings.memory_cm));
            record->settings.lower_pct = old.settings.lower_pct;
            record->settings.raise_pct = old.settings.raise_pct;
        }
        /* Versions 2..4 used revolutions/cm. Preserve their other settings,
           but never reinterpret revolutions as decoded encoder counts. */
        if (record->version < 5U) {
            if (record->version >= 2U &&
                (record->settings.counts_per_cm_centi < 10U ||
                 record->settings.counts_per_cm_centi > 100000U)) continue;
            record->settings.counts_per_cm_centi = 100;
            record->settings.counts_configured = 0;
        }
        /* Versions 1..3 predate screensaver configuration. */
        if (record->version < 4U) {
            record->settings.saver_seconds = 60;
            record->settings.saver_type = 0;
        }
        /* Version 2 has the same first 20 settings bytes, but no colour. */
        if (record->version == 2U) record->settings.colour_index = 0;
        /* Old records contain arbitrary padding where the new theme lives. */
        if (record->version < 6U) {
            if (record->settings.colour_index >= 8U) continue;
            record->settings.text_colour_index = (uint8_t)record->settings.colour_index;
            record->settings.highlight_colour_index = 8;
            record->settings.value_colour_index = 8;
            record->settings.light_mode = 0;
        }
        if (record->version < 8U) {
            /* First migrate the former 15-colour palette, then reduce it to
               the reference's twelve colours. Mode and all other fields stay. */
            if (record->version == 6U && record->settings.light_mode) continue;
            static const uint8_t before_v7[15] = {0,1,2,3,4,5,8,7,8,9,0,2,12,13,8};
            static const uint8_t before_v8[15] = {0,1,2,3,4,5,3,7,8,9,10,4,11,5,11};
            bool valid = true;
            for (unsigned role = 0; role < THEME_ROLES; ++role) {
                unsigned index = Settings_ThemeIndex(&record->settings, (ThemeRole)role);
                if (index >= 15U) { valid = false; break; }
                if (record->version < 7U) index = before_v7[index];
                Settings_SetTheme(&record->settings, (ThemeRole)role, before_v8[index]);
            }
            if (!valid) continue;
            if (record->version < 7U) record->settings.light_mode = 0;
        }
        if (record->version < 9U) {
            /* Old IDs were deliberately independent of screen position.
               New IDs match the colour array and swatches row by row. */
            static const uint8_t screen_order[12] = {10,11,3,5,2,0,9,6,4,7,8,1};
            bool valid = true;
            for (unsigned role = 0; role < THEME_ROLES; ++role) {
                unsigned index = Settings_ThemeIndex(&record->settings, (ThemeRole)role);
                if (index >= 12U) { valid = false; break; }
                Settings_SetTheme(&record->settings, (ThemeRole)role, screen_order[index]);
            }
            if (!valid) continue;
        }
        if (record->version < 10U) {
            record->settings.motor_reversed = record->settings.encoder_reversed = 0;
            record->settings.limits_swapped = record->settings.limits_nc = 0;
        }
        if (record->version < 11U) {
            record->settings.saved_height_centi_cm = 0;
            record->settings.height_saved = record->settings.height_dirty = 0;
            record->settings.sound_current_da = record->settings.sound_duty_pct = 0;
        }
        if (record->version < 12U) {
            record->settings.decel_distance_mm = record->settings.sound_muted = 0;
        }
        if (record->version < 13U) record->settings.min_pwm_pct = 0;
        if (record->version < 14U) {
            /* Old record padding must never become an arbitrary timeout. */
            record->settings.max_run_seconds = 120;
            record->settings.startup_clip_flags = 0;
        }
        if (record->version < 15U) {
            record->settings.ramp_up_ds=0;
            record->settings.cal_low_cm=record->settings.cal_high_cm=0;
            record->settings.cal_valid=record->settings.scale_manual=0;
            record->settings.learned_scale_centi=0;
        }
        if (record->version < 16U) record->settings.limits_swapped = record->settings.limits_nc = 0;
        if(record->version<18)Settings_InitEnvelopes(&record->settings);
        if(record->version<19)record->settings.sound_muted=0;
        if(record->version<20)record->settings.timed=(TimedSettings){0};
        if(record->version<21)record->settings.sound_current_da=30;
        if(record->version<22)record->settings.sound_duty_pct=SETTINGS_SOUND_DUTY_DEFAULT;
        Settings_TimedProfile(&record->settings,false);
        if (Settings_Error(&record->settings) == NULL) return true;
    }
    return false;
}

bool TouchCal_Load(TouchCalibration *cal)
{
    if (cal == NULL) return false;
    ConfigRecord config;
    if (latest_config(&config)) { *cal = config.cal; return true; }
    /* Read the previous firmware's record without forcing recalibration. */
    const volatile CalibrationRecord *stored = (const volatile CalibrationRecord *)_touch_calibration_start;
    if (stored->commit != CAL_COMMIT) return false;
    CalibrationRecord record;
    memcpy(&record, _touch_calibration_start, sizeof(record));
    if (record.magic != CAL_MAGIC || record.version != CAL_VERSION ||
        record.width != DISPWIDTH || record.height != DISPHEIGHT ||
        record.orientation != CAL_ORIENTATION ||
        record.crc != crc_bytes(&record, offsetof(CalibrationRecord, crc)) ||
        !valid_matrix(&record.cal)) return false;
    *cal = record.cal;
    return true;
}

bool TouchCal_LoadSettings(DeviceSettings *settings)
{
    if (settings == NULL) return false;
    ConfigRecord record;
    Settings_Default(settings);
    if (!latest_config(&record)) return false;
    *settings = record.settings;
    return true;
}

bool TouchCal_SaveSettings(const TouchCalibration *cal, const DeviceSettings *settings)
{
    if (!valid_matrix(cal) || Settings_Error(settings) != NULL) return false;
    const uint32_t page = (uint32_t)(uintptr_t)_touch_calibration_start;
    if (page != 0x0800f800U || FLASH_PAGE_SIZE != 2048U) return false;
    ConfigRecord record = {
        .magic = CONFIG_MAGIC, .version = CONFIG_VERSION, .cal = *cal,
        .settings = *settings, .width = DISPWIDTH, .height = DISPHEIGHT,
        .orientation = CAL_ORIENTATION, .commit = CAL_COMMIT
    };
    record.crc = crc_bytes(&record, offsetof(ConfigRecord, crc));
    /* Append after every used byte, including partial legacy records. Never
       put a new record before a later legacy record or overwrite its tail. */
    unsigned used=CONFIG_START;
    for(unsigned i=CONFIG_START;i<2048;++i)
        if(_touch_calibration_start[i]!=0xffU)used=i+1;
    unsigned slot=(used-CONFIG_START+sizeof(record)-1)/sizeof(record);
    ILI9341_WaitForIdle();
    if (HAL_FLASH_Unlock() != HAL_OK) return false;
    bool ok = true;
    if (slot >= CONFIG_SLOTS) {
        FLASH_EraseInitTypeDef erase = {
            .TypeErase = FLASH_TYPEERASE_PAGES, .Banks = FLASH_BANK_1,
            .Page = (page - FLASH_BASE) / FLASH_PAGE_SIZE, .NbPages = 1
        };
        uint32_t page_error;
        ok = HAL_FLASHEx_Erase(&erase, &page_error) == HAL_OK;
        slot = 0;
    }
    uint32_t address = page + CONFIG_START + slot * sizeof(record);
    /* A partially written slot is skipped on the next save; commit is last. */
    for (unsigned offset = 0; ok && offset < sizeof(record); offset += 8) {
        uint64_t word;
        memcpy(&word, (const uint8_t *)&record + offset, sizeof(word));
        ok = HAL_FLASH_Program(FLASH_TYPEPROGRAM_DOUBLEWORD, address + offset, word) == HAL_OK;
    }
    bool locked = HAL_FLASH_Lock() == HAL_OK;
    ConfigRecord check;
    return locked && ok && latest_config(&check) &&
           memcmp(&check.cal, cal, sizeof(*cal)) == 0 &&
           memcmp(&check.settings, settings, sizeof(*settings)) == 0;
}

bool TouchCal_Save(const TouchCalibration *cal)
{
    DeviceSettings settings;
    TouchCal_LoadSettings(&settings);
    return TouchCal_SaveSettings(cal, &settings);
}

