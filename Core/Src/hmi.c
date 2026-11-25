 #include "main.h"
#include "hmi.h"
#include "ILI9341_driver.h"
#include "touch.h"
#include "touch_calibration.h"
#include "device_settings.h"
#include "fonts.h"
#include "motor_control.h"
#include "encoder.h"
#include <string.h>


/*
 * ------------------------------------------------------------
 * UI preview with touch calibration and button feedback
 * 320 x 240 landscape
 * ------------------------------------------------------------
 */


/* Memory buttons */
#define MEM_Y       154
#define MEM_W       66
#define MEM_H       74

#define M1_X        10
#define M2_X        86
#define M3_X        162


/* Lift / Lower buttons */
#define RIGHT_X     240
#define RIGHT_W     70
#define RIGHT_H     88

#define LIFT_Y      10
#define LOWER_Y     140


/* Settings/Menu button */
#define MENU_X      10
#define MENU_Y      10
#define MENU_W      50
#define MENU_H      50

static uint16_t ui_box = 0xD6BA, ui_text = WHITE, ui_highlight = GREEN, ui_value = GREEN, ui_background = BLACK;

static void apply_theme(const DeviceSettings *s)
{
    ui_box = Settings_ThemeColour(s, THEME_BOXES);
    ui_text = Settings_ThemeColour(s, THEME_TEXT);
    ui_highlight = Settings_ThemeColour(s, THEME_HIGHLIGHT);
    ui_value = Settings_ThemeColour(s, THEME_VALUES);
    ui_background = s->light_mode ? WHITE : BLACK;
}
static uint32_t ui_last_touch;
static bool ui_idle_enabled;
static bool editing_height, height_drawn;
static char height_old_text[24];
static unsigned height_old_scale;
static uint16_t height_old_ink, height_old_background;
static void height_checkpoint_poll(void);
static bool height_prepare_motion(void);
static bool height_prepare_manual(MotorDirection direction, unsigned percent);
static void draw_height(void);

static void draw_memory_button(uint16_t x,
                               const char *text)
{
    ILI9341_DrawRect(
        x,
        MEM_Y,
        MEM_W,
        MEM_H,
        3,
        ui_box
    );

    ILI9341_DrawStringScale(
        x + 11,
        MEM_Y + 14,
        text,
        2,
        ui_text,
        ui_background
    );
}

static void draw_menu_icon(void)
{
    uint16_t cx = MENU_X + (MENU_W / 2);
    uint16_t cy = MENU_Y + (MENU_H / 2);

    /*
     * Outer button
     */
/*    ILI9341_DrawRect(
        MENU_X,
        MENU_Y,
        MENU_W,
        MENU_H,
        3,
        ui_box
    );*/

    /*
     * Gear teeth
     */
    ILI9341_FillRect(cx - 3, cy - 16, 6, 7, ui_box);  // top
    ILI9341_FillRect(cx - 3, cy + 9,  6, 7, ui_box);  // bottom

    ILI9341_FillRect(cx - 16, cy - 3, 7, 6, ui_box);  // left
    ILI9341_FillRect(cx + 9,  cy - 3, 7, 6, ui_box);  // right

    /*
     * Diagonal teeth
     */
    ILI9341_FillRect(cx - 12, cy - 12, 6, 6, ui_box);
    ILI9341_FillRect(cx + 6,  cy - 12, 6, 6, ui_box);

    ILI9341_FillRect(cx - 12, cy + 6, 6, 6, ui_box);
    ILI9341_FillRect(cx + 6,  cy + 6, 6, 6, ui_box);

    /*
     * Gear body
     */
    ILI9341_DrawRect(
        cx - 10,
        cy - 10,
        20,
        20,
        4,
        ui_box
    );

    /*
     * Centre hole
     */
    ILI9341_FillRect(
        cx - 3,
        cy - 3,
        6,
        6,
        ui_background
    );
}


static void draw_lift_button(void)
{
    ILI9341_DrawRect(
        RIGHT_X,
        LIFT_Y,
        RIGHT_W,
        RIGHT_H,
        3,
		ui_box
    );

    ILI9341_DrawUpArrow(
        RIGHT_X + (RIGHT_W / 2),
        20,
		ui_box
    );

    ILI9341_DrawStringNoDMA(
        RIGHT_X + 13,
        61,
        "LIFT",
		ui_text,
        ui_background
    );
}


static void draw_lower_button(void)
{
    ILI9341_DrawRect(
        RIGHT_X,
        LOWER_Y,
        RIGHT_W,
        RIGHT_H,
        3,
		ui_box
    );

    ILI9341_DrawStringNoDMA(
        RIGHT_X + 7,
        151,
        "LOWER",
		ui_text,
        ui_background
    );

    ILI9341_DrawDownArrow(
        RIGHT_X + (RIGHT_W / 2),
        196,
		ui_box
    );
}


static void draw_screen(void)
{
    height_drawn = false;
    /*
     * Background
     */
    ILI9341_FillScreen(ui_background);


    /*
     * Menu/settings
     */
    draw_menu_icon();


    draw_height();


    /*
     * Lift / Lower
     */
    draw_lift_button();
    draw_lower_button();


    /*
     * Memory buttons
     */
    draw_memory_button(M1_X, "M1");
    draw_memory_button(M2_X, "M2");
    draw_memory_button(M3_X, "M3");
}


static void message(const char *line1, const char *line2)
{
    ILI9341_FillScreen(ui_background);
    ILI9341_DrawStringNoDMA(16, 80, line1, ui_text, ui_background);
    ILI9341_DrawStringNoDMA(16, 115, line2, ui_text, ui_background);
}

static bool wait_release(uint32_t timeout_ms)
{
    uint32_t start = HAL_GetTick();
    unsigned released = 0;
    while ((uint32_t)(HAL_GetTick() - start) < timeout_ms) {
        bool pressed = Touch_IsPressed();
        if (pressed) ui_last_touch = HAL_GetTick();
        released = pressed ? 0 : released + 1;
        if (released >= 4) return true;
        HAL_Delay(10);
    }
    return false;
}

static bool capture_target(unsigned step, uint16_t tx, uint16_t ty, uint16_t raw[2])
{
    char progress[] = "POINT 1 OF 5";
    progress[6] = (char)('1' + step);
    ILI9341_FillScreen(ui_background);
    ILI9341_DrawStringNoDMA(44, 53, "TOUCH THE CROSS", ui_text, ui_background);
    ILI9341_DrawStringNoDMA(88, 83, progress, ui_text, ui_background);
    ILI9341_DrawStringNoDMA(71, 155, "HOLD STILL", ui_text, ui_background);
    ILI9341_FillRect(tx - 10, ty - 1, 21, 3, ui_background == WHITE ? BLUE : YELLOW);
    ILI9341_FillRect(tx - 1, ty - 10, 3, 21, ui_background == WHITE ? BLUE : YELLOW);
    if (!wait_release(10000)) return false;

    uint32_t start = HAL_GetTick(), sx = 0, sy = 0;
    uint16_t min_x = 4095, min_y = 4095, max_x = 0, max_y = 0;
    unsigned count = 0;
    while ((uint32_t)(HAL_GetTick() - start) < 30000) {
        uint16_t x, y;
        if (Touch_ReadRawPoint(&x, &y)) {
            if (x < min_x) min_x = x;
            if (x > max_x) max_x = x;
            if (y < min_y) min_y = y;
            if (y > max_y) max_y = y;
            sx += x; sy += y; ++count;
            if (max_x - min_x > 60 || max_y - min_y > 60) count = 0;
            if (count >= 12) {
                raw[0] = (uint16_t)(sx / count);
                raw[1] = (uint16_t)(sy / count);
                ILI9341_FillRect(16, 155, 288, 23, ui_background);
                ILI9341_DrawStringNoDMA(44, 155, "RELEASE TO CONTINUE", ui_highlight, ui_background);
                return wait_release(10000);
            }
        } else {
            count = 0;
        }
        if (count == 0) {
            sx = sy = 0;
            min_x = min_y = 4095; max_x = max_y = 0;
        }
        HAL_Delay(10);
    }
    return false;
}

static TouchCalibration ui_calibration;
static DeviceSettings ui_settings;
static bool height_store_failed, height_observed;
static int32_t height_observed_value;
static uint32_t height_quiet_at, height_attempt_at;

/* Flash is single-bank: only program/erase with all motor outputs stopped.
   Commit a dirty marker before movement, then one checkpoint after coasting.
   Repeated stationary polling never writes, and an interrupted move is never
   silently restored as an exact height on reboot. */
static bool height_store(int32_t height, bool saved, bool dirty)
{
    MotorStatus status; Motor_ReadStatus(&status);
    if (status.command != MOTOR_STOP || status.direction != MOTOR_STOP || status.duty_percent) return false;
    DeviceSettings next = ui_settings;
    next.saved_height_centi_cm = height;
    next.height_saved = saved; next.height_dirty = dirty;
    if (!memcmp(&next, &ui_settings, sizeof(next))) return true;
    if (height_store_failed && (uint32_t)(HAL_GetTick() - height_attempt_at) < 1000U) return false;
    height_attempt_at = HAL_GetTick();
    if (!TouchCal_SaveSettings(&ui_calibration, &next)) { height_store_failed = true; return false; }
    ui_settings = next; height_store_failed = false; return true;
}

static bool height_prepare_motion(void)
{
    if (ui_settings.height_dirty) return true;
    int32_t height;
    if (!Motor_GetHeight(&height)) {
        if (ui_settings.height_saved)
            return height_store(ui_settings.saved_height_centi_cm, false, false);
        return true;
    }
    return height_store(height, true, true);
}

static bool height_prepare_manual(MotorDirection direction, unsigned percent)
{
    if (!percent || Motor_GetFault()) { Motor_Stop(); return false; }
    if (Motor_GetState() == MOTOR_STOPPED) {
        int32_t height;
        if (Motor_GetHeight(&height) &&
            ((direction == MOTOR_RAISE && height >= (int32_t)ui_settings.max_cm * 100) ||
             (direction == MOTOR_LOWER && height <= (int32_t)ui_settings.min_cm * 100))) return false;
    }
    bool ready = height_prepare_motion();
    if (ready) Motor_Service(); /* Flash may have taken longer than a command lease. */
    return ready;
}

static void height_checkpoint_poll(void)
{
    MotorStatus status; Motor_ReadStatus(&status);
    uint32_t now = HAL_GetTick();
    if (status.command != MOTOR_STOP || status.direction != MOTOR_STOP || status.duty_percent) {
        height_observed = false; return;
    }
    int32_t height;
    if (!Motor_GetHeight(&height)) {
        height_observed = false;
        /* Keep an interrupted-move checkpoint available for operator confirmation.
           A newly invalidated clean reference must not be restored at next boot. */
        if (ui_settings.height_saved && !ui_settings.height_dirty &&
            (uint32_t)(now - height_attempt_at) >= 1000U)
            height_store(ui_settings.saved_height_centi_cm, false, false);
        return;
    }
    if (!height_observed || height != height_observed_value) {
        height_observed = true; height_observed_value = height; height_quiet_at = now;
    }
    if ((uint32_t)(now - height_quiet_at) >= 300U &&
        (!height_store_failed || (uint32_t)(now - height_attempt_at) >= 1000U))
        height_store(height, true, false);
}

static bool calibrate_touch(void)
{
    Motor_Stop();
    static const uint16_t targets[5][2] = {
        {24, 24}, {295, 24}, {24, 215}, {295, 215}, {159, 119}
    };
    uint16_t raw[5][2];
    TouchCalibration cal;
    for (unsigned i = 0; i < 5; ++i) {
        if (!capture_target(i, targets[i][0], targets[i][1], raw[i])) {
            message("TOUCH NOT CAPTURED", "PLEASE TRY AGAIN");
            HAL_Delay(1500);
            return false;
        }
        if (i == 2 && !TouchCal_Build(&cal, raw, targets)) {
            message("CALIBRATION FAILED", "PLEASE TRY AGAIN");
            HAL_Delay(1500);
            return false;
        }
        if (i >= 3) {
            uint16_t x, y;
            bool mapped = TouchCal_Apply(&cal, raw[i][0], raw[i][1], &x, &y);
            int32_t dx = mapped ? (int32_t)x - targets[i][0] : 1000;
            int32_t dy = mapped ? (int32_t)y - targets[i][1] : 1000;
            if (dx * dx + dy * dy > 12 * 12) {
                message("CHECK POINT MISSED", "PLEASE TRY AGAIN");
                HAL_Delay(1500);
                return false;
            }
        }
    }
    message("CALIBRATION OK", "SAVING...");
    bool saved = TouchCal_Save(&cal);
    Touch_SetCalibration(&cal);
    ui_calibration = cal;
    if (!saved) {
        message("FLASH SAVE FAILED", "WORKS UNTIL RESET");
        HAL_Delay(2500);
    }
    return true;
}

typedef struct { uint16_t x, y, w, h; } TouchButton;
static const TouchButton buttons[] = {
    {MENU_X, MENU_Y, MENU_W, MENU_H},
    {M1_X, MEM_Y, MEM_W, MEM_H}, {M2_X, MEM_Y, MEM_W, MEM_H},
    {M3_X, MEM_Y, MEM_W, MEM_H},
    {RIGHT_X, LIFT_Y, RIGHT_W, RIGHT_H}, {RIGHT_X, LOWER_Y, RIGHT_W, RIGHT_H},
    {53, 62, 180, 64} /* Tap the height to establish a measured reference. */
};

static int button_at(uint16_t x, uint16_t y)
{
    for (unsigned i = 0; i < sizeof(buttons) / sizeof(buttons[0]); ++i) {
        const TouchButton *b = &buttons[i];
        if (x >= b->x && x < b->x + b->w && y >= b->y && y < b->y + b->h)
            return (int)i;
    }
    return -1;
}

static void highlight_button(int index, uint16_t color)
{
    if (index < 0) return;
    const TouchButton *b = &buttons[index];
    /* Draw only the border, preserving each button's label and icon. */
    ILI9341_FillRect(b->x, b->y, b->w, 3, color);
    ILI9341_FillRect(b->x, b->y + b->h - 3, b->w, 3, color);
    ILI9341_FillRect(b->x, b->y, 3, b->h, color);
    ILI9341_FillRect(b->x + b->w - 3, b->y, 3, b->h, color);
}

static void draw_ready_screen(void)
{
    draw_screen();
}

static const char *saver_names[SETTINGS_SAVER_TYPES] = {"BLANK", "BOUNCE", "RAIN", "STARS"};

/* Draw only small moving regions after the initial clear. No framebuffer,
   floating point, flash writes or motor activity is needed while idle. */
static void run_screensaver(void)
{
    Motor_Stop();
    ILI9341_FillScreen(BLACK);
    uint16_t saver_colour = Settings_Colour(ui_settings.colour_index);
    if (!saver_colour) saver_colour = WHITE;
    unsigned frame = 0;
    uint32_t last_frame = HAL_GetTick() - 80U;
    while (!Touch_IsPressed()) {
        uint32_t now = HAL_GetTick();
        if ((uint32_t)(now - last_frame) >= 80U) {
            last_frame = now;
            unsigned old = frame ? frame - 1 : 0;
            if (ui_settings.saver_type == 1) {
                unsigned a = (old * 3) % 568, b = (old * 2) % 432;
                ILI9341_DrawRect(a <= 284 ? a : 568 - a, b <= 216 ? b : 432 - b,
                                 36, 24, 2, BLACK);
                a = (frame * 3) % 568; b = (frame * 2) % 432;
                ILI9341_DrawRect(a <= 284 ? a : 568 - a, b <= 216 ? b : 432 - b,
                                 36, 24, 2, saver_colour);
            } else if (ui_settings.saver_type == 2) {
                /* Falling drops drift horizontally across the whole panel.
                   Erase all old trails before drawing any new ones, so nearby
                   drops cannot erase one another's current frame. */
                for (unsigned i = 0; i < 16; ++i)
                    ILI9341_FillRect((i * 79 + old) % 318,
                        (i * 47 + old * (2 + i % 4)) % 225, 3, 16, BLACK);
                uint16_t tail_colour = (saver_colour & 0xf7deU) >> 1;
                for (unsigned i = 0; i < 16; ++i) {
                    unsigned x = (i * 79 + frame) % 318;
                    unsigned y = (i * 47 + frame * (2 + i % 4)) % 225;
                    ILI9341_FillRect(x, y, 3, 16, tail_colour);
                    ILI9341_FillRect(x, y + 12, 3, 4, saver_colour);
                }
            } else if (ui_settings.saver_type == 3) {
                for (unsigned i = 0; i < 12; ++i) {
                    unsigned y = 5 + (i * 37) % 228, speed = 1 + i % 3;
                    ILI9341_FillRect((i * 71 + old * speed) % 317, y, 3, 3, BLACK);
                    ILI9341_FillRect((i * 71 + frame * speed) % 317, y, 3, 3, saver_colour);
                }
            }
            ++frame;
        }
        HAL_Delay(10);
    }
    /* Consume the whole wake contact, even a long hold. */
    while (Touch_IsPressed()) HAL_Delay(10);
    ui_last_touch = HAL_GetTick();
}

/* Return true when the caller must redraw its current screen after waking. */
static bool idle_poll(void)
{
    if (ui_idle_enabled) height_checkpoint_poll();
    uint32_t now = HAL_GetTick();
    if (Touch_IsPressed()) { ui_last_touch = now; return false; }
    if (ui_idle_enabled && Motor_GetState() == MOTOR_STOPPED && (uint32_t)(now - ui_last_touch) >= ui_settings.saver_seconds * 1000U) {
        run_screensaver();
        return true;
    }
    return false;
}

/* Each modal action consumes a complete, stable press/release. */
static bool next_tap_timed(uint16_t *x, uint16_t *y, uint32_t timeout_ms)
{
    if (idle_poll() || !wait_release(10000)) return false;
    uint32_t wait_start = HAL_GetTick();
    unsigned stable = 0;
    uint16_t first_x = 0, first_y = 0;
    while (stable < 3) {
        if (idle_poll()) return false;
        if (timeout_ms && stable == 0 && (uint32_t)(HAL_GetTick() - wait_start) >= timeout_ms) return false;
        uint16_t sx, sy;
        if (Touch_GetPoint(&sx, &sy)) {
            int dx = (int)sx - first_x, dy = (int)sy - first_y;
            if (stable == 0 || dx * dx + dy * dy > 10 * 10) {
                first_x = sx; first_y = sy; stable = 1;
            } else ++stable;
        } else stable = 0;
        HAL_Delay(10);
    }
    bool moved = false;
    uint32_t start = HAL_GetTick();
    unsigned released = 0;
    while (released < 4) {
        uint16_t sx, sy;
        if (Touch_GetPoint(&sx, &sy)) {
            int dx = (int)sx - first_x, dy = (int)sy - first_y;
            if (dx * dx + dy * dy > 20 * 20) moved = true;
        }
        bool pressed = Touch_IsPressed();
        if (pressed) ui_last_touch = HAL_GetTick();
        released = pressed ? 0 : released + 1;
        if ((uint32_t)(HAL_GetTick() - start) > 10000) return false;
        HAL_Delay(10);
    }
    *x = first_x; *y = first_y;
    return !moved;
}

static bool next_tap(uint16_t *x, uint16_t *y)
{
    return next_tap_timed(x, y, 0);
}

static void text_button(uint16_t x, uint16_t y, uint16_t w, uint16_t h,
                        const char *label, uint16_t color)
{
    ILI9341_DrawRect(x, y, w, h, 1, color);
    unsigned width = (unsigned)strlen(label) * 11;
    ILI9341_DrawStringNoDMA(x + (w - width) / 2, y + (h - 23) / 2,
                           label, ui_text, ui_background);
}

static const char *field_names[SET_COUNT] = {
    "RAISE CURRENT", "LOWER CURRENT", "ENCODER SCALE", "MIN HEIGHT", "MAX HEIGHT", "LOWER SPEED", "RAISE SPEED",
    "M1 HEIGHT", "M2 HEIGHT", "M3 HEIGHT", "SAVER TIME", "DECEL DISTANCE", "MIN PWM"
};

static void draw_editor(SettingField field, const char *value, bool selected, const char *error)
{
    static const char *keys[16] = {"1","2","3","DEL","4","5","6","CLR",
                                    "7","8","9","OK","BACK","0",".",""};
    ILI9341_FillScreen(ui_background);
    ILI9341_DrawStringNoDMA(8, 2, editing_height ? "SET CURRENT HEIGHT" : field_names[field], ui_text, ui_background);
    ILI9341_DrawStringNoDMA(8, 27, value[0] ? value : "_", selected ? ui_highlight : ui_value, ui_background);
    const char *unit = field == SET_SAVER_TIME ? "s" : field == SET_ENCODER_SCALE ? "cnt/cm" : field == SET_DECEL_DISTANCE ? "cm" : Settings_Decimals(field) == 1 ? "A" : (field == SET_LOWER || field == SET_RAISE || field == SET_MIN_PWM) ? "%" : "cm";
    ILI9341_DrawStringNoDMA(field == SET_ENCODER_SCALE ? 132 : 110, 27, unit, ui_text, ui_background);
    const char *hint = field == SET_MIN_PWM ? "0-100% / 0=OFF" : field == SET_DECEL_DISTANCE ? "0-180 cm / 0=OFF" : field == SET_SAVER_TIME ? "10-300 SECONDS" : field == SET_ENCODER_SCALE ? "0.10-1000000 / STEP 0.01" : Settings_Decimals(field) == 1 ? "0.1-5.0 A / STEP 0.1" :
                       (field == SET_LOWER || field == SET_RAISE || field == SET_MIN_PWM) ? "0-100 PERCENT" : "0-180 cm";
    ILI9341_DrawStringNoDMA(8, 51, error ? error : hint, error ? RED : ui_text, ui_background);
    for (unsigned i = 0; i < 16; ++i) {
        if (i == 15 || (i == 14 && Settings_Decimals(field) == 0)) continue;
        text_button(8 + (i % 4) * 78, 78 + (i / 4) * 39, 70, 35, keys[i], ui_box);
    }
}

static bool edit_setting(DeviceSettings *draft, SettingField field)
{
    char value[SETTINGS_TEXT_CAPACITY];
    Settings_Format(field, Settings_Get(draft, field), value);
    bool selected = true;
    const char *error = NULL;
    while (1) {
        draw_editor(field, value, selected, error);
        uint16_t x, y;
        if (!next_tap(&x, &y)) continue;
        if (x < 8 || y < 78) continue;
        unsigned col = (x - 8) / 78, row = (y - 78) / 39;
        if (col >= 4 || row >= 4 || (x - 8) % 78 >= 70 || (y - 78) % 39 >= 35) continue;
        unsigned key = row * 4 + col;
        if (key == 12) return false; /* BACK cancels this field only. */
        if (key == 11) {
            uint32_t parsed;
            if (Settings_Parse(field, value, &parsed) && Settings_Set(draft, field, parsed)) return true;
            error = "VALUE OUT OF RANGE";
            continue;
        }
        if (key == 15 || (key == 14 && Settings_Decimals(field) == 0)) continue;
        if (key == 3 || key == 7) {
            unsigned length = (unsigned)strlen(value);
            if (selected || key == 7) value[0] = '\0';
            else if (length) value[length - 1] = '\0';
            selected = false; error = NULL;
            continue;
        }
        char next[SETTINGS_TEXT_CAPACITY];
        strcpy(next, selected ? "" : value);
        unsigned length = (unsigned)strlen(next);
        if (key == 14) {
            if (strchr(next, '.') != NULL) continue;
            if (length >= sizeof(next) - 1) continue;
            next[length] = '.'; next[length + 1] = '\0';
        } else {
            static const char digits[16] = {'1','2','3',0,'4','5','6',0,'7','8','9',0,0,'0',0,0};
            /* Replace an integer zero instead of accumulating leading zeros. */
            unsigned at = length == 1 && next[0] == '0' ? 0 : length;
            if (at >= sizeof(next) - 1) continue;
            next[at] = digits[key]; next[at + 1] = '\0';
        }
        if (Settings_InputAllowed(field, next)) {
            strcpy(value, next); selected = false; error = NULL;
        } else error = "VALUE LIMIT REACHED";
    }
}

/* A clean stopped-height checkpoint restores the incremental coordinate after
   reboot. Interrupted moves require confirmation of their last saved height.
   Changing encoder scale/sign or ZERO still invalidates the reference. */
static void height_text(char text[24])
{
    int32_t height;
    if (!Motor_GetHeight(&height) || height < 0 || height > 18000) {
        strcpy(text, "SET HEIGHT"); return;
    }
    char number[SETTINGS_TEXT_CAPACITY];
    Settings_Format(SET_ENCODER_SCALE, (uint32_t)height, number);
    strcpy(text, number); strcat(text, " cm");
}

static void draw_height(void)
{
    int32_t height;
    char text[24];
    bool known = Motor_GetHeight(&height);
    if (!known) strcpy(text, ui_settings.height_saved && ui_settings.height_dirty ? "CHECK HEIGHT" : "SET HEIGHT");
    else {
        char number[SETTINGS_TEXT_CAPACITY];
        uint32_t magnitude = height < 0 ? (uint32_t)-(int64_t)height : (uint32_t)height;
        Settings_Format(SET_RAISE_CURRENT, (magnitude + 5U) / 10U, number);
        strcpy(text, height < 0 ? "-" : ""); strcat(text, number); strcat(text, " cm");
    }
    unsigned scale = known && strlen(text) <= 8 ? 2 : 1;
    if (height_drawn && height_old_scale == scale && !strcmp(text, height_old_text) &&
        height_old_ink == ui_value && height_old_background == ui_background) return;
    /* Glyph writes include their background. Clear only on a size/layout change;
       never blank the entire value before repainting unchanged digits. */
    if (height_drawn && (height_old_scale != scale || strlen(text) != strlen(height_old_text)))
        ILI9341_FillRect(53, 62, 180, 64, ui_background);
    if (scale == 2) ILI9341_DrawStringScale(53, 68, text, 2, ui_value, ui_background);
    else ILI9341_DrawStringNoDMA(68, 80, text, ui_value, ui_background);
    strcpy(height_old_text, text); height_old_scale = scale;
    height_old_ink = ui_value; height_old_background = ui_background; height_drawn = true;
}

static void set_current_height(void)
{
    Motor_Stop();
    if (!ui_settings.counts_configured) {
        message("SET ENC SCALE FIRST", "IN SETTINGS"); HAL_Delay(1500); return;
    }
    DeviceSettings input = ui_settings;
    int32_t height;
    input.memory_cm[0] = Motor_GetHeight(&height) && height >= 0 ? (unsigned)(height + 50) / 100 :
        ui_settings.height_saved && ui_settings.saved_height_centi_cm >= 0 ?
        (unsigned)(ui_settings.saved_height_centi_cm + 50) / 100 : ui_settings.min_cm;
    editing_height = true;
    while (edit_setting(&input, SET_M1)) {
        if (Motor_SetHeight(input.memory_cm[0])) {
            if (!height_store((int32_t)input.memory_cm[0] * 100, true, false)) {
                message("HEIGHT SAVE FAILED", "RETRY WHILE STOPPED"); HAL_Delay(1500);
            }
            break;
        }
        message("HEIGHT OUTSIDE LIMITS", "CHECK MIN/MAX OR FAULT"); HAL_Delay(1500);
    }
    editing_height = false;
}

static void run_preset(unsigned index)
{
    Motor_Stop();
    const char *error = Motor_MoveError(ui_settings.memory_cm[index]);
    if (error) { message("PRESET NOT STARTED", error); HAL_Delay(1500); return; }
    int32_t current_height;
    if (Motor_GetHeight(&current_height) && current_height == (int32_t)ui_settings.memory_cm[index] * 100) return;
    /* Initial drawing and the dirty-marker flash write run with PWM off. */
    ILI9341_FillScreen(ui_background);
    char title[] = "MOVING TO M1"; title[11] = '1' + index;
    ILI9341_DrawStringNoDMA(8, 8, title, ui_text, ui_background);
    ILI9341_DrawStringNoDMA(8, 190, "TOUCH ANYWHERE TO STOP", ui_text, ui_background);
    if (!height_prepare_motion()) {
        message("PRESET NOT STARTED", "HEIGHT SAVE FAILED"); HAL_Delay(1500); return;
    }
    /* A new touch during drawing/flash is a stop, not permission to start. */
    if (Touch_IsPressed()) { while (Touch_IsPressed()) HAL_Delay(10); return; }
    Motor_Service();
    if (!Motor_MoveTo(ui_settings.memory_cm[index])) {
        error = Motor_MoveError(ui_settings.memory_cm[index]);
        message("PRESET NOT STARTED", error ? error : "MOTOR NOT READY"); HAL_Delay(1500); return;
    }
    char old[24] = "";
    while (Motor_MovingTo()) {
        if (Touch_IsPressed()) { Motor_Stop(); while (Touch_IsPressed()) HAL_Delay(10); break; }
        Motor_Service();
        char height[24]; height_text(height);
        if (strcmp(old, height)) {
            if (old[0] && strlen(old) != strlen(height))
                ILI9341_FillRect(8, 75, 220, 23, ui_background);
            /* Never extend a command lease on the basis of an old touch. */
            if (Touch_IsPressed()) { Motor_Stop(); while (Touch_IsPressed()) HAL_Delay(10); break; }
            Motor_Service();
            ILI9341_DrawStringNoDMA(8, 75, height, ui_value, ui_background);
            strcpy(old, height);
        }
        HAL_Delay(10);
    }
    Motor_Stop();
    if (Motor_GetFault()) { message(Motor_FaultText(), "CHECK BEFORE RESET"); HAL_Delay(2000); }
    ui_last_touch = HAL_GetTick();
}

/* Preview is reversible at each level; only the parent menu SAVE writes flash. */
static const char *theme_names[THEME_ROLES] = {"BOXES", "TEXT", "HIGHLIGHTS", "VALUES"};

static void edit_colour(DeviceSettings *draft, ThemeRole role)
{
    DeviceSettings preview = *draft;
    unsigned selected = Settings_ThemeIndex(draft, role);
    while (1) {
        Settings_SetTheme(&preview, role, selected);
        apply_theme(&preview);
        ILI9341_FillScreen(ui_background);
        ILI9341_DrawStringNoDMA(8, 2, theme_names[role], ui_text, ui_background);
        ILI9341_DrawStringNoDMA(220, 2, "123", ui_value, ui_background);
        /* Four columns by three rows, with 70x44 touch targets and gutters. */
        for (unsigned i = 0; i < SETTINGS_COLOUR_COUNT; ++i) {
            unsigned index = i;
            uint16_t x = 8 + (i % 4) * 78, y = 40 + (i / 4) * 50;
            ILI9341_DrawRect(x, y, 70, 44, index == selected ? 3 : 1,
                             index == selected ? ui_highlight : ui_box);
            ILI9341_FillRect(x + 5, y + 5, 60, 34, Settings_Colour(index));
        }
        text_button(4, 194, 100, 46, "BACK", ui_box);
        text_button(216, 194, 100, 46, "OK", ui_box);
        uint16_t x, y;
        if (!next_tap(&x, &y)) continue;
        if (y >= 194 && y < 240) {
            if (x >= 4 && x < 104) { apply_theme(draft); return; }
            if (x >= 216 && x < 316) { *draft = preview; return; }
        }
        if (x < 8 || y < 40) continue;
        unsigned col = (x - 8) / 78, row = (y - 40) / 50;
        unsigned index = row * 4 + col;
        if (col < 4 && row < 3 && (x - 8) % 78 < 70 && (y - 40) % 50 < 44 && index < SETTINGS_COLOUR_COUNT)
            selected = index;
    }
}

static void edit_theme(DeviceSettings *draft)
{
    Motor_Stop();
    DeviceSettings local = *draft;
    unsigned page = 0;
    while (1) {
        apply_theme(&local);
        ILI9341_FillScreen(ui_background);
        const char *title = page == 0 ? "UI COLOURS 1/3" : page == 1 ? "UI COLOURS 2/3" : "UI COLOURS 3/3";
        ILI9341_DrawStringNoDMA(8, 5, title, ui_text, ui_background);
        for (unsigned row = 0; row < (page == 2 ? 1U : 2U); ++row) {
            unsigned role = page * 2 + row;
            unsigned y = 34 + row * 76;
            ILI9341_DrawRect(4, y, 312, 64, 1, ui_box);
            if (page == 2) {
                ILI9341_DrawStringNoDMA(14, y + 20, "DISPLAY MODE", ui_text, ui_background);
                ILI9341_DrawStringNoDMA(254, y + 20, local.light_mode ? "LIGHT" : "DARK", ui_value, ui_background);
            } else {
                ILI9341_DrawStringNoDMA(14, y + 20, theme_names[role], ui_text, ui_background);
                ILI9341_FillRect(265, y + 20, 33, 23, Settings_Colour(Settings_ThemeIndex(&local, role)));
            }
        }
        text_button(4, 194, 100, 46, "BACK", ui_box);
        text_button(110, 194, 100, 46, "NEXT", ui_box);
        text_button(216, 194, 100, 46, "OK", ui_box);
        uint16_t x, y;
        if (!next_tap(&x, &y)) continue;
        if (y >= 194 && y < 240) {
            if (x >= 4 && x < 104) { apply_theme(draft); return; }
            if (x >= 110 && x < 210) { page = (page + 1) % 3; continue; }
            if (x >= 216 && x < 316) { *draft = local; return; }
        }
        if (x < 4 || x >= 316 || y < 34) continue;
        unsigned row = (y - 34) / 76;
        if (row < (page == 2 ? 1U : 2U) && (y - 34) % 76 < 64) {
            if (page == 2) local.light_mode ^= 1;
            else edit_colour(&local, (ThemeRole)(page * 2 + row));
        }
    }
}

/* Two 64-pixel rows per page: more than twice the previous touch height. */
#define SETTINGS_ROWS 2U
#define MENU_COLOUR (SET_COUNT + 1U)
#define MENU_SAVER (SET_COUNT + 2U)
#define MENU_DIRECTION (SET_COUNT + 3U)
#define MENU_MOTOR (SET_COUNT + 4U)
#define SETTINGS_OPTIONS (sizeof(menu_order) / sizeof(menu_order[0]))
#define SETTINGS_PAGES ((SETTINGS_OPTIONS + SETTINGS_ROWS - 1U) / SETTINGS_ROWS)
#define SETTINGS_TOP 34U
#define SETTINGS_PITCH 76U
#define SETTINGS_HEIGHT 64U
#define SETTINGS_FOOTER 194U
/* Longest unit (cnt/cm) ends at x=308, six pixels before the x=315 border.
   Every value ends one full font cell before the shared unit column. */
#define SETTINGS_UNIT_LEFT 243U
#define SETTINGS_VALUE_RIGHT (SETTINGS_UNIT_LEFT - CHARWIDTH)

/* Presentation order is independent of the persisted settings field IDs. */
static const SettingField menu_order[] = {
    SET_M1, SET_M2, SET_M3, MENU_SAVER,
    SET_MIN, SET_MAX, SET_LOWER_CURRENT, SET_RAISE_CURRENT,
    SET_LOWER, SET_RAISE, SET_DECEL_DISTANCE, SET_MIN_PWM, SET_COUNT, MENU_COLOUR, MENU_DIRECTION, SET_ENCODER_SCALE, MENU_MOTOR
};

static void edit_saver_type(DeviceSettings *draft)
{
    unsigned selected = draft->saver_type;
    while (1) {
        ILI9341_FillScreen(ui_background);
        ILI9341_DrawStringNoDMA(8, 2, "SCREENSAVER TYPE", ui_text, ui_background);
        for (unsigned i = 0; i < SETTINGS_SAVER_TYPES; ++i)
            text_button(4 + (i % 2) * 162, 40 + (i / 2) * 70, 150, 62,
                         saver_names[i], i == selected ? ui_highlight : ui_box);
        text_button(4, 194, 100, 46, "BACK", ui_box);
        text_button(216, 194, 100, 46, "OK", ui_box);
        uint16_t x, y;
        if (!next_tap(&x, &y)) continue;
        if (y >= 194 && y < 240) {
            if (x >= 4 && x < 104) return;
            if (x >= 216 && x < 316) { draft->saver_type = (uint8_t)selected; return; }
        }
        if (x < 4 || y < 40) continue;
        unsigned col = (x - 4) / 162, row = (y - 40) / 70;
        if (col < 2 && row < 2 && (x - 4) % 162 < 150 && (y - 40) % 70 < 62)
            selected = row * 2 + col;
    }
}

static void edit_saver(DeviceSettings *draft)
{
    DeviceSettings local = *draft;
    while (1) {
        ILI9341_FillScreen(ui_background);
        ILI9341_DrawStringNoDMA(8, 5, "SCREENSAVER", ui_text, ui_background);
        for (unsigned row = 0; row < 2; ++row) {
            uint16_t top = SETTINGS_TOP + row * SETTINGS_PITCH;
            char time[SETTINGS_TEXT_CAPACITY];
            Settings_Format(SET_SAVER_TIME, local.saver_seconds, time);
            const char *value = row ? saver_names[local.saver_type] : time;
            ILI9341_DrawRect(4, top, 312, SETTINGS_HEIGHT, 1, ui_box);
            ILI9341_DrawStringNoDMA(14, top + 20, row ? "SAVER TYPE" : "SAVER TIME", ui_text, ui_background);
            ILI9341_DrawStringNoDMA(SETTINGS_VALUE_RIGHT - CHARWIDTH * strlen(value),
                                     top + 20, value, ui_value, ui_background);
            if (!row) ILI9341_DrawStringNoDMA(SETTINGS_UNIT_LEFT, top + 20, "s", ui_text, ui_background);
        }
        text_button(4, 194, 100, 46, "BACK", ui_box);
        text_button(216, 194, 100, 46, "OK", ui_box);
        uint16_t x, y;
        if (!next_tap(&x, &y)) continue;
        if (y >= 194 && y < 240) {
            if (x >= 4 && x < 104) return;
            if (x >= 216 && x < 316) { *draft = local; return; }
        }
        if (x < 4 || x >= 316 || y < SETTINGS_TOP) continue;
        unsigned row = (y - SETTINGS_TOP) / SETTINGS_PITCH;
        if (row >= 2 || (y - SETTINGS_TOP) % SETTINGS_PITCH >= SETTINGS_HEIGHT) continue;
        if (row) edit_saver_type(&local);
        else edit_setting(&local, SET_SAVER_TIME);
    }
}

/* No printf/float dependency: even the full signed 64-bit count fits the
   diagnostic's 220-pixel value area. */
static void format_signed(int64_t value, char text[24])
{
    char reverse[20];
    unsigned count = 0, pos = 0;
    uint64_t magnitude = value < 0 ? (uint64_t)(-(value + 1)) + 1U : (uint64_t)value;
    do { reverse[count++] = (char)('0' + magnitude % 10); magnitude /= 10; } while (magnitude);
    if (value < 0) text[pos++] = '-';
    while (count) text[pos++] = reverse[--count];
    text[pos] = '\0';
}

static void encoder_value(uint16_t y, const char *text, uint16_t colour)
{
    ILI9341_FillRect(88, y, 220, 23, ui_background);
    ILI9341_DrawStringNoDMA(308 - strlen(text) * CHARWIDTH, y, text, colour, ui_background);
}

enum { TEST_NONE = -1, TEST_ZERO, TEST_SCALE, TEST_BACK, TEST_RAISE, TEST_LOWER };
typedef struct {
    int candidate, origin, action;
    unsigned stable;
    uint32_t stable_at, release_at;
    bool contact, tap, tap_ready, releasing;
} MotorTestTouch;

static int motor_test_button(uint16_t x, uint16_t y)
{
    if (y >= 130 && y < 188) {
        if (x >= 4 && x < 154) return TEST_RAISE;
        if (x >= 166 && x < 316) return TEST_LOWER;
    }
    if (y >= 194 && y < 240) {
        if (x >= 4 && x < 104) return TEST_ZERO;
        if (x >= 110 && x < 210) return TEST_SCALE;
        if (x >= 216 && x < 316) return TEST_BACK;
    }
    return TEST_NONE;
}

static bool motor_test_stopped(void)
{
    MotorStatus status; Motor_ReadStatus(&status);
    return status.state == MOTOR_STOPPED && status.command == MOTOR_STOP && status.duty_percent == 0;
}

/* Every renewal follows a fresh coordinate reading, including between LCD
   regions. Never renew a motion command from a cached touch while rendering. */
static void motor_test_poll(MotorTestTouch *touch)
{
    Motor_Service();
    height_checkpoint_poll();
    if (touch->action != TEST_NONE) { Motor_Stop(); return; }
    uint16_t x, y;
    bool valid = Touch_GetPoint(&x, &y);
    uint32_t now = HAL_GetTick();
    int hit = valid ? motor_test_button(x, y) : TEST_NONE;
    bool movement = hit == TEST_RAISE || hit == TEST_LOWER;
    bool was_stopped = motor_test_stopped();
    if (!valid || !movement || hit != touch->candidate) Motor_Stop();
    if (valid) {
        if (!touch->contact) {
            touch->contact = true; touch->origin = hit; touch->tap_ready = false;
            touch->tap = hit >= TEST_ZERO && hit <= TEST_BACK &&
                         (hit != TEST_ZERO || was_stopped);
        }
        touch->releasing = false;
        if (movement || hit != touch->origin) touch->tap = false;
        if (hit != touch->candidate) {
            touch->candidate = hit; touch->stable = 1; touch->stable_at = now;
        } else if ((uint32_t)(now - touch->stable_at) >= 10U) {
            if (touch->stable < 3) ++touch->stable;
            touch->stable_at = now;
        }
        if (touch->tap && touch->stable >= 3) touch->tap_ready = true;
        if (movement && touch->stable >= 3 &&
            height_prepare_manual(hit == TEST_RAISE ? MOTOR_RAISE : MOTOR_LOWER,
                                  hit == TEST_RAISE ? ui_settings.raise_pct : ui_settings.lower_pct)) {
            uint16_t fresh_x, fresh_y;
            if (Touch_GetPoint(&fresh_x, &fresh_y) && motor_test_button(fresh_x, fresh_y) == hit)
                Motor_Request(hit == TEST_RAISE ? MOTOR_RAISE : MOTOR_LOWER,
                              hit == TEST_RAISE ? ui_settings.raise_pct : ui_settings.lower_pct);
            else Motor_Stop();
        }
    } else {
        touch->candidate = TEST_NONE; touch->stable = 0;
        if (Touch_IsPressed()) {
            /* An unstable coordinate or a drag never becomes a footer tap. */
            touch->tap = false; touch->releasing = false;
            touch->contact = true;
        } else {
            if (!touch->releasing) { touch->release_at = now; touch->releasing = true; }
            if ((uint32_t)(now - touch->release_at) >= 30U) {
                Motor_Release();
                if (touch->contact && touch->tap && touch->tap_ready)
                    touch->action = touch->origin;
                touch->contact = touch->tap = touch->tap_ready = touch->releasing = false;
            }
        }
    }
}

static void motor_test_status(const MotorStatus *motor, const EncoderSnapshot *encoder, char text[48])
{
    if (motor->fault != MOTOR_FAULT_NONE) {
        strcpy(text, Motor_FaultText());
        return;
    }
    if (motor->state == MOTOR_STARTING || motor->state == MOTOR_REVERSING) {
        strcpy(text, motor->state == MOTOR_STARTING ? "START " : "WAIT ");
        strcat(text, motor->command == MOTOR_RAISE ? "RAISE 0%" : "LOWER 0%");
    } else if (motor->state == MOTOR_RAISING || motor->state == MOTOR_LOWERING) {
        char duty[SETTINGS_TEXT_CAPACITY]; Settings_Format(SET_RAISE, motor->duty_percent, duty);
        strcpy(text, motor->state == MOTOR_RAISING ? "PWM RAISE " : "PWM LOWER ");
        strcat(text, duty); strcat(text, "%");
    } else strcpy(text, "PWM OFF 0%");
    strcat(text, encoder->fault ? " ENC FAULT" : encoder->direction > 0 ? " ENC POS" :
                 encoder->direction < 0 ? " ENC NEG" : " ENC IDLE");
}

static void encoder_test(DeviceSettings *draft, bool motor_mode)
{
    Motor_Stop();
    /* A live external-motor test stays visible without periodic screen taps. */
    bool old_idle = ui_idle_enabled;
    ui_idle_enabled = false;
    bool redraw = true;
    char old_count[24] = "", old_rate[24] = "", old_travel[24] = "";
    char old_inputs[24] = "", old_direction[48] = "";
    MotorTestTouch touch = {.candidate = TEST_NONE, .origin = TEST_NONE, .action = TEST_NONE};
    int old_raise = -1, old_lower = -1, old_zero = -1;
    uint16_t count_y = motor_mode ? 28 : 54, rate_y = motor_mode ? 53 : 86;
    uint16_t travel_y = motor_mode ? 78 : 118;
    uint32_t refreshed_at = HAL_GetTick() - 100U;
    while (1) {
        if (redraw) {
            Motor_Stop();
            ILI9341_FillScreen(ui_background);
            ILI9341_DrawStringNoDMA(8, 2, motor_mode ? "MOTOR TEST" : "ENCODER TEST", ui_text, ui_background);
            ILI9341_DrawStringNoDMA(14, count_y, "COUNT", ui_text, ui_background);
            ILI9341_DrawStringNoDMA(motor_mode ? 4 : 14, rate_y, motor_mode ? "CURRENT" : "cnt/s", ui_text, ui_background);
            ILI9341_DrawStringNoDMA(14, travel_y, "REL cm", ui_text, ui_background);
            if (motor_mode) {
                text_button(4, 130, 150, 58, "RAISE", ui_box);
                text_button(166, 130, 150, 58, "LOWER", ui_box);
                old_raise = old_lower = old_zero = -1;
            }
            text_button(4, 194, 100, 46, "ZERO", ui_box);
            text_button(110, 194, 100, 46, "SCALE", ui_box);
            text_button(216, 194, 100, 46, "BACK", ui_box);
            old_count[0] = old_rate[0] = old_travel[0] = old_inputs[0] = old_direction[0] = '\0';
            redraw = false;
        }
        if (motor_mode) {
            motor_test_poll(&touch);
            if (touch.action != TEST_NONE) {
                int action = touch.action; touch.action = TEST_NONE;
                if (action == TEST_ZERO && motor_test_stopped()) {
                    Encoder_Zero();
                    height_store(ui_settings.saved_height_centi_cm, false, false);
                }
                else if (action == TEST_SCALE) {
                    Motor_Stop(); edit_setting(draft, SET_ENCODER_SCALE); redraw = true;
                    touch = (MotorTestTouch){.candidate = TEST_NONE, .origin = TEST_NONE, .action = TEST_NONE};
                } else if (action == TEST_BACK) {
                    Motor_Stop(); ui_idle_enabled = old_idle; ui_last_touch = HAL_GetTick(); return;
                }
                if (redraw) continue;
            }
            if ((uint32_t)(HAL_GetTick() - refreshed_at) < 100U) { HAL_Delay(10); continue; }
            refreshed_at = HAL_GetTick();
        }
        EncoderSnapshot snapshot;
        Encoder_Read(&snapshot);
        char count[24], rate[24], travel[24], inputs[] = "A:0 B:0  X4";
        format_signed(snapshot.counts, count);
        uint16_t rate_colour = ui_value;
        if (motor_mode) {
            MotorCurrent measured; Motor_ReadCurrent(&measured);
            if (measured.state == MOTOR_CURRENT_VALID) {
                Settings_Format(SET_ENCODER_SCALE, (measured.milliamps + 5U) / 10U, rate);
                strcat(rate, " A");
            } else if (measured.state == MOTOR_CURRENT_OFF) strcpy(rate, "OFF");
            else {
                strcpy(rate, measured.state == MOTOR_CURRENT_CLIPPED ? "CS LIMIT" : "NO DATA");
                rate_colour = RED;
            }
            motor_test_poll(&touch);
        } else format_signed(snapshot.counts_per_second, rate);
        inputs[2] = (snapshot.ab & 1) ? '1' : '0';
        inputs[6] = (snapshot.ab & 2) ? '1' : '0';
        int32_t centi_cm;
        if (!snapshot.ready) strcpy(travel, "NOT READY");
        else if (snapshot.fault) strcpy(travel, "INVALID COUNT");
        else if (!draft->counts_configured) strcpy(travel, "SET SCALE");
        else if (!Encoder_TravelCentiCm(snapshot.counts, draft->counts_per_cm_centi, &centi_cm))
            strcpy(travel, "OUT OF RANGE");
        else {
            uint32_t magnitude = centi_cm < 0 ? (uint32_t)-centi_cm : (uint32_t)centi_cm;
            char whole[24]; format_signed(magnitude / 100, whole);
            unsigned pos = 0;
            if (centi_cm < 0) travel[pos++] = '-';
            strcpy(travel + pos, whole); pos += strlen(whole);
            travel[pos++] = '.'; travel[pos++] = '0' + (magnitude / 10) % 10;
            travel[pos++] = '0' + magnitude % 10; travel[pos] = '\0';
        }
        if (strcmp(count, old_count)) { encoder_value(count_y, count, ui_value); strcpy(old_count, count); }
        if (motor_mode) motor_test_poll(&touch);
        if (strcmp(rate, old_rate)) { encoder_value(rate_y, rate, rate_colour); strcpy(old_rate, rate); }
        if (motor_mode) motor_test_poll(&touch);
        if (strcmp(travel, old_travel)) {
            encoder_value(travel_y, travel, snapshot.ready && !snapshot.fault && draft->counts_configured ? ui_value : RED);
            strcpy(old_travel, travel);
        }
        if (motor_mode) motor_test_poll(&touch);
        if (strcmp(inputs, old_inputs)) {
            uint16_t input_x = motor_mode ? 187 : 8, input_y = motor_mode ? 2 : 28;
            ILI9341_FillRect(input_x, input_y, motor_mode ? 121 : 304, 23, ui_background);
            ILI9341_DrawStringNoDMA(input_x, input_y, inputs, ui_text, ui_background); strcpy(old_inputs, inputs);
        }
        if (motor_mode) motor_test_poll(&touch);
        const char *direction = !snapshot.ready ? "NOT READY" : snapshot.fault ? "COUNT FAULT - ZERO" :
            snapshot.direction > 0 ? "DIR: POSITIVE" : snapshot.direction < 0 ? "DIR: NEGATIVE" : "DIR: STOPPED";
        MotorStatus motor; Motor_ReadStatus(&motor);
        char status[48];
        if (motor_mode) { motor_test_status(&motor, &snapshot, status); direction = status; }
        if (strcmp(direction, old_direction)) {
            uint16_t y = motor_mode ? 103 : 150;
            ILI9341_FillRect(8, y, 304, 23, ui_background);
            ILI9341_DrawStringNoDMA(8, y, direction, snapshot.fault || motor.fault ? RED : ui_text, ui_background);
            strcpy(old_direction, direction);
        }
        if (motor_mode) {
            motor_test_poll(&touch);
            bool raising = touch.candidate == TEST_RAISE && touch.stable >= 3;
            bool lowering = touch.candidate == TEST_LOWER && touch.stable >= 3;
            if ((int)raising != old_raise) {
                text_button(4, 130, 150, 58, "RAISE", raising ? ui_highlight : ui_box); old_raise = raising;
            }
            motor_test_poll(&touch);
            if ((int)lowering != old_lower) {
                text_button(166, 130, 150, 58, "LOWER", lowering ? ui_highlight : ui_box); old_lower = lowering;
            }
            motor_test_poll(&touch);
            bool zero = motor_test_stopped();
            if ((int)zero != old_zero) {
                text_button(4, 194, 100, 46, "ZERO", zero ? ui_box : ((ui_box & 0xf7deU) >> 1) + ((ui_background & 0xf7deU) >> 1));
                old_zero = zero;
            }
            motor_test_poll(&touch);
            HAL_Delay(10);
            continue;
        }
        uint16_t x, y;
        if (!next_tap_timed(&x, &y, 160)) continue;
        if (y < 194 || y >= 240) continue;
        if (x >= 4 && x < 104) Encoder_Zero();
        else if (x >= 110 && x < 210) { edit_setting(draft, SET_ENCODER_SCALE); redraw = true; }
        else if (x >= 216 && x < 316) {
            ui_idle_enabled = old_idle; ui_last_touch = HAL_GetTick(); return;
        }
    }
}

static void draw_settings(unsigned page, const DeviceSettings *draft, const char *error)
{
    ILI9341_FillScreen(ui_background);
    char title[] = "SETTINGS 1/1";
    title[9] = (char)('1' + page);
    title[11] = (char)('0' + SETTINGS_PAGES);
    ILI9341_DrawStringNoDMA(8, 5, error ? error : title,
                           error ? RED : ui_text, ui_background);
    unsigned first = page * SETTINGS_ROWS;
    for (unsigned row = 0; row < SETTINGS_ROWS && first + row < SETTINGS_OPTIONS; ++row) {
        unsigned option = first + row;
        uint16_t top = SETTINGS_TOP + row * SETTINGS_PITCH;
        ILI9341_DrawRect(4, top, 312, SETTINGS_HEIGHT, 1, ui_box);
        SettingField field = menu_order[option];
        if (field == SET_COUNT) {
            ILI9341_DrawStringNoDMA(14, top + 20, "SCREEN CALIBRATION", ui_text, ui_background);
        } else if (field == MENU_MOTOR) {
            ILI9341_DrawStringNoDMA(14, top + 20, "MOTOR TEST", ui_text, ui_background);
        } else if (field == MENU_DIRECTION) {
            ILI9341_DrawStringNoDMA(14, top + 20, "DIRECTIONS", ui_text, ui_background);
        } else if (field == MENU_SAVER) {
            ILI9341_DrawStringNoDMA(14, top + 20, "SCREENSAVER", ui_text, ui_background);
        } else if (field == MENU_COLOUR) {
            ILI9341_DrawStringNoDMA(14, top + 20, "UI COLOURS", ui_text, ui_background);
            ILI9341_FillRect(SETTINGS_VALUE_RIGHT - 33, top + 20, 33, 23,
                             Settings_Colour(draft->colour_index));
        } else {
            char value[SETTINGS_TEXT_CAPACITY];
            Settings_Format(field, Settings_Get(draft, field), value);
            /* Use the same right edge and unit spacing on every menu page. */
            bool encoder = field == SET_ENCODER_SCALE;
            if (encoder && !draft->counts_configured) strcpy(value, "NOT SET");
            ILI9341_DrawStringNoDMA(14, top + 20, encoder ? "ENC SCALE" : field_names[field], ui_text, ui_background);
            ILI9341_DrawStringNoDMA(SETTINGS_VALUE_RIGHT - CHARWIDTH * strlen(value),
                                      top + 20, value, ui_value, ui_background);
            ILI9341_DrawStringNoDMA(SETTINGS_UNIT_LEFT, top + 20, encoder ? "cnt/cm" :
                field == SET_DECEL_DISTANCE ? "cm" : Settings_Decimals(field) == 1 ? "A" :
                (field == SET_LOWER || field == SET_RAISE || field == SET_MIN_PWM) ? "%" : "cm", ui_text, ui_background);
        }
    }
    text_button(4, SETTINGS_FOOTER, 100, 46, "CANCEL", ui_box);
    text_button(110, SETTINGS_FOOTER, 100, 46, "NEXT", ui_box);
    text_button(216, SETTINGS_FOOTER, 100, 46, "SAVE", ui_box);
}

static void edit_directions(DeviceSettings *draft)
{
    Motor_Stop();
    DeviceSettings local = *draft;
    while (1) {
        ILI9341_FillScreen(ui_background);
        ILI9341_DrawStringNoDMA(8, 5, "DIRECTIONS", ui_text, ui_background);
        for (unsigned row = 0; row < 2; ++row) {
            uint16_t y = SETTINGS_TOP + row * SETTINGS_PITCH;
            bool reversed = row ? local.encoder_reversed : local.motor_reversed;
            ILI9341_DrawRect(4, y, 312, SETTINGS_HEIGHT, 1, ui_box);
            ILI9341_DrawStringNoDMA(14, y + 20, row ? "ENCODER" : "MOTOR", ui_text, ui_background);
            const char *value = reversed ? "REVERSED" : "NORMAL";
            ILI9341_DrawStringNoDMA(304 - strlen(value) * CHARWIDTH, y + 20, value, ui_value, ui_background);
        }
        text_button(4, 194, 100, 46, "BACK", ui_box);
        text_button(216, 194, 100, 46, "OK", ui_box);
        uint16_t x, y;
        if (!next_tap(&x, &y)) continue;
        if (y >= 194 && y < 240) {
            if (x >= 4 && x < 104) return;
            if (x >= 216 && x < 316) { *draft = local; return; }
        }
        if (x < 4 || x >= 316 || y < SETTINGS_TOP) continue;
        unsigned row = (y - SETTINGS_TOP) / SETTINGS_PITCH;
        if (row < 2 && (y - SETTINGS_TOP) % SETTINGS_PITCH < SETTINGS_HEIGHT) {
            if (row) local.encoder_reversed ^= 1;
            else local.motor_reversed ^= 1;
        }
    }
}

static void settings_menu(void)
{
    Motor_Stop();
    DeviceSettings draft = ui_settings;
    unsigned page = 0;
    const char *error = NULL;
    while (1) {
        apply_theme(&draft);
        draw_settings(page, &draft, error);
        uint16_t x, y;
        if (!next_tap(&x, &y)) continue;
        if (y >= SETTINGS_FOOTER && y < 240) {
            if (x >= 4 && x < 104) return; /* Discard the draft. */
            if (x >= 110 && x < 210) { page = (page + 1) % SETTINGS_PAGES; error = NULL; continue; }
            if (x >= 216 && x < 316) {
                /* Position checkpoints can change while this settings draft is
                   open. Merge their latest metadata instead of saving stale data. */
                draft.saved_height_centi_cm = ui_settings.saved_height_centi_cm;
                draft.height_saved = ui_settings.height_saved; draft.height_dirty = ui_settings.height_dirty;
                if (draft.counts_per_cm_centi != ui_settings.counts_per_cm_centi ||
                    draft.counts_configured != ui_settings.counts_configured ||
                    draft.encoder_reversed != ui_settings.encoder_reversed)
                    draft.height_saved = draft.height_dirty = 0;
                error = Settings_Error(&draft);
                if (error) continue;
                if (memcmp(&draft, &ui_settings, sizeof(draft)) == 0) return;
                if (!TouchCal_SaveSettings(&ui_calibration, &draft)) {
                    error = "FLASH SAVE FAILED";
                    continue;
                }
                ui_settings = draft;
                Motor_SetReversed(ui_settings.motor_reversed != 0);
                Encoder_SetReversed(ui_settings.encoder_reversed != 0);
                Motor_Configure(&ui_settings);
                return;
            }
        }
        if (x < 4 || x >= 316 || y < SETTINGS_TOP || y >= SETTINGS_FOOTER) continue;
        unsigned row = (y - SETTINGS_TOP) / SETTINGS_PITCH, option = page * SETTINGS_ROWS + row;
        if (row >= SETTINGS_ROWS || (y - SETTINGS_TOP) % SETTINGS_PITCH >= SETTINGS_HEIGHT ||
            option >= SETTINGS_OPTIONS) continue;
        if (menu_order[option] == SET_COUNT) {
            ui_idle_enabled = false;
            calibrate_touch();
            ui_idle_enabled = true;
            ui_last_touch = HAL_GetTick();
        }
        else if (menu_order[option] == MENU_DIRECTION) edit_directions(&draft);
        else if (menu_order[option] == MENU_MOTOR) encoder_test(&draft, true);
        else if (menu_order[option] == MENU_SAVER) edit_saver(&draft);
        else if (menu_order[option] == MENU_COLOUR) edit_theme(&draft);
        else edit_setting(&draft, menu_order[option]);
        error = NULL;
    }
}

void hmi_main(void)
{
    height_store_failed = height_observed = height_drawn = false;
    height_attempt_at = HAL_GetTick() - 1000U;
    Motor_Stop();
    ui_idle_enabled = false;
    ILI9341_Init();
    Motor_CurrentInit();
    Touch_Init();
    TouchCalibration cal;
    bool ready = TouchCal_Load(&cal);
    if (ready) { Touch_SetCalibration(&cal); ui_calibration = cal; }
    TouchCal_LoadSettings(&ui_settings);
    Motor_SetReversed(ui_settings.motor_reversed != 0);
    Encoder_SetReversed(ui_settings.encoder_reversed != 0);
    Motor_Configure(&ui_settings);
    if (ui_settings.height_saved && !ui_settings.height_dirty)
        Motor_RestoreHeight(ui_settings.saved_height_centi_cm);
    apply_theme(&ui_settings);

    /* Raw contact at startup offers recovery even if an old mapping is wrong. */
    if (ready && Touch_IsPressed()) {
        message("HOLD TO RECALIBRATE", "RELEASE TO START UI");
        uint32_t start = HAL_GetTick();
        while (Touch_IsPressed() && (uint32_t)(HAL_GetTick() - start) < 2000)
            HAL_Delay(10);
        if (Touch_IsPressed()) ready = false;
    }
    while (!ready) ready = calibrate_touch();
    draw_ready_screen();
    ui_last_touch = HAL_GetTick();
    ui_idle_enabled = true;

    int highlighted = -1, candidate = -1;
    unsigned stable = 0, released = 0;
    int tap_origin = -1, tap_action = -1;
    bool contact_active = false, tap_cancelled = false;
    bool motor_fault_shown = false;
    uint32_t height_at = HAL_GetTick();
    while (1) {
        Motor_Service();
        if (idle_poll()) {
            Motor_Stop();
            highlighted = candidate = -1; stable = released = 0;
            draw_ready_screen();
            motor_fault_shown = false;
            continue;
        }
        uint16_t x, y;
        bool touching = Touch_GetPoint(&x, &y);
        int hit = touching ? button_at(x, y) : -1;
        /* Stop before any potentially blocking drawing. Invalid coordinates,
           leaving a movement button or releasing contact all cancel motion. */
        if (!touching || (hit != 4 && hit != 5) || hit != candidate) Motor_Stop();
        if (touching) {
            if (!contact_active) { contact_active = true; tap_origin = hit; tap_cancelled = false; }
            if (hit != tap_origin) { tap_cancelled = true; tap_action = -1; }
            released = 0;
            stable = hit == candidate ? stable + (stable < 3) : 1;
            candidate = hit;
            if (stable >= 3 && !tap_cancelled) tap_action = hit;
            if (stable >= 3 && (hit == 4 || hit == 5) &&
                height_prepare_manual(hit == 4 ? MOTOR_RAISE : MOTOR_LOWER,
                                      hit == 4 ? ui_settings.raise_pct : ui_settings.lower_pct)) {
                uint16_t fresh_x, fresh_y;
                if (Touch_GetPoint(&fresh_x, &fresh_y) && button_at(fresh_x, fresh_y) == hit)
                    Motor_Request(hit == 4 ? MOTOR_RAISE : MOTOR_LOWER,
                                  hit == 4 ? ui_settings.raise_pct : ui_settings.lower_pct);
                else Motor_Stop();
            }
            if (stable >= 3 && hit != highlighted) {
                highlight_button(highlighted, ui_box);
                highlighted = hit;
                highlight_button(highlighted, ui_highlight);
            }
        } else if (!Touch_IsPressed()) {
            Motor_Release();
            if (++released >= 4) {
                int action = tap_action;
                contact_active = tap_cancelled = false; tap_origin = tap_action = -1;
                highlight_button(highlighted, ui_box);
                highlighted = candidate = -1; stable = released = 0;
                if (action == 0) {
                    settings_menu();
                    apply_theme(&ui_settings);
                    draw_ready_screen();
                    motor_fault_shown = false;
                } else if (action >= 1 && action <= 3) {
                    run_preset((unsigned)action - 1); draw_ready_screen(); motor_fault_shown = false;
                } else if (action == 6) {
                    set_current_height(); draw_ready_screen(); motor_fault_shown = false;
                }
            }
        } else { candidate = -1; stable = 0; contact_active = tap_cancelled = true; tap_action = -1; }
        /* Only redraw live height while stopped; drawing never delays a
           manual hold renewal. Preset progress has its own serviced view. */
        if (Motor_GetState() == MOTOR_STOPPED && (uint32_t)(HAL_GetTick() - height_at) >= 200U) {
            draw_height(); height_at = HAL_GetTick();
        }
        bool has_fault = Motor_GetFault() != MOTOR_FAULT_NONE || height_store_failed;
        if (has_fault != motor_fault_shown) {
            /* Above the memory buttons, clear of the height and motor buttons. */
            ILI9341_FillRect(8, 130, 220, 23, ui_background);
            if (has_fault) ILI9341_DrawStringNoDMA(8, 130,
                Motor_GetFault() ? Motor_FaultText() : "HEIGHT SAVE FAILED",
                RED, ui_background);
            motor_fault_shown = has_fault;
        }
        HAL_Delay(10);
    }
}

