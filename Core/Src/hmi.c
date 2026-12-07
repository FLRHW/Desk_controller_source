 #include "main.h"
#include "hmi.h"
#include "ILI9341_driver.h"
#include "touch.h"
#include "touch_calibration.h"
#include "device_settings.h"
#include "fonts.h"
#include "motor_control.h"
#include "encoder.h"
#include "desk_usb.h"
#include "watchdog.h"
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

static DeviceSettings ui_settings;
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
static bool usb_home;
static bool usb_prepare(void);
/* A saver wake invalidates modal contents; rejected touches do not. */
static bool ui_menu_invalidated;
static bool editing_height, height_drawn, teaching_view;
static MotorDirection timed_jog_direction;
static bool limit_sound_pending, limit_sound_releasing;
static uint32_t limit_sound_released_at;
static char height_old_text[24];
static unsigned height_old_scale;
static uint8_t height_old_uncertain;
static uint16_t height_old_ink, height_old_background;
static void height_checkpoint_poll(void);
static bool height_prepare_motion(void);
static bool height_prepare_manual(MotorDirection direction, unsigned percent, bool test);
static void draw_height(void);
static void menu_notice(const char *title,const char *line);
/* Cooperative sound servicing, without renewing ordinary motion leases.
   Display/flash stalls are still bounded by the independent50-ms sound lease. */
static void ui_delay(uint32_t ms)
{
    bool pressed=Touch_IsPressed();
    DeskUSB_Poll(usb_home,pressed,&ui_settings,usb_prepare);
    if(pressed)limit_sound_releasing=false;
    else if(limit_sound_pending) {
        if(!limit_sound_releasing){limit_sound_releasing=true;limit_sound_released_at=HAL_GetTick();}
        else if((uint32_t)(HAL_GetTick()-limit_sound_released_at)>=30U) {
            limit_sound_pending=false;
            if(!Motor_GetFault())MotorSound_Notify(MOTOR_SOUND_INVALID);
        }
    }
    MotorSound_Service(pressed);
    Watchdog_Service();
    while(ms--){HAL_Delay(1);DeskUSB_Poll(usb_home,Touch_IsPressed(),&ui_settings,usb_prepare);MotorSound_Service(Touch_IsPressed());Watchdog_Service();}
}
/* Menu/flash transitions wait cooperatively for a requested user stop.
   Polling paths below request it without waiting, preserving fresh touch input. */
static void ui_stop_motion(void)
{
    Motor_UserStop();
    while(Motor_MovingTo() || MotorSound_Driving()){Motor_Service();ui_delay(1);}
    Motor_Stop(); /* Finalise status if timer OFF preceded the next SysTick. */
}
static __attribute__((noinline)) void draw_home_status(const char *text)
{
    ILI9341_FillRect(70,2,160,25,ui_background);
    ILI9341_DrawStringNoDMA(70,2,text,ui_text,ui_background);
}
static void draw_fault_reset(void)
{
    const char *reason = Motor_GetFault()==MOTOR_FAULT_CURRENT ? "OVERCURRENT" :
        Motor_GetFault()==MOTOR_FAULT_SENSE ? "CURRENT SENSE" :
        Motor_GetFault()==MOTOR_FAULT_ENCODER ? "ENCODER FAULT" :
        Motor_GetFault()==MOTOR_FAULT_STALL ? "NO PROGRESS" :
        Motor_GetFault()==MOTOR_FAULT_WRONG_DIRECTION ? "WRONG DIRECTION" :
        Motor_GetFault()==MOTOR_FAULT_SWITCH ? "LIMIT SWITCHES" :
        Motor_GetFault()==MOTOR_FAULT_RUN_TIME ? "RUN TIME" :
        Motor_GetFault()==MOTOR_FAULT_TIMEOUT ? "COMMAND TIMEOUT" : "MOTOR FAULT";
    draw_home_status(reason);
    ILI9341_DrawRect(8,106,220,44,1,ui_box);
    ILI9341_DrawStringNoDMA(30,117,"RESET - HOLD 3s",ui_text,ui_background);
}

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


/* Keep USB responsive while clearing Home or the idle display. Modal/home
   authorization is unchanged; no nested polling inside the LCD driver. */
static void clear_display(uint16_t colour)
{
    for(unsigned y=0;y<DISPHEIGHT;y+=8){
        ILI9341_FillRect(0,y,DISPWIDTH,8,colour);
        ui_delay(0);
    }
}

static void draw_screen(void)
{
    height_drawn = false;
    /*
     * Background
     */
    clear_display(ui_background);


    /*
     * Menu/settings
     */
    draw_menu_icon();


    draw_height();
    ui_delay(0);

    /*
     * Lift / Lower
     */
    draw_lift_button();
    draw_lower_button();
    ui_delay(0);

    /*
     * Memory buttons
     */
    draw_memory_button(M1_X, "M1");
    draw_memory_button(M2_X, "M2");
    draw_memory_button(M3_X, "M3");
    if (Motor_GetFault() != MOTOR_FAULT_NONE) draw_fault_reset();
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
        ui_delay(10);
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
        ui_delay(10);
    }
    return false;
}

static TouchCalibration ui_calibration;
static bool height_store_failed, height_observed;
static uint8_t height_uncertain_saved;
static int32_t height_observed_value;
static uint32_t height_quiet_at, height_attempt_at;

/* Flash is single-bank: only program/erase with all motor outputs stopped.
   Commit a dirty marker before movement, then one checkpoint after coasting.
   Repeated stationary polling never writes, and an interrupted move is never
   silently restored as an exact height on reboot. */
static bool height_store(int32_t height, bool saved, bool dirty)
{
    if(MotorSound_Driving())return false;
    MotorStatus status; Motor_ReadStatus(&status);
    if (status.command != MOTOR_STOP || status.direction != MOTOR_STOP || status.duty_percent) return false;
    DeviceSettings next = ui_settings;
    next.saved_height_centi_cm = height;
    next.height_saved = saved; next.height_dirty = dirty;
    if (!memcmp(&next, &ui_settings, sizeof(next)) && height_uncertain_saved==next.timed.uncertain) return true;
    if (height_store_failed && (uint32_t)(HAL_GetTick() - height_attempt_at) < 1000U) return false;
    height_attempt_at = HAL_GetTick();
    if (!TouchCal_SaveSettings(&ui_calibration, &next)) { height_store_failed = true; return false; }
    ui_settings = next;height_uncertain_saved=next.timed.uncertain; height_store_failed = false; return true;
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

static bool usb_prepare(void)
{
    bool ok=height_prepare_motion();
    return ok && !Touch_IsPressed();
}

static bool height_prepare_manual(MotorDirection direction, unsigned percent, bool test)
{
    if (teaching_view) { Motor_Service();
        if(timed_jog_direction && direction!=timed_jog_direction){Motor_UserStop();return false;}
        return percent && !Motor_GetFault(); }
    if (!percent) { Motor_UserStop(); return false; }
    /* The latched fault already owns its stop. Do not truncate its1ms current
       taper merely by polling a still-held button; release/Stop still wins. */
    if (Motor_GetFault()) return false;
    if (!test && Motor_GetState() == MOTOR_STOPPED) {
        int32_t height;
        if (Motor_GetHeight(&height) &&
            ((direction == MOTOR_RAISE && height >= (int32_t)ui_settings.max_cm * 100) ||
             (direction == MOTOR_LOWER && height <= (int32_t)ui_settings.min_cm * 100))) {
            /* Once on release, never repeatedly while an outward press is held.
               Keep the ordinary touch-preempts-audio and all audio safety gates. */
            limit_sound_pending=true;return false;
        }
    }
    limit_sound_pending=false; /* Moving away supersedes a rejected outward hold. */
    bool ready = height_prepare_motion();
    if (ready) Motor_Service(); /* Flash may have taken longer than a command lease. */
    return ready;
}

static void height_checkpoint_poll(void)
{
    if(teaching_view)return;
    if(ui_settings.timed.mode && ui_settings.timed.status && (Motor_Limits()==1 || Motor_Limits()==2)) {
        Motor_TimedReference();
        if(ui_settings.timed.uncertain){ui_settings.timed.uncertain=0;height_observed=false;
            height_store(ui_settings.saved_height_centi_cm,false,false);}
    }
    if(MotorSound_Busy()){height_observed=false;return;}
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
    ui_stop_motion();
    static const uint16_t targets[5][2] = {
        {24, 24}, {295, 24}, {24, 215}, {295, 215}, {159, 119}
    };
    uint16_t raw[5][2];
    TouchCalibration cal;
    for (unsigned i = 0; i < 5; ++i) {
        if (!capture_target(i, targets[i][0], targets[i][1], raw[i])) {
            message("TOUCH NOT CAPTURED", "PLEASE TRY AGAIN");
            ui_delay(1500);
            return false;
        }
        if (i == 2 && !TouchCal_Build(&cal, raw, targets)) {
            message("CALIBRATION FAILED", "PLEASE TRY AGAIN");
            ui_delay(1500);
            return false;
        }
        if (i >= 3) {
            uint16_t x, y;
            bool mapped = TouchCal_Apply(&cal, raw[i][0], raw[i][1], &x, &y);
            int32_t dx = mapped ? (int32_t)x - targets[i][0] : 1000;
            int32_t dy = mapped ? (int32_t)y - targets[i][1] : 1000;
            if (dx * dx + dy * dy > 12 * 12) {
                message("CHECK POINT MISSED", "PLEASE TRY AGAIN");
                ui_delay(1500);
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
        ui_delay(2500);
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
    if (Motor_GetFault()!=MOTOR_FAULT_NONE && x>=8 && x<228 && y>=106 && y<150) return 7;
    for (unsigned i = 0; i < sizeof(buttons) / sizeof(buttons[0]); ++i) {
        const TouchButton *b = &buttons[i];
        if (x >= b->x && x < b->x + b->w && y >= b->y && y < b->y + b->h)
            return (int)i;
    }
    return -1;
}

static void highlight_button(int index, uint16_t color)
{
    if (index < 0 || index > 7) return;
    const TouchButton reset = {8,106,220,44};
    const TouchButton *b = index == 7 ? &reset : &buttons[index];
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

static const char *saver_names[SETTINGS_SAVER_TYPES] = {"TIME TRAVEL", "BOUNCE", "RAIN", "STARS"};

/* Radial star streaks accelerate outward by a squared phase. Only32 bytes
   of flash direction data, integer locals and tiny rectangles; no framebuffer
   or per-star RAM. Erase all old stars before drawing the next frame. */
static void time_travel(unsigned frame,uint16_t colour)
{
    static const int8_t rays[16][2]={
        {4,0},{4,2},{4,4},{2,4},{0,4},{-2,4},{-4,4},{-4,2},
        {-4,0},{-4,-2},{-4,-4},{-2,-4},{0,-4},{2,-4},{4,-4},{4,-2}};
    for(unsigned i=0;i<16;++i) {
        unsigned phase=(frame*2U+i*13U)&63U;
        for(unsigned tail=0;tail<3;++tail) {
            unsigned p=phase>tail?phase-tail:0;
            int radial=(int)(p*p);
            unsigned x=160+(int)rays[i][0]*radial*158/(4*4096);
            unsigned y=120+(int)rays[i][1]*radial*118/(4*4096);
            unsigned size=1+p/24U;
            uint16_t ink=tail&&colour?((colour&0xf7deU)>>1):colour;
            ILI9341_FillRect(x,y,size,size,ink);
        }
    }
}

/* Draw only small moving regions after the initial clear. No framebuffer,
   floating point, flash writes or motor activity is needed while idle. */
static void run_screensaver(void)
{
    ui_stop_motion();
    clear_display(BLACK);
    uint16_t saver_colour = Settings_Colour(ui_settings.value_colour_index);
    if (!saver_colour) saver_colour = WHITE;
    unsigned frame = 0;
    uint32_t last_frame = HAL_GetTick() - 80U;
    while (!Touch_IsPressed() && !DeskUSB_Connected()) {
        uint32_t now = HAL_GetTick();
        if ((uint32_t)(now - last_frame) >= 80U) {
            last_frame = now;
            unsigned old = frame ? frame - 1 : 0;
            if (ui_settings.saver_type == 0) {
                time_travel(old,BLACK);time_travel(frame,saver_colour);
            } else if (ui_settings.saver_type == 1) {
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
        ui_delay(10);
    }
    /* Consume the whole wake contact, even a long hold. */
    while (Touch_IsPressed()) ui_delay(10);
    ui_last_touch = HAL_GetTick();
}

/* Return true when the caller must redraw its current screen after waking. */
static bool idle_poll(void)
{
    MotorSound_Service(Touch_IsPressed());
    if (ui_idle_enabled) height_checkpoint_poll();
    uint32_t now = HAL_GetTick();
    /* An open desktop remote keeps the display awake, even without a motion
       session. Closing DTR restarts ordinary inactivity from this point. */
    if (Touch_IsPressed() || DeskUSB_Connected()) { ui_last_touch = now; return false; }
    if (ui_idle_enabled && !MotorSound_Busy() && ui_settings.saver_seconds && Motor_GetState() == MOTOR_STOPPED && (uint32_t)(now - ui_last_touch) >= ui_settings.saver_seconds * 1000U) {
        run_screensaver();
        ui_menu_invalidated = true;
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
        ui_delay(10);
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
        ui_delay(10);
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
    "RAISE STEADY CURRENT", "LOWER STEADY CURRENT", "ENCODER SCALE", "MIN HEIGHT", "MAX HEIGHT", "LOWER SPEED", "RAISE SPEED",
    "M1 HEIGHT", "M2 HEIGHT", "M3 HEIGHT", "SCREENSAVER TIME", "DECEL DISTANCE", "MIN PWM", "MAX RUN TIME", "RAMP UP TIME",
    "RAISE P1 CURRENT", "RAISE P1 END TIME", "RAISE P2 CURRENT", "RAISE P2 END TIME",
    "LOWER P1 CURRENT", "LOWER P1 END TIME", "LOWER P2 CURRENT", "LOWER P2 END TIME", "SOUND CURRENT LIMIT", "SOUND DUTY"
};

static const char *field_unit(SettingField field)
{
    if(Settings_EnvelopeField(field))return Settings_EnvelopeTime(field)?"ms":"A";
    return (field==SET_SAVER_TIME||field==SET_MAX_RUN_TIME||field==SET_RAMP_UP)?"s":
           field==SET_ENCODER_SCALE?"cnt/cm":field==SET_DECEL_DISTANCE?"cm":
           Settings_Decimals(field)==1?"A":
           (field==SET_SOUND_DUTY||field==SET_LOWER||field==SET_RAISE||field==SET_MIN_PWM)?"%":"cm";
}
/* Physical taught travel bounds the operational editors. Endpoint measurement
   itself deliberately keeps0..180, independent of any older calibration. */
static bool editor_height_bounds(const DeviceSettings *s,SettingField field,uint32_t *low,uint32_t *high)
{
    bool preset=field>=SET_M1 && field<=SET_M3;
    if(!preset && field!=SET_MIN && field!=SET_MAX)return false;
    *low=preset?s->min_cm:0;*high=preset?s->max_cm:180;
    bool physical=!editing_height && (s->timed.mode?s->timed.status:s->cal_valid);
    if(physical) {
        unsigned bottom=s->timed.mode?s->timed.low_cm:s->cal_low_cm;
        unsigned top=s->timed.mode?s->timed.high_cm:s->cal_high_cm;
        if(*low<bottom)*low=bottom;
        if(*high>top)*high=top;
    }
    return true;
}
static void draw_editor(const DeviceSettings *draft, SettingField field, const char *value, const char *error)
{
    static const char *keys[16] = {"1","2","3","DEL","4","5","6","CLR",
                                    "7","8","9","OK","BACK","0",".",""};
    ILI9341_FillScreen(ui_background);
    ILI9341_DrawStringNoDMA(8, 2, editing_height ? (timed_jog_direction==MOTOR_RAISE?"HIGH HEIGHT":timed_jog_direction==MOTOR_LOWER?"LOW HEIGHT":"SET CURRENT HEIGHT") : field_names[field], ui_text, ui_background);
    ILI9341_DrawStringNoDMA(8, 27, value[0] ? value : "_", ui_value, ui_background);
    const char *unit = field_unit(field);
    unsigned unit_x = 8 + ((value[0] ? strlen(value) : 1) + 1) * CHARWIDTH;
    ILI9341_DrawStringNoDMA(unit_x, 27, unit, ui_value, ui_background);
    const char *hint = field == SET_SOUND_DUTY ? "1-50% / STEP 1" : field == SET_SOUND_CURRENT ? "0.1-8.0 A / STEP 0.1" : field == SET_RAMP_UP ? "0-5 s / STEP 0.1" : field == SET_MAX_RUN_TIME ? "FULL TRAVEL: 1-3600 s" : field == SET_MIN_PWM ? "0-100% / 0=OFF" : field == SET_DECEL_DISTANCE ? "0-180 cm / 0=OFF" : field == SET_SAVER_TIME ? "0=OFF / 10-300 s" : field == SET_ENCODER_SCALE ? "0.10-1000000 / STEP 0.01" : Settings_Decimals(field) == 1 ? "0.1-8.0 A / STEP 0.1" :
                       (field == SET_LOWER || field == SET_RAISE || field == SET_MIN_PWM) ? "0-100 PERCENT" : "0-180 cm";
    if(Settings_EnvelopeField(field))hint=Settings_EnvelopeTime(field)?"0-5000 ms / FROM START":
        Settings_EnvelopeUnlimited(field)?"0=UNLIMITED / 0.1-8 A":"0.1-8.0 A / STEP 0.1";
    char range[24];uint32_t minimum,maximum;
    if(editor_height_bounds(draft,field,&minimum,&maximum)) {
        char low[SETTINGS_TEXT_CAPACITY],high[SETTINGS_TEXT_CAPACITY];
        Settings_Format(SET_MIN,minimum,low);Settings_Format(SET_MAX,maximum,high);
        strcpy(range,low);strcat(range,"-");strcat(range,high);strcat(range," cm");
        hint=minimum>maximum?"FIX HEIGHT LIMITS":range;
    }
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
    bool redraw = true;
    while (1) {
        if (redraw || ui_menu_invalidated) {
            draw_editor(draft, field, value, error);
            redraw = ui_menu_invalidated = false;
        }
        uint16_t x, y;
        if (!next_tap(&x, &y)) continue;
        if (x < 8 || y < 78) continue;
        unsigned col = (x - 8) / 78, row = (y - 78) / 39;
        if (col >= 4 || row >= 4 || (x - 8) % 78 >= 70 || (y - 78) % 39 >= 35) continue;
        unsigned key = row * 4 + col;
        if (key == 12) return false; /* BACK cancels this field only. */
        if (key == 11) {
            uint32_t parsed,low,high;bool bounded=editor_height_bounds(draft,field,&low,&high);
            if (Settings_Parse(field, value, &parsed) &&
                (!bounded || (parsed>=low && parsed<=high)) &&
                Settings_Set(draft, field, parsed)) return true;
            error = "VALUE OUT OF RANGE"; redraw = true;
            MotorSound_Notify(MOTOR_SOUND_INVALID);
            continue;
        }
        if (key == 15 || (key == 14 && Settings_Decimals(field) == 0)) continue;
        if (key == 3 || key == 7) {
            unsigned length = (unsigned)strlen(value);
            if (selected || key == 7) value[0] = '\0';
            else if (length) value[length - 1] = '\0';
            selected = false; error = NULL; redraw = true;
            continue;
        }
        char next[SETTINGS_TEXT_CAPACITY];
        strcpy(next, selected ? "" : value);
        unsigned length = (unsigned)strlen(next);
        if (key == 14) {
            if (strchr(next, '.') != NULL) {MotorSound_Notify(MOTOR_SOUND_INVALID);continue;}
            if (length >= sizeof(next) - 1) {MotorSound_Notify(MOTOR_SOUND_INVALID);continue;}
            next[length] = '.'; next[length + 1] = '\0';
        } else {
            static const char digits[16] = {'1','2','3',0,'4','5','6',0,'7','8','9',0,0,'0',0,0};
            /* Replace an integer zero instead of accumulating leading zeros. */
            unsigned at = length == 1 && next[0] == '0' ? 0 : length;
            if (at >= sizeof(next) - 1) {MotorSound_Notify(MOTOR_SOUND_INVALID);continue;}
            next[at] = digits[key]; next[at + 1] = '\0';
        }
        uint32_t candidate;
        uint32_t low,high;
        bool above_max = editor_height_bounds(draft,field,&low,&high) &&
            Settings_Parse(field,next,&candidate) && candidate>high;
        if (Settings_InputAllowed(field, next) && !above_max) {
            strcpy(value, next); selected = false; error = NULL;
        } else {error = "VALUE LIMIT REACHED";MotorSound_Notify(MOTOR_SOUND_INVALID);}
        redraw = true;
    }
}

/* A clean stopped-height checkpoint restores the incremental coordinate after
   reboot. Interrupted moves require confirmation of their last saved height.
   Changing encoder scale/sign or ZERO still invalidates the reference. */
static void draw_height(void)
{
    if(ui_settings.timed.mode && Motor_GetState()==MOTOR_STOPPED &&
       (!height_drawn || height_old_uncertain!=ui_settings.timed.uncertain)) {
        ILI9341_FillRect(70,2,160,25,ui_background);
        ILI9341_DrawStringNoDMA(70,2,ui_settings.timed.uncertain?"EST UNCERTAIN":"ESTIMATED",ui_value,ui_background);
        height_old_uncertain=ui_settings.timed.uncertain;
    }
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
        ILI9341_FillRect(53, 54, 180, 50, ui_background);
    if (scale == 2) ILI9341_DrawStringScale(53, 58, text, 2, ui_value, ui_background);
    else ILI9341_DrawStringNoDMA(68, 80, text, ui_value, ui_background);
    strcpy(height_old_text, text); height_old_scale = scale;
    height_old_ink = ui_value; height_old_background = ui_background; height_drawn = true;
}

static void set_current_height(void)
{
    ui_stop_motion();
    if(ui_settings.timed.mode && !ui_settings.timed.status){menu_notice("TIMED MODE","CALIBRATE HEIGHT FIRST");return;}
    if (!ui_settings.timed.mode && !ui_settings.counts_configured) {
        MotorSound_Notify(MOTOR_SOUND_INVALID);message("SET ENC SCALE FIRST", "IN SETTINGS"); ui_delay(1500); return;
    }
    DeviceSettings input = ui_settings;
    int32_t height;
    input.memory_cm[0] = Motor_GetHeight(&height) && height >= 0 ? (unsigned)(height + 50) / 100 :
        ui_settings.height_saved && ui_settings.saved_height_centi_cm >= 0 ?
        (unsigned)(ui_settings.saved_height_centi_cm + 50) / 100 : ui_settings.min_cm;
    editing_height = true;
    while (edit_setting(&input, SET_M1)) {
        if (Motor_SetHeight(input.memory_cm[0])) {
            ui_settings.timed.uncertain=0;
            if (!height_store((int32_t)input.memory_cm[0] * 100, true, false)) {
                message("HEIGHT SAVE FAILED", "RETRY WHILE STOPPED"); ui_delay(1500);
            } else MotorSound_Notify(MOTOR_SOUND_SAVED);
            break;
        }
        MotorSound_Notify(MOTOR_SOUND_INVALID);message("HEIGHT OUTSIDE LIMITS", "CHECK MIN/MAX OR FAULT"); ui_delay(1500);
    }
    editing_height = false;
}

static void run_preset(unsigned index)
{
    ui_stop_motion();
    const char *error = Motor_MoveError(ui_settings.memory_cm[index]);
    if (error) { MotorSound_Notify(MOTOR_SOUND_INVALID);message("PRESET NOT STARTED", error); ui_delay(1500); return; }
    int32_t current_height;
    if (Motor_GetHeight(&current_height) && current_height == (int32_t)ui_settings.memory_cm[index] * 100) return;
    /* Initial drawing and the dirty-marker flash write run with PWM off. */
    draw_screen();
    char title[] = "MOVING TO M1"; title[11] = '1' + index;
    draw_home_status(title);
    ILI9341_DrawStringNoDMA(40, 125, "TOUCH TO STOP", ui_text, ui_background);
    if (!height_prepare_motion()) {
        message("PRESET NOT STARTED", "HEIGHT SAVE FAILED"); ui_delay(1500); return;
    }
    /* A new touch during drawing/flash is a stop, not permission to start. */
    if (Touch_IsPressed()) { while (Touch_IsPressed()) ui_delay(10); return; }
    Motor_Service();
    if (!Motor_MoveTo(ui_settings.memory_cm[index])) {
        error = Motor_MoveError(ui_settings.memory_cm[index]);
        message("PRESET NOT STARTED", error ? error : "MOTOR NOT READY"); ui_delay(1500); return;
    }
    while (Motor_MovingTo()) {
        if (Touch_IsPressed()) { ui_stop_motion(); while (Touch_IsPressed()) ui_delay(10); break; }
        Motor_Service();
        draw_height(); /* Cached digits; the home controls remain visible. */
        if (Touch_IsPressed()) { ui_stop_motion(); while (Touch_IsPressed()) ui_delay(10); break; }
        Motor_Service();
        ui_delay(10);
    }
    bool reached=Motor_TakeTargetReached();
    ui_stop_motion();
    if(reached && !Motor_GetFault())MotorSound_Notify(MOTOR_SOUND_TARGET);
    if (Motor_GetFault()) { message(Motor_FaultText(), "CHECK BEFORE RESET"); ui_delay(2000); }
    ui_last_touch = HAL_GetTick();
}

/* Preview is reversible at each level; only the parent menu SAVE writes flash. */
static const char *theme_names[THEME_ROLES] = {"BOXES", "TEXT", "HIGHLIGHTS", "VALUES"};

static void edit_colour(DeviceSettings *draft, ThemeRole role)
{
    DeviceSettings preview = *draft;
    unsigned selected = Settings_ThemeIndex(draft, role);
    bool redraw = true;
    while (1) {
        if (redraw || ui_menu_invalidated) {
            Settings_SetTheme(&preview, role, selected);
            apply_theme(&preview);
            ILI9341_FillScreen(ui_background);
            ILI9341_DrawStringNoDMA(8, 2, theme_names[role], ui_text, ui_background);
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
            redraw = ui_menu_invalidated = false;
        }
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
            if (selected != index) { selected = index; redraw = true; }
    }
}

#define SETTINGS_TOP 34U
#define SETTINGS_PITCH 76U
#define SETTINGS_HEIGHT 64U
#define SETTINGS_UNIT_LEFT 243U
#define SETTINGS_VALUE_RIGHT (SETTINGS_UNIT_LEFT - CHARWIDTH)

/* No printf/float dependency; the full signed count is formatted safely.
   The left-justified diagnostic reports overflow if it exceeds its value area. */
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

static void value_area(uint16_t x,uint16_t y,const char *text,uint16_t colour,unsigned area)
{
    const char *shown=strlen(text)*CHARWIDTH>area?(area<198?"OUT OF RANGE":"COUNT OVERFLOW"):text;
    unsigned width=strlen(shown)*CHARWIDTH;
    /* Paint glyph backgrounds directly and erase only unused tail, never units. */
    ILI9341_DrawStringNoDMA(x,y,shown,colour,ui_background);
    if(width<area)ILI9341_FillRect(x+width,y,area-width,23,ui_background);
}
static void encoder_value_area(uint16_t y,const char *text,uint16_t colour,unsigned area)
{
    value_area(110,y,text,colour,area);
}
static void encoder_value(uint16_t y,const char *text,uint16_t colour)
{
    encoder_value_area(y,text,colour,198);
}

enum { TEST_NONE = -1, TEST_BACK, TEST_RAISE, TEST_LOWER, TEST_NEXT, TEST_HEIGHT };
typedef struct {
    int candidate, origin, action;
    unsigned stable;
    uint32_t stable_at, release_at;
    bool contact, tap, tap_ready, releasing;
} MotorTestTouch;

static int motor_test_button(uint16_t x, uint16_t y)
{
    if (y >= 130 && y < 188) {
        if (x >= 4 && x < 154) return TEST_LOWER;
        if (x >= 166 && x < 316) return TEST_RAISE;
    }
    if (y >= 194 && y < 240) {
        if (x >= 4 && x < 104) return TEST_BACK;
        if (teaching_view && x>=110 && x<210) return TEST_NEXT;
        if (teaching_view && x>=216 && x<316) return TEST_HEIGHT;
    }
    return TEST_NONE;
}

/* Every renewal follows a fresh coordinate reading, including between LCD
   regions. Never renew a motion command from a cached touch while rendering. */
static void motor_test_poll(MotorTestTouch *touch)
{
    Motor_Service();
    height_checkpoint_poll();
    if (touch->action != TEST_NONE) { Motor_UserStop(); return; }
    uint16_t x, y;
    bool valid = Touch_GetPoint(&x, &y);
    uint32_t now = HAL_GetTick();
    int hit = valid ? motor_test_button(x, y) : TEST_NONE;
    bool movement = hit == TEST_RAISE || hit == TEST_LOWER;
    if (!valid || !movement || hit != touch->candidate) Motor_UserStop();
    if (valid) {
        if (!touch->contact) {
            touch->contact = true; touch->origin = hit; touch->tap_ready = false;
            touch->tap = hit == TEST_BACK || hit == TEST_NEXT || hit == TEST_HEIGHT;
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
                                  hit == TEST_RAISE ? ui_settings.raise_pct : ui_settings.lower_pct, true)) {
            uint16_t fresh_x, fresh_y;
            if (Touch_GetPoint(&fresh_x, &fresh_y) && motor_test_button(fresh_x, fresh_y) == hit)
                Motor_Request(hit == TEST_RAISE ? MOTOR_RAISE : MOTOR_LOWER,
                              hit == TEST_RAISE ? ui_settings.raise_pct : ui_settings.lower_pct);
            else Motor_UserStop();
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
    } else if (motor->state == MOTOR_STOPPING) {
        char duty[SETTINGS_TEXT_CAPACITY];Settings_Format(SET_RAISE,motor->duty_percent,duty);
        strcpy(text,"PWM STOPPING ");strcat(text,duty);strcat(text,"%");
    } else if (motor->state == MOTOR_RAISING || motor->state == MOTOR_LOWERING) {
        char duty[SETTINGS_TEXT_CAPACITY]; Settings_Format(SET_RAISE, motor->duty_percent, duty);
        strcpy(text, motor->state == MOTOR_RAISING ? "PWM RAISE " : "PWM LOWER ");
        strcat(text, duty); strcat(text, "%");
    } else strcpy(text, "PWM OFF 0%");
    strcat(text, ui_settings.timed.mode ? " EST" : encoder->fault ? " ENC FAULT" : encoder->direction > 0 ? " ENC POS" :
                 encoder->direction < 0 ? " ENC NEG" : " ENC IDLE");
}

/* Combined motor/encoder diagnostic. With no held jog it also supports passive
   external encoder observation; both former menu entries used this same mode. */
static void motor_test(void)
{
    ui_stop_motion();
    Motor_TestMode(true);
    bool old_idle=ui_idle_enabled;ui_idle_enabled=false;
    ILI9341_FillScreen(ui_background);
    ILI9341_DrawStringNoDMA(8,2,"MOTOR TEST",ui_text,ui_background);
    ILI9341_DrawStringNoDMA(14,28,"COUNT",ui_text,ui_background);
    ILI9341_DrawStringNoDMA(14,53,"CURRENT",ui_text,ui_background);
    ILI9341_DrawStringNoDMA(14,78,"HEIGHT",ui_text,ui_background);
    text_button(166,130,150,58,"RAISE",ui_box);
    text_button(4,130,150,58,"LOWER",ui_box);
    text_button(4,194,100,46,"BACK",ui_box);
    ILI9341_DrawStringNoDMA(130,205,"ENC/HEIGHT OFF",ui_highlight,ui_background);
    char old_count[24]="",old_current[24]="",old_height[24]="";
    char old_inputs[24]="",old_status[48]="";
    int old_raise=-1,old_lower=-1;
    MotorTestTouch touch={.candidate=TEST_NONE,.origin=TEST_NONE,.action=TEST_NONE};
    uint32_t refreshed_at=HAL_GetTick()-100U;
    while(1) {
        motor_test_poll(&touch);
        if(touch.action==TEST_BACK) {
            ui_stop_motion();Motor_TestMode(false);ui_idle_enabled=old_idle;ui_last_touch=HAL_GetTick();return;
        }
        if((uint32_t)(HAL_GetTick()-refreshed_at)<100U){ui_delay(10);continue;}
        refreshed_at=HAL_GetTick();
        EncoderSnapshot encoder;Encoder_Read(&encoder);
        char count[24],current[24],height_text[24],inputs[]="A:0 B:0  X4";
        format_signed(encoder.counts,count);
        MotorCurrent measured;Motor_ReadCurrent(&measured);
        uint16_t current_colour=ui_value;
        if(measured.startup_clipped && measured.state!=MOTOR_CURRENT_VALID) {strcpy(current,"STARTUP CLIPPED");current_colour=ui_value;}
        else if(measured.state==MOTOR_CURRENT_VALID) {
            Settings_Format(SET_ENCODER_SCALE,(measured.milliamps+5U)/10U,current);strcat(current," A");if(measured.startup_clipped)strcat(current," *");
        } else if(measured.state==MOTOR_CURRENT_OFF)strcpy(current,"OFF");
        else {strcpy(current,measured.state==MOTOR_CURRENT_CLIPPED?"CS LIMIT":"NO DATA");current_colour=RED;}
        motor_test_poll(&touch);
        int32_t height;bool known=Motor_GetHeight(&height);
        if(known) {
            char number[SETTINGS_TEXT_CAPACITY];
            uint32_t magnitude=height<0?(uint32_t)-(int64_t)height:(uint32_t)height;
            Settings_Format(SET_ENCODER_SCALE,magnitude,number);
            strcpy(height_text,height<0?"-":"");strcat(height_text,number);strcat(height_text," cm");
        } else strcpy(height_text,"SET HEIGHT");
        inputs[2]=(encoder.ab&1)?'1':'0';inputs[6]=(encoder.ab&2)?'1':'0';
        if(strcmp(count,old_count)){encoder_value(28,count,ui_value);strcpy(old_count,count);}
        motor_test_poll(&touch);
        if(strcmp(current,old_current)){encoder_value(53,current,current_colour);strcpy(old_current,current);}
        motor_test_poll(&touch);
        if(strcmp(height_text,old_height)) {
            encoder_value(78,height_text,known?ui_value:RED);strcpy(old_height,height_text);
        }
        motor_test_poll(&touch);
        if(strcmp(inputs,old_inputs)) {
            ILI9341_FillRect(187,2,121,23,ui_background);
            ILI9341_DrawStringNoDMA(187,2,inputs,ui_text,ui_background);strcpy(old_inputs,inputs);
        }
        motor_test_poll(&touch);
        MotorStatus motor;Motor_ReadStatus(&motor);char status[48];
        motor_test_status(&motor,&encoder,status);
        if(strcmp(status,old_status)) {
            ILI9341_FillRect(8,103,304,23,ui_background);
            motor_test_poll(&touch);
            ILI9341_DrawStringNoDMA(14,103,"PWM",ui_text,ui_background);
            motor_test_poll(&touch);
            const char *detail = !strncmp(status,"PWM ",4) ? status+4 : status;
            ILI9341_DrawStringNoDMA(58,103,detail,encoder.fault||motor.fault?RED:ui_value,ui_background);
            strcpy(old_status,status);
        }
        motor_test_poll(&touch);
        bool raising=touch.candidate==TEST_RAISE&&touch.stable>=3;
        bool lowering=touch.candidate==TEST_LOWER&&touch.stable>=3;
        if((int)raising!=old_raise) {
            text_button(166,130,150,58,"RAISE",raising?ui_highlight:ui_box);old_raise=raising;
        }
        motor_test_poll(&touch);
        if((int)lowering!=old_lower) {
            text_button(4,130,150,58,"LOWER",lowering?ui_highlight:ui_box);old_lower=lowering;
        }
        motor_test_poll(&touch);ui_delay(10);
    }
}

static void edit_directions(DeviceSettings *draft)
{
    ui_stop_motion();
    DeviceSettings local=*draft;
    bool redraw=true;
    while(1) {
        if(redraw || ui_menu_invalidated) {
            ILI9341_FillScreen(ui_background);
            ILI9341_DrawStringNoDMA(8,2,"DIRECTIONS",ui_text,ui_background);
            const char *labels[]={"MOTOR","ENCODER","LIMIT SWAP","SWITCH TYPE"};
            for(unsigned i=0;i<4;++i) {
                unsigned x=4+(i%2)*162,y=34+(i/2)*76;
                const char *value=i==3?(local.limits_nc?"NC":"NO"):
                    (i==0?local.motor_reversed:i==1?local.encoder_reversed:local.limits_swapped)?"REVERSED":"NORMAL";
                ILI9341_DrawRect(x,y,150,64,1,ui_box);
                ILI9341_DrawStringNoDMA(x+(150-strlen(labels[i])*CHARWIDTH)/2,y+8,labels[i],ui_text,ui_background);
                ILI9341_DrawStringNoDMA(x+(150-strlen(value)*CHARWIDTH)/2,y+33,value,ui_value,ui_background);
            }
            text_button(4,194,100,46,"BACK",ui_box);text_button(216,194,100,46,"OK",ui_box);
            redraw=ui_menu_invalidated=false;
        }
        uint16_t x,y;if(!next_tap(&x,&y))continue;
        if(y>=194&&y<240) {
            if(x>=4&&x<104)return;
            if(x>=216&&x<316){*draft=local;return;}
        }
        if(x<4||y<34)continue;
        unsigned col=(x-4)/162,row=(y-34)/76;
        if(col>=2||row>=2||(x-4)%162>=150||(y-34)%76>=64)continue;
        redraw=true;
        switch(row*2+col){
        case 0:local.motor_reversed^=1;break;
        case 1:local.encoder_reversed^=1;break;
        case 2:local.limits_swapped^=1;break;
        case 3:local.limits_nc^=1;break;
        }
    }
}

/* Menu IDs and actions are presentation-only: persisted settings IDs/layout stay unchanged. */
typedef enum {
    PAGE_ROOT, PAGE_UI, PAGE_PRESETS, PAGE_COLOURS, PAGE_CALIBRATION,
    PAGE_MOTION, PAGE_SPEED, PAGE_DECEL, PAGE_SAVER, PAGE_ENVELOPE,
    PAGE_RAISE_ENV, PAGE_LOWER_ENV, PAGE_RAISE_P3, PAGE_LOWER_P3,
    PAGE_LIMITS, PAGE_OVERRIDES, PAGE_DIAGNOSTICS,
    PAGE_RAISE_P1,PAGE_RAISE_P2,PAGE_LOWER_P1,PAGE_LOWER_P2, PAGE_SOUNDS, PAGE_COUNT
} MenuPage;
typedef enum { ITEM_PAGE, ITEM_FIELD, ITEM_COLOUR, ITEM_THEME, ITEM_SAVER_TYPE,
    ITEM_DIRECTIONS, ITEM_MODE, ITEM_TOUCH, ITEM_HEIGHT, ITEM_MOTOR,
    ITEM_EMPTY, ITEM_SWITCHES, ITEM_TEACH, ITEM_RESULTS, ITEM_RESTORE, ITEM_UNFINISHED, ITEM_SCALE, ITEM_FAULT, ITEM_SOUNDS, ITEM_CLIP } MenuAction;
typedef struct { const char *label; MenuAction action; unsigned value; } MenuItem;
#define LINK(label,page) {label,ITEM_PAGE,page}
#define FIELD(label,field) {label,ITEM_FIELD,field}
#define PLANNED(label) {label,ITEM_UNFINISHED,0}
static const MenuItem root_items[] = {LINK("HEIGHT PRESETS",PAGE_PRESETS),LINK("UI",PAGE_UI),LINK("MOTION CONTROL",PAGE_MOTION),LINK("CALIBRATION",PAGE_CALIBRATION)};
static const MenuItem ui_items[] = {LINK("COLOURS",PAGE_COLOURS),{"THEME",ITEM_THEME,0},LINK("SCREENSAVER",PAGE_SAVER),LINK("SOUNDS",PAGE_SOUNDS)};
static const MenuItem sound_items[] = {{"ON/OFF",ITEM_SOUNDS,0},FIELD("MAX CURRENT",SET_SOUND_CURRENT),FIELD("DUTY",SET_SOUND_DUTY)};
static const MenuItem preset_items[] = {FIELD("M1",SET_M1),FIELD("M2",SET_M2),FIELD("M3",SET_M3)};
static const MenuItem colour_items[] = {{"BOXES",ITEM_COLOUR,THEME_BOXES},{"TEXT",ITEM_COLOUR,THEME_TEXT},{"HIGHLIGHTS",ITEM_COLOUR,THEME_HIGHLIGHT},{"VALUES",ITEM_COLOUR,THEME_VALUES}};
static const MenuItem calibration_items[] = {{"HEIGHT",ITEM_TEACH,0},{"TOUCH SCREEN",ITEM_TOUCH,0},{"RESULTS",ITEM_RESULTS,0},{"",ITEM_EMPTY,0}};
static const MenuItem motion_items[] = {LINK("SPEED PROFILE",PAGE_SPEED),{"DIRECTIONS",ITEM_DIRECTIONS,0},LINK("CURRENT ENVELOPE",PAGE_ENVELOPE),{"MODE",ITEM_MODE,0},LINK("HEIGHT LIMITS",PAGE_LIMITS),FIELD("MAX RUN TIME",SET_MAX_RUN_TIME),LINK("CALIBRATION OVERRIDES",PAGE_OVERRIDES),LINK("DIAGNOSTICS",PAGE_DIAGNOSTICS)};
static const MenuItem speed_items[] = {FIELD("LOWER SPEED",SET_LOWER),FIELD("RAISE SPEED",SET_RAISE),FIELD("RAMP UP TIME",SET_RAMP_UP),LINK("DECELERATION",PAGE_DECEL)};
static const MenuItem decel_items[] = {FIELD("DISTANCE",SET_DECEL_DISTANCE),FIELD("MINIMUM PWM",SET_MIN_PWM)};
static const MenuItem saver_items[] = {{"TYPE",ITEM_SAVER_TYPE,0},FIELD("TIME",SET_SAVER_TIME)};
static const MenuItem envelope_items[] = {LINK("LOWER ENVELOPE",PAGE_LOWER_ENV),LINK("RAISE ENVELOPE",PAGE_RAISE_ENV)};
static const MenuItem raise_env_items[] = {LINK("POINT 1",PAGE_RAISE_P1),LINK("POINT 2",PAGE_RAISE_P2),LINK("POINT 3",PAGE_RAISE_P3)};
static const MenuItem lower_env_items[] = {LINK("POINT 1",PAGE_LOWER_P1),LINK("POINT 2",PAGE_LOWER_P2),LINK("POINT 3",PAGE_LOWER_P3)};
static const MenuItem raise_p3_items[] = {FIELD("STEADY CURRENT",SET_RAISE_CURRENT)};
static const MenuItem lower_p3_items[] = {FIELD("STEADY CURRENT",SET_LOWER_CURRENT)};
static const MenuItem raise_p1_items[]={FIELD("CURRENT",SET_RAISE_I1),FIELD("END TIME",SET_RAISE_T1),{"STARTUP CLIP",ITEM_CLIP,0}};
static const MenuItem raise_p2_items[]={FIELD("CURRENT",SET_RAISE_I2),FIELD("END TIME",SET_RAISE_T2)};
static const MenuItem lower_p1_items[]={FIELD("CURRENT",SET_LOWER_I1),FIELD("END TIME",SET_LOWER_T1),{"STARTUP CLIP",ITEM_CLIP,1}};
static const MenuItem lower_p2_items[]={FIELD("CURRENT",SET_LOWER_I2),FIELD("END TIME",SET_LOWER_T2)};
static const MenuItem limit_items[] = {FIELD("MINIMUM HEIGHT",SET_MIN),FIELD("MAXIMUM HEIGHT",SET_MAX)};
static const MenuItem override_items[] = {{"ENCODER",ITEM_SCALE,0},{"RESTORE CAL",ITEM_RESTORE,0},{"SET CURRENT HEIGHT",ITEM_HEIGHT,0},{"",ITEM_EMPTY,0}};
static const MenuItem diagnostic_items[] = {{"MOTOR TEST",ITEM_MOTOR,0},{"FAULT / RESET",ITEM_FAULT,0},{"LIMIT SWITCHES",ITEM_SWITCHES,0},{"",ITEM_EMPTY,0}};
typedef struct { const char *title; const MenuItem *items; uint8_t count; bool tiles; } MenuDefinition;
#define MENU(title,items,tiles) {title,items,sizeof(items)/sizeof(items[0]),tiles}
static const MenuDefinition menu_definitions[PAGE_COUNT] = {
    MENU("SETTINGS",root_items,true),MENU("UI",ui_items,true),MENU("HEIGHT PRESETS",preset_items,true),
    MENU("COLOURS",colour_items,true),MENU("CALIBRATION",calibration_items,true),
    MENU("MOTION CONTROL",motion_items,true),MENU("SPEED PROFILE",speed_items,true),MENU("DECELERATION",decel_items,true),
    MENU("SCREENSAVER",saver_items,false),MENU("ENVELOPE",envelope_items,true),
    MENU("RAISE ENVELOPE",raise_env_items,true),MENU("LOWER ENVELOPE",lower_env_items,true),
    MENU("RAISE POINT 3",raise_p3_items,false),MENU("LOWER POINT 3",lower_p3_items,false),
    MENU("HEIGHT LIMITS",limit_items,false),MENU("CALIBRATION OVERRIDES",override_items,true),
    MENU("DIAGNOSTICS",diagnostic_items,true),
    MENU("RAISE POINT 1",raise_p1_items,true),MENU("RAISE POINT 2",raise_p2_items,true),
    MENU("LOWER POINT 1",lower_p1_items,true),MENU("LOWER POINT 2",lower_p2_items,true),
    MENU("SOUNDS",sound_items,true)
};
#undef MENU
#undef LINK
#undef FIELD
#undef PLANNED

static bool settings_dirty(const DeviceSettings *draft)
{
    DeviceSettings copy = *draft;
    /* Checkpoints may change independently of a user editing configuration. */
    copy.saved_height_centi_cm = ui_settings.saved_height_centi_cm;
    copy.height_saved = ui_settings.height_saved; copy.height_dirty = ui_settings.height_dirty;
    copy.timed.uncertain=ui_settings.timed.uncertain;
    return memcmp(&copy, &ui_settings, sizeof(copy)) != 0;
}

static void menu_header(const char *title, unsigned page, unsigned pages, bool dirty)
{
    ILI9341_DrawStringNoDMA(8, 2, title, ui_text, ui_background);
    char mark[8] = "";
    if (pages > 1) { mark[0] = '1' + page; mark[1] = '/'; mark[2] = '0' + pages; mark[3] = '\0'; }
    if (dirty) strcat(mark, pages > 1 ? " *" : "*");
    if (mark[0]) ILI9341_DrawStringNoDMA(316 - strlen(mark) * CHARWIDTH, 2, mark, ui_text, ui_background);
}

/* Split long tile labels instead of centring unsigned, off-screen coordinates. */
static void tile_label(unsigned x, unsigned y, const char *label, const char *detail)
{
    char first[14], second[24] = "";
    unsigned length = strlen(label), split = length;
    if (length > 13) {
        split = 13; while (split && label[split] != ' ') --split;
        if (!split) split = 13;
        strncpy(second, label + split + (label[split] == ' '), sizeof(second)-1);
    }
    memcpy(first, label, split); first[split] = '\0';
    if (detail && !second[0]) strcpy(second, detail);
    unsigned top = y + (64 - (second[0] ? 2 * CHARHEIGHT + 2 : CHARHEIGHT)) / 2;
    ILI9341_DrawStringNoDMA(x + (150 - strlen(first) * CHARWIDTH) / 2, top, first, ui_text, ui_background);
    if (second[0]) ILI9341_DrawStringNoDMA(x + (150 - strlen(second) * CHARWIDTH) / 2, top + CHARHEIGHT + 2, second,
                                        detail && !strcmp(second,detail) ? ui_value : ui_text, ui_background);
}

static void draw_layered_menu(MenuPage id, unsigned page, const DeviceSettings *draft, const char *error)
{
    const MenuDefinition *menu = &menu_definitions[id];
    unsigned per_page = menu->tiles ? 4 : 2, pages = (menu->count + per_page - 1) / per_page;
    ILI9341_FillScreen(ui_background);
    menu_header(menu->title, page, pages, settings_dirty(draft));
    for (unsigned slot = 0, index = page * per_page; slot < per_page && index < menu->count; ++slot, ++index) {
        const MenuItem *item = &menu->items[index];
        if(item->action==ITEM_EMPTY)continue;
        unsigned x = menu->tiles ? 4 + (slot % 2) * 162 : 4;
        unsigned y = 34 + (menu->tiles ? slot / 2 : slot) * 76;
        ILI9341_DrawRect(x, y, menu->tiles ? 150 : 312, 64, 1, ui_box);
        char value[SETTINGS_TEXT_CAPACITY + 8] = "";
        const char *unit = "";
        if (item->action == ITEM_FIELD) {
            SettingField field = (SettingField)item->value;
            Settings_Format(field, Settings_Get(draft,field),value);
            unit = field_unit(field);
        }
        if(item->action==ITEM_FIELD&&Settings_EnvelopeUnlimited(item->value)&&!Settings_Get(draft,item->value)){strcpy(value,"UNLIMITED");unit="";}
        if(item->action==ITEM_FIELD&&item->value==SET_SAVER_TIME&&!draft->saver_seconds){strcpy(value,"OFF");unit="";}
        if(item->action==ITEM_FIELD&&item->value==SET_SAVER_TIME&&draft->saver_seconds) {
            strcat(value," s"); unit=""; /* Right-align complete value+unit. */
        }
        if (menu->tiles) {
            if (value[0]) { strcat(value," "); strcat(value,unit); }
            const char *detail=item->action==ITEM_UNFINISHED?"PLANNED":value;
            if(item->action==ITEM_SOUNDS)detail=draft->sound_muted?"OFF":"ON";
            if(item->action==ITEM_CLIP)detail=(draft->startup_clip_flags&(1U<<item->value))?"ALLOW (DEV)":"FAULT";
            if(item->action==ITEM_THEME)detail=draft->light_mode?"LIGHT":"DARK";
            if(item->action==ITEM_MODE)detail=draft->timed.mode?"TIMED (DEV)":"ENCODER";
            if(item->action==ITEM_SCALE)detail=draft->cal_valid&&!draft->scale_manual?"CAL":"MAN";
            if(item->action==ITEM_RESTORE&&!draft->cal_valid)detail="NO CAL";
            tile_label(x,y,item->label,detail);
        } else {
            bool planned=item->action==ITEM_UNFINISHED || (item->action==ITEM_RESTORE && !draft->cal_valid);
            bool grouped=planned;
            unsigned top = y + (64 - (grouped ? 2 * CHARHEIGHT + 2 : CHARHEIGHT)) / 2;
            if(item->action==ITEM_HEIGHT) {
                ILI9341_DrawStringNoDMA(160-18*CHARWIDTH/2,top,"SET CURRENT HEIGHT",ui_text,ui_background);
                continue;
            }
            ILI9341_DrawStringNoDMA(14,top,item->label,ui_text,ui_background);
            const char *detail = planned ? "PLANNED" :
                item->action == ITEM_SAVER_TYPE ? saver_names[draft->saver_type] : value;
            unsigned right = unit[0] || item->action == ITEM_SAVER_TYPE || (item->action==ITEM_FIELD&&item->value==SET_SAVER_TIME) ? SETTINGS_VALUE_RIGHT : 304;
            unsigned detail_y = grouped ? top + CHARHEIGHT + 2 : top;
            if (detail[0]) ILI9341_DrawStringNoDMA(right-strlen(detail)*CHARWIDTH,detail_y,detail,ui_value,ui_background);
            if (unit[0]) ILI9341_DrawStringNoDMA(SETTINGS_UNIT_LEFT,detail_y,unit,
                item->action==ITEM_FIELD&&(item->value==SET_MIN||item->value==SET_MAX)?ui_value:ui_text,ui_background);
        }
    }
    /* Errors use a dedicated stopped modal, never overwrite the page count/title. */
    (void)error;
    text_button(4,194,100,46,id == PAGE_ROOT ? "CANCEL" : "BACK",ui_box);
    if (pages > 1) text_button(110,194,100,46,"NEXT",ui_box);
    text_button(216,194,100,46,"SAVE",ui_box);
}

static bool menu_prompt(const char *title, const char *line, bool proceed, bool prohibited)
{
    ui_stop_motion();
    if(prohibited)MotorSound_Notify(MOTOR_SOUND_INVALID);
    bool stale=!strcmp(title,"POSITION UNCERTAIN");
    unsigned width=stale?150:100,right=stale?166:216;
    bool redraw = true;
    while (1) {
        if (redraw || ui_menu_invalidated) {
            ILI9341_FillScreen(ui_background);
            menu_header(title,0,1,false);
            ILI9341_DrawStringNoDMA(8,70,line,ui_text,ui_background);
            text_button(4,194,width,46,stale?"REFERENCE":"BACK",ui_box);
            if (proceed) text_button(right,194,width,46,stale?"USE SAVED":"PROCEED",ui_box);
            redraw = ui_menu_invalidated = false;
        }
        uint16_t x,y;
        if (!next_tap(&x,&y) || y<194 || y>=240) continue;
        if (x>=4 && x<4+width) return false;
        if (proceed && x>=right && x<right+width) return true;
    }
}

static void menu_notice(const char *title, const char *line)
{
    (void)menu_prompt(title,line,false,false);
}

static bool save_settings_draft(DeviceSettings *draft)
{
    ui_stop_motion();
    draft->saved_height_centi_cm = ui_settings.saved_height_centi_cm;
    draft->height_saved = ui_settings.height_saved; draft->height_dirty = ui_settings.height_dirty;
    draft->timed.uncertain=ui_settings.timed.uncertain;Settings_TimedProfile(draft,false);
    if(draft->timed.status && (draft->motor_reversed!=ui_settings.motor_reversed ||
        draft->limits_swapped!=ui_settings.limits_swapped || draft->limits_nc!=ui_settings.limits_nc))draft->timed.status=2;
    if (draft->timed.mode != ui_settings.timed.mode || draft->counts_per_cm_centi != ui_settings.counts_per_cm_centi ||
        draft->counts_configured != ui_settings.counts_configured || draft->encoder_reversed != ui_settings.encoder_reversed)
        draft->height_saved = draft->height_dirty = 0;
    const char *error = Settings_Error(draft);
    if (error) { (void)menu_prompt("CANNOT SAVE",error,false,true); return false; }
    if (memcmp(draft,&ui_settings,sizeof(*draft))==0) {MotorSound_Notify(MOTOR_SOUND_SAVED);return true;}
    if (!TouchCal_SaveSettings(&ui_calibration,draft)) { menu_notice("FLASH SAVE FAILED","DRAFT KEPT - RETRY SAVE"); return false; }
    ui_settings = *draft;height_uncertain_saved=draft->timed.uncertain;
    Motor_SetReversed(ui_settings.motor_reversed != 0); Encoder_SetReversed(ui_settings.encoder_reversed != 0);
    Motor_Configure(&ui_settings);
    MotorSound_Notify(MOTOR_SOUND_SAVED);
    if(ui_settings.timed.mode && ui_settings.timed.status!=1)menu_notice("TIMED MODE","RECALIBRATE BEFORE M1-M3");
    return true;
}


/* Require an actually stationary endpoint, rather than anchoring a coasting
   motor to the height typed after its release. No PWM or flash while editing. */
static bool teach_still(EncoderSnapshot *point)
{
    ui_stop_motion();
    EncoderSnapshot previous; Encoder_Read(&previous);
    uint32_t start=HAL_GetTick(), quiet=start;
    while ((uint32_t)(HAL_GetTick()-start)<1500U) {
        Motor_Service(); ui_delay(10); Encoder_Read(point);
        if (!point->ready || point->fault || point->epoch!=previous.epoch || Motor_GetFault()) return false;
        if (point->counts!=previous.counts) { quiet=HAL_GetTick(); previous=*point; }
        if ((uint32_t)(HAL_GetTick()-quiet)>=300U) return true;
    }
    return false;
}
static bool teach_same(const EncoderSnapshot *point)
{
    EncoderSnapshot now; Encoder_Read(&now);
    return now.ready && !now.fault && now.epoch==point->epoch && now.counts==point->counts;
}

/* Corrections remain a local calibration draft: never silently clamp presets. */
static void teach_adjust(DeviceSettings *candidate)
{
    static const SettingField fields[]={SET_MIN,SET_MAX,SET_M1,SET_M2,SET_M3};
    unsigned page=0;
    bool redraw=true;
    while (1) {
        if(redraw || ui_menu_invalidated) {
            ILI9341_FillScreen(ui_background); menu_header("CALIBRATION ADJUST",page,3,true);
            for(unsigned slot=0;slot<2 && page*2+slot<5;++slot) {
                SettingField f=fields[page*2+slot]; char number[SETTINGS_TEXT_CAPACITY];
                Settings_Format(f,Settings_Get(candidate,f),number);
                unsigned y=34+slot*76;
                ILI9341_DrawRect(4,y,312,64,1,ui_box);
                ILI9341_DrawStringNoDMA(14,y+20,field_names[f],ui_text,ui_background);
                ILI9341_DrawStringNoDMA(232-strlen(number)*CHARWIDTH,y+20,number,ui_value,ui_background);
                ILI9341_DrawStringNoDMA(243,y+20,"cm",ui_text,ui_background);
            }
            text_button(4,194,100,46,"BACK",ui_box); text_button(110,194,100,46,"NEXT",ui_box);text_button(216,194,100,46,"CONTINUE",ui_box);
            redraw=ui_menu_invalidated=false;
        }
        uint16_t x,y; if(!next_tap(&x,&y))continue;
        if(y>=194 && y<240) {
            if(x>=4 && x<104)return;
            if(x>=216 && x<316){
                const char *error=Settings_Error(candidate);
                if(!error)return;
                menu_notice("CHECK HEIGHT LIMITS",error);redraw=true;
            }
            if(x>=110 && x<210){page=(page+1)%3;redraw=true;}
        } else if(x>=4 && x<316 && y>=34) {
            unsigned slot=(y-34)/76;
            if(slot<2 && (y-34)%76<64 && page*2+slot<5){edit_setting(candidate,fields[page*2+slot]);redraw=true;}
        }
    }
}

static bool calibration_results(const DeviceSettings *draft,bool review)
{
    if(!(draft->timed.mode?draft->timed.status:draft->cal_valid)) { menu_notice("CALIBRATION RESULTS","NO HEIGHT CALIBRATION"); return false; }
    bool redraw=true;
    while(1) {
        if(redraw || ui_menu_invalidated) {
            ILI9341_FillScreen(ui_background); menu_header(review?"REVIEW CALIBRATION":"CALIBRATION RESULTS",0,1,review);
            static const char *labels[]={"LOW:","HIGH:","Scale:","Active:"};
            static const char *timed_labels[]={"LOW:","HIGH:","UP eq:","DN eq:","State:"};
            for(unsigned row=0;row<(draft->timed.mode?5U:4U);++row) {
                unsigned y=draft->timed.mode?28+row*32:38+row*32;
                char value[24];
                if(draft->timed.mode) {
                    const TimedSettings *t=&draft->timed;
                    if(row<2){Settings_Format(SET_MIN,row?t->high_cm:t->low_cm,value);strcat(value," cm");}
                    else if(row<4){format_signed(t->area[row-2]/(row==2?t->raise_pct:t->lower_pct),value);strcat(value," ms");}
                    else strcpy(value,t->status==1?(review?"Ready to save":"Calibrated"):"Recalibrate");
                } else if(row<2) {
                    Settings_Format(SET_MIN,row?draft->cal_high_cm:draft->cal_low_cm,value);
                    strcat(value," cm");
                } else if(row==2) {
                    Settings_Format(SET_ENCODER_SCALE,draft->learned_scale_centi,value);
                    strcat(value," cnt/cm");
                } else strcpy(value,draft->scale_manual?"Manual override":"Calibrated");
                ILI9341_DrawStringNoDMA(8,y,draft->timed.mode?timed_labels[row]:labels[row],ui_text,ui_background);
                ILI9341_DrawStringNoDMA(96,y,value,ui_value,ui_background);
            }
            text_button(4,194,100,46,review?"CANCEL":"BACK",ui_box);
            if(review)text_button(216,194,100,46,"SAVE",ui_box);
            redraw=ui_menu_invalidated=false;
        }
        uint16_t x,y;
        if(!next_tap(&x,&y) || y<194 || y>=240)continue;
        if(x>=4 && x<104)return false;
        if(review && x>=216 && x<316) {
            const char *error=Settings_Error(draft);
            if(!error && !Motor_GetFault())return true;
            menu_notice("CAL NOT SAVED",error?error:Motor_FaultText());return false;
        }
    }
}

/* A measured leg needs continuous held drive. The physical destination, not an
   estimated height, terminates it. Preliminary passes establish decel distance. */
static bool timed_leg(DeviceSettings *candidate, MotorDirection direction,bool measured,bool verify)
{
    ui_stop_motion();Motor_Configure(candidate);
    unsigned bit=direction==MOTOR_LOWER?1:2;
    if(!Motor_BeginTimed(verify,direction==MOTOR_LOWER?candidate->timed.high_cm:candidate->timed.low_cm))return false;
    timed_jog_direction=measured?direction:MOTOR_STOP;
    ILI9341_FillScreen(ui_background);menu_header(verify?"VERIFY PROFILE":"MEASURE TRAVEL",0,1,false);
    ILI9341_DrawStringNoDMA(8,40,direction==MOTOR_LOWER?"HOLD LOWER TO SWITCH":"HOLD RAISE TO SWITCH",ui_text,ui_background);
    ILI9341_DrawStringNoDMA(8,78,"RELEASE ABORTS MEASUREMENT",ui_text,ui_background);
    text_button(4,130,150,58,"LOWER",ui_box);text_button(166,130,150,58,"RAISE",ui_box);
    text_button(4,194,100,46,"CANCEL",ui_box);
    MotorTestTouch touch={.candidate=TEST_NONE,.origin=TEST_NONE,.action=TEST_NONE};
    bool started=false,ok=false;
    while(!Motor_GetFault()) {
        motor_test_poll(&touch);unsigned switches=Motor_Limits();
        if(switches==3 || touch.action==TEST_BACK)break;
        if(Motor_TimedArea())started=true;
        if(switches&bit) {
            ui_stop_motion();uint32_t at=HAL_GetTick();
            while((Motor_Limits()&bit) && (uint32_t)(HAL_GetTick()-at)<30U){Motor_Service();ui_delay(1);}
            ok=(Motor_Limits()&bit) && (!measured || (started && Motor_TimedArea()>=1000));break;
        }
        if(measured && started && Motor_GetState()==MOTOR_STOPPED)break;
        ui_delay(5);
    }
    ui_stop_motion();timed_jog_direction=MOTOR_STOP;
    return ok && !Motor_GetFault();
}
static bool timed_height_input(DeviceSettings *candidate,bool high)
{
    while(!wait_release(10000))Motor_Service(); /* Consume the held endpoint contact. */
    DeviceSettings input=*candidate;input.min_cm=0;input.max_cm=180;
    input.memory_cm[0]=high?candidate->max_cm:candidate->min_cm;
    timed_jog_direction=high?MOTOR_RAISE:MOTOR_LOWER;
    editing_height=true;bool ok=edit_setting(&input,SET_M1);editing_height=false;timed_jog_direction=MOTOR_STOP;
    if(ok){if(high)candidate->timed.high_cm=input.memory_cm[0];else candidate->timed.low_cm=input.memory_cm[0];}
    return ok;
}
static void teach_timed(DeviceSettings *draft)
{
    static const SettingField fields[]={SET_LOWER,SET_RAISE,SET_RAMP_UP,SET_DECEL_DISTANCE,SET_MIN_PWM};
    for(unsigned i=0;i<5;++i)if(!edit_setting(draft,fields[i]))return;
    if(!draft->raise_pct || !draft->lower_pct || (draft->decel_distance_mm && !draft->min_pwm_pct)){
        menu_notice("TIMED PROFILE","SET SPEED / MINIMUM PWM");return;}
    if(!menu_prompt("TIMED PROFILE","SAVE PROFILE TO START",true,false) || !save_settings_draft(draft))return;
    if(!height_store(ui_settings.saved_height_centi_cm,false,false))return;
    DeviceSettings candidate=ui_settings;candidate.timed.status=0;bool installed=false,old_idle=ui_idle_enabled;
    ui_idle_enabled=false;teaching_view=true;
    if(!timed_leg(&candidate,MOTOR_LOWER,false,false) || !timed_height_input(&candidate,false))goto done;
    if(!timed_leg(&candidate,MOTOR_RAISE,true,false))goto done;
    candidate.timed.area[0]=Motor_TimedArea();
    if(!timed_height_input(&candidate,true) || candidate.timed.low_cm>=candidate.timed.high_cm)goto done;
    if(!timed_leg(&candidate,MOTOR_LOWER,true,false))goto done;
    candidate.timed.area[1]=Motor_TimedArea();Settings_TimedProfile(&candidate,true);candidate.timed.status=2;
    /* Preserve operating limits/presets; never silently clamp them to endpoints. */
    while(Settings_Error(&candidate)){
        if(!menu_prompt("CHECK HEIGHT LIMITS","ADJUST LIMITS / PRESETS",true,false))goto done;
        teach_adjust(&candidate);
    }
    for(unsigned d=0;d<2;++d){
        if(!timed_leg(&candidate,d?MOTOR_LOWER:MOTOR_RAISE,true,true))goto done;
        candidate.timed.area[d]=Motor_TimedArea();
    }
    candidate.timed.status=1;candidate.timed.uncertain=0;
    if(!calibration_results(&candidate,true))goto done;
    ui_stop_motion();Motor_EndTeach();candidate.saved_height_centi_cm=candidate.timed.low_cm*100;
    candidate.height_saved=1;candidate.height_dirty=0;
    if(TouchCal_SaveSettings(&ui_calibration,&candidate)){ui_settings=candidate;installed=true;}
 done:
    ui_stop_motion();Motor_EndTeach();Motor_Configure(&ui_settings);
    if(installed)Motor_RestoreHeight(ui_settings.saved_height_centi_cm);
    teaching_view=false;timed_jog_direction=MOTOR_STOP;ui_idle_enabled=old_idle;
    ui_last_touch=HAL_GetTick();*draft=ui_settings;
    if(!installed)menu_notice("TIMED CAL NOT SAVED",Motor_GetFault()?Motor_FaultText():"RETRY FROM LOW SWITCH");
    else MotorSound_Notify(MOTOR_SOUND_SAVED);
}

static void teach_height(DeviceSettings *draft)
{
    if(draft->timed.mode){teach_timed(draft);return;}
    ui_stop_motion();
    if(settings_dirty(draft)) { menu_notice("HEIGHT CALIBRATION","SAVE SETTINGS FIRST"); return; }
    bool intro_redraw=true;
    while(1) {
        if(intro_redraw || ui_menu_invalidated) {
            ILI9341_FillScreen(ui_background); menu_header("HEIGHT CALIBRATION",0,1,false);
            ILI9341_DrawStringNoDMA(8,40,"JOG LIMITS BYPASSED",ui_text,ui_background);
            ILI9341_DrawStringNoDMA(8,75,"CURRENT GUARD ACTIVE",ui_text,ui_background);
            ILI9341_DrawStringNoDMA(8,110,"RELEASE TO STOP",ui_text,ui_background);
            text_button(4,194,100,46,"CANCEL",ui_box);text_button(110,194,100,46,"NEXT",ui_box);
            intro_redraw=ui_menu_invalidated=false;
        }
        uint16_t x,y;if(!next_tap(&x,&y)||y<194||y>=240)continue;
        if(x>=4&&x<104)return;
        if(x>=110&&x<210)break;
    }
    /* Invalidate the old NVM reference before the first possible teaching jog. */
    if(!height_store(ui_settings.saved_height_centi_cm,false,false)) {
        menu_notice("CAL NOT STARTED","HEIGHT SAVE FAILED"); return;
    }
    if(!Motor_BeginTeach()) { menu_notice("CAL NOT STARTED","CHECK FAULT / ADC / ENC"); return; }
    bool old_idle=ui_idle_enabled; ui_idle_enabled=false; teaching_view=true;
    EncoderSnapshot points[2]; unsigned heights[2]={0,0},stage=0;
    bool entered=false,redraw=true,finished=false,installed=false;
    char old_teach_count[24]="",old_teach_height[24]="";
    MotorTestTouch touch={.candidate=TEST_NONE,.origin=TEST_NONE,.action=TEST_NONE};
    uint32_t refreshed=HAL_GetTick()-200U;
    while(!finished) {
        if(Motor_GetFault()) { menu_notice("CAL STOPPED",Motor_FaultText()); break; }
        if(redraw) {
            ui_stop_motion(); ILI9341_FillScreen(ui_background);
            menu_header(stage?"HIGH POSITION":"LOW POSITION",0,1,false);
            ILI9341_DrawStringNoDMA(14,28,"COUNT",ui_text,ui_background);
            ILI9341_DrawStringNoDMA(14,53,"cm",ui_text,ui_background);
            ILI9341_DrawStringNoDMA(14,79,stage?"JOG TO HIGHEST POSITION":"JOG TO LOWEST POSITION",ui_text,ui_background);
            text_button(4,130,150,58,"LOWER",ui_box); text_button(166,130,150,58,"RAISE",ui_box);
            text_button(4,194,100,46,"CANCEL",ui_box); text_button(110,194,100,46,"NEXT",ui_box);
            text_button(216,194,100,46,"HEIGHT",ui_box);
            redraw=false; old_teach_count[0]=old_teach_height[0]=0; refreshed=HAL_GetTick()-200U;
        }
        motor_test_poll(&touch);
        if((uint32_t)(HAL_GetTick()-refreshed)>=200U) {
            EncoderSnapshot e; Encoder_Read(&e); char text[24]; format_signed(e.counts,text);
            if(strcmp(text,old_teach_count)) {encoder_value(28,text,ui_value);strcpy(old_teach_count,text);}
            motor_test_poll(&touch);
            if(entered && !teach_same(&points[stage]))entered=false;
            if(entered)Settings_Format(SET_MIN,heights[stage],text); else strcpy(text,"NOT SET");
            if(strcmp(text,old_teach_height)) {encoder_value(53,text,ui_value);strcpy(old_teach_height,text);}
            refreshed=HAL_GetTick();
        }
        if(touch.action!=TEST_NONE) {
            int action=touch.action; touch=(MotorTestTouch){.candidate=TEST_NONE,.origin=TEST_NONE,.action=TEST_NONE};
            ui_stop_motion();
            if(action==TEST_BACK)break;
            if(action==TEST_HEIGHT) {
                EncoderSnapshot at;
                if(!teach_still(&at))menu_notice("HOLD POSITION","WAIT FOR MOTOR TO STOP");
                else {
                    DeviceSettings input=ui_settings; input.memory_cm[0]=entered?heights[stage]:(stage?180:0);
                    /* Teaching physical endpoints is independent of operating limits. */
                    input.min_cm=0; input.max_cm=180;
                    editing_height=true; bool accepted=edit_setting(&input,SET_M1); editing_height=false;
                    if(accepted && teach_same(&at)) {points[stage]=at;heights[stage]=input.memory_cm[0];entered=true;}
                    else if(accepted)menu_notice("POSITION CHANGED","ENTER HEIGHT AGAIN");
                }
                redraw=true;
            }
            if(action==TEST_NEXT) {
                if(!entered || !teach_same(&points[stage])) {(void)menu_prompt("HEIGHT REQUIRED","ENTER AT REST FIRST",false,true);redraw=true;continue;}
                if(!stage) {stage=1;entered=false;redraw=true;continue;}
                DeviceSettings candidate=ui_settings;
                /* Compare before subtracting so abnormal signed counts cannot overflow. */
                if(points[1].epoch!=points[0].epoch || points[1].counts<=points[0].counts ||
                   (uint64_t)points[1].counts-(uint64_t)points[0].counts>2000000000ULL ||
                   !Settings_Teach(&candidate,heights[0],heights[1],
                       (int64_t)((uint64_t)points[1].counts-(uint64_t)points[0].counts))) {
                    (void)menu_prompt("CAL INVALID","CHECK HEIGHTS / ENC SIGN",false,true);
                    entered=false;stage=0;redraw=true;continue;
                }
                bool review=true,review_redraw=true;
                while(review) {
                    const char *error=Settings_Error(&candidate);
                    if(review_redraw) {
                    ILI9341_FillScreen(ui_background); menu_header("REVIEW CALIBRATION",0,1,true);
                    char number[SETTINGS_TEXT_CAPACITY],line[28],first[SETTINGS_TEXT_CAPACITY],second[SETTINGS_TEXT_CAPACITY];
                    Settings_Format(SET_ENCODER_SCALE,candidate.learned_scale_centi,number);
                    ILI9341_DrawStringNoDMA(8,28,"cnt/cm",ui_text,ui_background);encoder_value(28,number,ui_value);
                    Settings_Format(SET_MIN,heights[0],first);Settings_Format(SET_MAX,heights[1],second);
                    strcpy(line,"LOW ");strcat(line,first);strcat(line,"  HIGH ");strcat(line,second);strcat(line," cm");
                    ILI9341_DrawStringNoDMA(8,55,line,ui_value,ui_background);
                    Settings_Format(SET_MIN,candidate.min_cm,first);Settings_Format(SET_MAX,candidate.max_cm,second);
                    strcpy(line,"LIMITS ");strcat(line,first);strcat(line," - ");strcat(line,second);strcat(line," cm");
                    ILI9341_DrawStringNoDMA(8,82,line,ui_text,ui_background);
                    strcpy(line,"M1 ");Settings_Format(SET_M1,candidate.memory_cm[0],number);strcat(line,number);
                    strcat(line," M2 ");Settings_Format(SET_M2,candidate.memory_cm[1],number);strcat(line,number);
                    strcat(line," M3 ");Settings_Format(SET_M3,candidate.memory_cm[2],number);strcat(line,number);
                    ILI9341_DrawStringNoDMA(8,109,line,ui_value,ui_background);
                    ILI9341_DrawStringNoDMA(8,145,error?error:"LIMITS / PRESETS VALID",error?ui_text:ui_value,ui_background);
                    text_button(4,194,100,46,"CANCEL",ui_box);text_button(110,194,100,46,"ADJUST",ui_box);text_button(216,194,100,46,"SAVE",ui_box);
                    review_redraw=false;
                    }
                    uint16_t x,y;if(!next_tap(&x,&y))continue;
                    if(y<194 || y>=240)continue;
                    if(x>=4 && x<104) {finished=true;break;}
                    if(x>=110 && x<210) {teach_adjust(&candidate);review_redraw=true;continue;}
                    if(x>=216 && x<316) {
                        if(error) {(void)menu_prompt("CANNOT SAVE",error,false,true);review_redraw=true;continue;}
                        if(!teach_same(&points[1]) || Motor_GetFault()) {
                            menu_notice("POSITION CHANGED","RETEACH HIGH POSITION");entered=false;redraw=true;break;
                        }
                        Motor_EndTeach();
                        /* Commit calibration first with an invalid height. A power loss
                           between this and the stopped checkpoint cannot restore stale height. */
                        candidate.saved_height_centi_cm=(int32_t)heights[1]*100;
                        candidate.height_saved=candidate.height_dirty=0;
                        if(!TouchCal_SaveSettings(&ui_calibration,&candidate)) {
                            menu_notice("CAL SAVE FAILED","RESTART CALIBRATION");finished=true;break;
                        }
                        ui_settings=candidate;Motor_Configure(&ui_settings);
                        if(Motor_RestoreHeightAt((int32_t)heights[1]*100,points[1].counts,points[1].epoch)) {
                            int32_t height;
                            if(Motor_GetHeight(&height) && !height_store(height,true,false))
                                menu_notice("HEIGHT SAVE FAILED","CAL SAVED - SET HEIGHT");
                        } else menu_notice("CAL SAVED","SET CURRENT HEIGHT");
                        *draft=ui_settings;installed=true;finished=true;review=false;
                    }
                }
            }
        }
        ui_delay(5);
    }
    /* A successful save just installed a new reference; only cancelled teaching
       invalidates it here. All exits stop outputs and restore normal protection. */
    if(teaching_view) {
        ui_stop_motion();
        if(!installed)Motor_EndTeach();
    }
    *draft=ui_settings; teaching_view=false;ui_idle_enabled=old_idle;ui_last_touch=HAL_GetTick();
    if(installed)MotorSound_Notify(MOTOR_SOUND_SAVED);
}

static void switch_test(void)
{
    ui_stop_motion();bool old_idle=ui_idle_enabled;ui_idle_enabled=false;
    ILI9341_FillScreen(ui_background);menu_header("LIMIT SWITCHES",0,1,false);
    ILI9341_DrawStringNoDMA(8,30,"CONTACT:",ui_text,ui_background);
    ILI9341_DrawStringNoDMA(107,30,ui_settings.limits_nc?"NC / OPEN=STOP":"NO / GND=STOP",ui_value,ui_background);
    ILI9341_DrawStringNoDMA(8,62,"MAPPING:",ui_text,ui_background);
    ILI9341_DrawStringNoDMA(107,62,ui_settings.limits_swapped?"SWAPPED":"NORMAL",ui_value,ui_background);
    ILI9341_DrawStringNoDMA(8,98,"LOWER:",ui_text,ui_background);
    ILI9341_DrawStringNoDMA(8,133,"UPPER:",ui_text,ui_background);
    text_button(4,194,100,46,"BACK",ui_box);
    unsigned old=4;
    while(1) {
        unsigned active=Motor_Limits();
        if(old!=active) {
            value_area(107,98,active&1?"ACTIVE":"CLEAR",ui_value,201);
            value_area(107,133,active&2?"ACTIVE":"CLEAR",ui_value,201);old=active;
        }
        uint16_t x,y;
        if(next_tap_timed(&x,&y,100)&&x>=4&&x<104&&y>=194&&y<240)break;
    }
    ui_idle_enabled=old_idle;ui_last_touch=HAL_GetTick();
}

static void fault_reset_button(bool held)
{
    text_button(4,134,312,56,"RESET - HOLD 3s",held?ui_highlight:ui_box);
}
static void draw_fault_page(bool blocked)
{
    ILI9341_FillScreen(ui_background);menu_header("FAULT / RESET",0,1,false);
    ILI9341_DrawStringNoDMA(8,28,blocked?"RESET BLOCKED":Motor_GetFault()?Motor_FaultText():"NO MOTOR FAULT",ui_text,ui_background);
    MotorFaultDetail detail;Motor_ReadFaultDetail(&detail);
    if(detail.reason) {
        char value[32],number[SETTINGS_TEXT_CAPACITY];
        for(unsigned row=0;row<3;++row) {
            const char *label;
            if(row==0){label=Motor_GetFault()?(detail.sound_note?"Source:":"Stage:"):"Last:";
                if(detail.sound_note){
                    static const char *const events[]={"INVALID","","SAVE","TARGET"};
                    strcpy(value,"SND ");strcat(value,events[detail.sound_event<4?detail.sound_event:0]);strcat(value," N");
                } else strcpy(value,detail.direction==MOTOR_RAISE?"RAISE P":"LOWER P");
                unsigned n=strlen(value);value[n]='0'+(detail.sound_note?detail.sound_note:detail.point);value[n+1]=0;}
            else if(row==1){label="Elapsed:";format_signed(detail.elapsed_ms,value);strcat(value," ms");}
            else {label="I/LIM:";
                if(detail.clipped)strcpy(value,"ADC CLIP");
                else if(!detail.current_valid)strcpy(value,"NO DATA");
                else Settings_Format(SET_ENCODER_SCALE,(detail.milliamps+5)/10,value);
                strcat(value," / ");
                if(!detail.limit_milliamps)strcat(value,"UNLIMITED");
                else {Settings_Format(SET_ENCODER_SCALE,(detail.limit_milliamps+5)/10,number);strcat(value,number);strcat(value," A");}}
            ILI9341_DrawStringNoDMA(8,54+row*26,label,ui_text,ui_background);
            ILI9341_DrawStringNoDMA(row==2?85:107,54+row*26,value,ui_value,ui_background);
        }
    }
    if(Motor_GetFault())fault_reset_button(false);
    text_button(4,194,100,46,"BACK",ui_box);
}

static void fault_menu(void)
{
    ui_stop_motion();bool old_idle=ui_idle_enabled;ui_idle_enabled=false;
    while(!wait_release(10000))ui_stop_motion();
    draw_fault_page(false);
    bool holding=false,contact=false,tap_valid=false;
    uint32_t hold_at=0;unsigned back_samples=0,released=0;int origin=-1;
    while(1) {
        Motor_Service();uint16_t x,y;
        bool valid=Touch_GetPoint(&x,&y),pressed=Touch_IsPressed();
        int hit=valid&&x>=4&&x<104&&y>=194&&y<240?0:
            pressed&&valid&&Motor_GetFault()&&x>=4&&x<316&&y>=134&&y<190?1:-1;
        if(valid) {
            if(!contact){contact=true;origin=hit;tap_valid=hit==0;back_samples=0;}
            if(hit!=origin)tap_valid=false;
            if(hit==0&&tap_valid&&back_samples<3)++back_samples;
            released=0;
        } else if(pressed){contact=true;tap_valid=false;origin=-1;released=0;}
        else if(++released>=4) {
            if(contact&&origin==0&&tap_valid&&back_samples>=3)break;
            contact=tap_valid=false;origin=-1;back_samples=released=0;
        }
        if(hit!=1){if(holding)fault_reset_button(false);holding=false;}
        else if(!holding){holding=true;hold_at=HAL_GetTick();fault_reset_button(true);}
        else if((uint32_t)(HAL_GetTick()-hold_at)>=3000U) {
            bool reset=Motor_ResetFault();
            /* Use exactly the home reset health gates; hide immediately on
               success, then consume every remaining part of this contact. */
            draw_fault_page(!reset);
            while(!wait_release(10000))ui_stop_motion();
            holding=contact=tap_valid=false;origin=-1;back_samples=released=0;
        }
        ui_delay(10);
    }
    ui_stop_motion();ui_idle_enabled=old_idle;ui_last_touch=HAL_GetTick();
}

static void settings_menu(void)
{
    ui_stop_motion();
    DeviceSettings draft = ui_settings;
    MenuPage stack[6] = {PAGE_ROOT}; unsigned pages[6] = {0}, depth=0;
    bool redraw=true;
    while (1) {
        MenuPage id=stack[depth]; const MenuDefinition *menu=&menu_definitions[id];
        unsigned per_page=menu->tiles?4:2, count=(menu->count+per_page-1)/per_page;
        if (redraw || ui_menu_invalidated) {
            apply_theme(&draft); draw_layered_menu(id,pages[depth],&draft,NULL);
            redraw=ui_menu_invalidated=false;
        }
        uint16_t x,y; if (!next_tap(&x,&y)) continue;
        if (y>=194 && y<240) {
            if (x>=4 && x<104) { if (!depth) { apply_theme(&ui_settings); return; } --depth; redraw=true; continue; }
            if (x>=110 && x<210 && count>1) { pages[depth]=(pages[depth]+1)%count; redraw=true; continue; }
            if (x>=216 && x<316) { if (save_settings_draft(&draft)) return; redraw=true; }
            continue;
        }
        unsigned slot;
        if (menu->tiles) {
            if (x<4 || y<34) continue;
            unsigned col=(x-4)/162,row=(y-34)/76;
            if (col>=2 || row>=2 || (x-4)%162>=150 || (y-34)%76>=64) continue;
            slot=row*2+col;
        } else {
            if (x<4 || x>=316 || y<34) continue;
            slot=(y-34)/76; if (slot>=2 || (y-34)%76>=64) continue;
        }
        unsigned index=pages[depth]*per_page+slot; if (index>=menu->count) continue;
        const MenuItem *item=&menu->items[index];
        if(item->action==ITEM_EMPTY)continue;
        redraw=true;
        switch (item->action) {
        case ITEM_EMPTY: break;
        case ITEM_PAGE: if (depth+1<sizeof(stack)/sizeof(stack[0])) { stack[++depth]=(MenuPage)item->value; pages[depth]=0; } break;
        case ITEM_FIELD: edit_setting(&draft,(SettingField)item->value); break;
        case ITEM_COLOUR: edit_colour(&draft,(ThemeRole)item->value); break;
        case ITEM_CLIP:
                if(!(draft.startup_clip_flags&(1U<<item->value)) &&
                   !menu_prompt("DEVELOPMENT OPTION","ADC OVERVOLTAGE UNSAFE",true,false))break;
                draft.startup_clip_flags^=1U<<item->value;break;
        case ITEM_THEME: draft.light_mode^=1; break;
        case ITEM_SAVER_TYPE: draft.saver_type=(draft.saver_type+1)%SETTINGS_SAVER_TYPES; break;
        case ITEM_DIRECTIONS: edit_directions(&draft); break;
        case ITEM_MODE: draft.timed.mode^=1; break;
        case ITEM_TOUCH:
            ui_idle_enabled=false; calibrate_touch(); ui_idle_enabled=true; ui_last_touch=HAL_GetTick(); break;
        case ITEM_HEIGHT: set_current_height(); break;
        case ITEM_TEACH: teach_height(&draft); break;
        case ITEM_RESULTS: (void)calibration_results(&draft,false); break;
        case ITEM_RESTORE:
            if(draft.timed.mode){menu_notice("TIMED MODE","RECALIBRATE PROFILE");break;}
            if (!draft.cal_valid) menu_notice("RESTORE CAL","NO HEIGHT CALIBRATION");
            else {menu_notice("RESTORE CAL","SAVE WILL CLEAR HEIGHT"); Settings_RestoreScale(&draft);}
            break;
        case ITEM_MOTOR: motor_test(); break;
        case ITEM_SWITCHES: switch_test(); break;
        case ITEM_SCALE:
            if(draft.timed.mode){menu_notice("ENCODER ONLY","USE TIMED CALIBRATION");break;}
            if(menu_prompt("MANUAL ENCODER SCALE","EDIT WILL CLEAR HEIGHT",true,false))
                edit_setting(&draft,SET_ENCODER_SCALE);
            break;
        case ITEM_FAULT: fault_menu(); break;
        case ITEM_SOUNDS: draft.sound_muted^=1; break;
        default: menu_notice(item->label,"NOT IMPLEMENTED"); break;
        }
    }
}

void hmi_main(void)
{
    usb_home=false;
    height_store_failed = height_observed = height_drawn = false;
    ui_menu_invalidated = limit_sound_pending = limit_sound_releasing = false;timed_jog_direction=MOTOR_STOP;
    height_attempt_at = HAL_GetTick() - 1000U;
    ui_stop_motion();
    ui_idle_enabled = false;
    ILI9341_Init();
    Motor_CurrentInit();
    Touch_Init();
    TouchCalibration cal;
    bool ready = TouchCal_Load(&cal);
    if (ready) { Touch_SetCalibration(&cal); ui_calibration = cal; }
    TouchCal_LoadSettings(&ui_settings);height_uncertain_saved=ui_settings.timed.uncertain;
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
            ui_delay(10);
        if (Touch_IsPressed()) ready = false;
    }
    while (!ready) ready = calibrate_touch();
    if(Watchdog_WasReset())menu_notice("WATCHDOG RESET","CHECK BEFORE MOVING");
    if(ui_settings.timed.mode && ui_settings.height_saved && ui_settings.height_dirty) {
        char line[28],number[SETTINGS_TEXT_CAPACITY];
        int32_t saved=ui_settings.saved_height_centi_cm;
        Settings_Format(SET_ENCODER_SCALE,saved<0?-saved:saved,number);
        strcpy(line,saved<0?"-":"");strcat(line,number);strcat(line," cm / USE SAVED?");
        if(menu_prompt("POSITION UNCERTAIN",line,true,false)) {
            ui_settings.timed.uncertain=1;
            if(Motor_RestoreHeight(ui_settings.saved_height_centi_cm))height_store(ui_settings.saved_height_centi_cm,true,false);
        }
    }
    MotorSound_Init(height_prepare_motion);
    draw_ready_screen();
    ui_last_touch = HAL_GetTick();
    ui_idle_enabled = true;

    bool usb_shown=false;
    int highlighted = -1, candidate = -1;
    unsigned stable = 0, released = 0;
    int tap_origin = -1, tap_action = -1;
    bool contact_active = false, tap_cancelled = false;
    bool motor_fault_shown = false, reset_holding = false;
    uint32_t reset_at = 0;
    uint32_t height_at = HAL_GetTick();
    while (1) {
        Motor_Service();
        usb_home=false;
        if (idle_poll()) {
            ui_stop_motion();
            highlighted = candidate = -1; stable = released = 0;
            draw_ready_screen();
            motor_fault_shown = false;
            continue;
        }
        usb_home=!contact_active && !Touch_IsPressed();
        DeskUSB_Poll(usb_home,Touch_IsPressed(),&ui_settings,usb_prepare);
        bool remote=DeskUSB_Active();
        if(remote!=usb_shown){
            if(!remote && Touch_IsPressed()){usb_home=false;while(!wait_release(10000))ui_stop_motion();}
            /* Home is already visible. A full repaint blocks foreground USB
               for >131ms at 9.375MHz, after ACQUIRE has already replied. */
            ILI9341_FillRect(8,106,220,44,ui_background);
            ui_delay(0); /* Service a follow-up request between small LCD patches. */
            draw_home_status(remote ? "USB" : "");
            usb_shown=remote;motor_fault_shown=false;
            if(!remote)height_drawn=false;
            if(remote){
                ILI9341_DrawStringNoDMA(40,125,"TOUCH TO STOP",ui_text,ui_background);
            }
        }
        if(remote){
            if(Motor_GetFault() && !motor_fault_shown){draw_fault_reset();motor_fault_shown=true;}
            ui_last_touch=HAL_GetTick();
            if((uint32_t)(HAL_GetTick()-height_at)>=200U){draw_height();height_at=HAL_GetTick();}
            ui_delay(10);continue;
        }
        uint16_t x, y;
        bool touching = Touch_GetPoint(&x, &y);
        usb_home=false; /* Local contacts and modal actions own the foreground. */
        int hit = touching ? button_at(x, y) : -1;
        if (hit != 7 || !touching || Motor_GetFault() == MOTOR_FAULT_NONE) reset_holding = false;
        else if (!reset_holding) { reset_at = HAL_GetTick(); reset_holding = true; }
        else if ((uint32_t)(HAL_GetTick()-reset_at) >= 3000U) {
            ui_stop_motion();
            bool reset = Motor_ResetFault();
            /* Hide Reset as soon as acknowledgement succeeds, before release.
               Consume the remaining contact so it cannot command movement. */
            if (reset) draw_ready_screen();
            while (!wait_release(10000)) ui_stop_motion();
            if (!reset) { message("RESET BLOCKED","CHECK SENSORS / FAULT"); ui_delay(1200); }
            highlighted = candidate = -1; stable = released = 0;
            contact_active = tap_cancelled = false; tap_origin = tap_action = -1;
            reset_holding = false; draw_ready_screen(); motor_fault_shown = false;
            continue;
        }
        /* Stop before any potentially blocking drawing. Invalid coordinates,
           leaving a movement button or releasing contact all cancel motion. */
        if ((!touching || (hit != 4 && hit != 5) || hit != candidate) && !MotorSound_Busy()) Motor_UserStop();
        if (touching) {
            if (!contact_active) { contact_active = true; tap_origin = hit; tap_cancelled = false; }
            if (hit != tap_origin) { tap_cancelled = true; tap_action = -1; }
            released = 0;
            stable = hit == candidate ? stable + (stable < 3) : 1;
            candidate = hit;
            if (stable >= 3 && !tap_cancelled) tap_action = hit;
            if (stable >= 3 && (hit == 4 || hit == 5) &&
                height_prepare_manual(hit == 4 ? MOTOR_RAISE : MOTOR_LOWER,
                                      hit == 4 ? ui_settings.raise_pct : ui_settings.lower_pct, false)) {
                uint16_t fresh_x, fresh_y;
                if (Touch_GetPoint(&fresh_x, &fresh_y) && button_at(fresh_x, fresh_y) == hit)
                    Motor_Request(hit == 4 ? MOTOR_RAISE : MOTOR_LOWER,
                                  hit == 4 ? ui_settings.raise_pct : ui_settings.lower_pct);
                else Motor_UserStop();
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
        /* Live cached height updates do not authorize motion: every renewal
           above required fresh touch. The independent lease covers a slow LCD. */
        if ((uint32_t)(HAL_GetTick() - height_at) >= 200U) {
            Motor_Service(); draw_height(); height_at = HAL_GetTick();
            if (!Touch_IsPressed() && !MotorSound_Busy()) Motor_UserStop();
            Motor_Service();
        }
        bool has_fault = Motor_GetFault() != MOTOR_FAULT_NONE || height_store_failed;
        if (has_fault != motor_fault_shown) {
            /* Above the memory buttons, clear of the height and motor buttons. */
            ILI9341_FillRect(8, 106, 220, 44, ui_background);
            ILI9341_FillRect(70,2,160,25,ui_background);
            if (Motor_GetFault()) draw_fault_reset();
            else if (height_store_failed) ILI9341_DrawStringNoDMA(8,130,"HEIGHT SAVE FAILED",RED,ui_background);
            motor_fault_shown = has_fault;
        }
        usb_home=!contact_active && !Touch_IsPressed();
        ui_delay(10);
    }
}


