 #include "main.h"
#include "hmi.h"
#include "ILI9341_driver.h"
#include "touch.h"
#include "touch_calibration.h"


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

#define UI_GREY    0xBDF7 // light grey 0xBDF7  // mid grey 0x7BEF

static void draw_memory_button(uint16_t x,
                               const char *text)
{
    ILI9341_DrawRect(
        x,
        MEM_Y,
        MEM_W,
        MEM_H,
        3,
        UI_GREY
    );

    ILI9341_DrawStringScale(
        x + 11,
        MEM_Y + 14,
        text,
        2,
        UI_GREY,
        BLACK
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
        UI_GREY
    );*/

    /*
     * Gear teeth
     */
    ILI9341_FillRect(cx - 3, cy - 16, 6, 7, UI_GREY);  // top
    ILI9341_FillRect(cx - 3, cy + 9,  6, 7, UI_GREY);  // bottom

    ILI9341_FillRect(cx - 16, cy - 3, 7, 6, UI_GREY);  // left
    ILI9341_FillRect(cx + 9,  cy - 3, 7, 6, UI_GREY);  // right

    /*
     * Diagonal teeth
     */
    ILI9341_FillRect(cx - 12, cy - 12, 6, 6, UI_GREY);
    ILI9341_FillRect(cx + 6,  cy - 12, 6, 6, UI_GREY);

    ILI9341_FillRect(cx - 12, cy + 6, 6, 6, UI_GREY);
    ILI9341_FillRect(cx + 6,  cy + 6, 6, 6, UI_GREY);

    /*
     * Gear body
     */
    ILI9341_DrawRect(
        cx - 10,
        cy - 10,
        20,
        20,
        4,
        UI_GREY
    );

    /*
     * Centre hole
     */
    ILI9341_FillRect(
        cx - 3,
        cy - 3,
        6,
        6,
        BLACK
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
		UI_GREY
    );

    ILI9341_DrawUpArrow(
        RIGHT_X + (RIGHT_W / 2),
        20,
		UI_GREY
    );

    ILI9341_DrawStringNoDMA(
        RIGHT_X + 13,
        61,
        "LIFT",
		UI_GREY,
        BLACK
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
		UI_GREY
    );

    ILI9341_DrawStringNoDMA(
        RIGHT_X + 7,
        151,
        "LOWER",
		UI_GREY,
        BLACK
    );

    ILI9341_DrawDownArrow(
        RIGHT_X + (RIGHT_W / 2),
        196,
		UI_GREY
    );
}


static void draw_screen(void)
{
    /*
     * Background
     */
    ILI9341_FillScreen(BLACK);


    /*
     * Menu/settings
     */
    draw_menu_icon();


    /*
     * Height readout.
     *
     * Existing 11x23 font enlarged 2x:
     *
     * "90 cm" = 5 chars
     * width  = 5 * 11 * 2 = 110 pixels
     * height = 23 * 2      = 46 pixels
     */
    ILI9341_DrawStringScale(
        53,
        60,
        "90 cm",
        3,
        UI_GREY,
        BLACK
    );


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
    ILI9341_FillScreen(BLACK);
    ILI9341_DrawStringNoDMA(16, 80, line1, WHITE, BLACK);
    ILI9341_DrawStringNoDMA(16, 115, line2, UI_GREY, BLACK);
}

static bool wait_release(uint32_t timeout_ms)
{
    uint32_t start = HAL_GetTick();
    unsigned released = 0;
    while ((uint32_t)(HAL_GetTick() - start) < timeout_ms) {
        released = Touch_IsPressed() ? 0 : released + 1;
        if (released >= 4) return true;
        HAL_Delay(10);
    }
    return false;
}

static bool capture_target(unsigned step, uint16_t tx, uint16_t ty, uint16_t raw[2])
{
    char progress[] = "POINT 1 OF 5";
    progress[6] = (char)('1' + step);
    ILI9341_FillScreen(BLACK);
    ILI9341_DrawStringNoDMA(44, 53, "TOUCH THE CROSS", WHITE, BLACK);
    ILI9341_DrawStringNoDMA(88, 83, progress, UI_GREY, BLACK);
    ILI9341_DrawStringNoDMA(71, 155, "HOLD STILL", UI_GREY, BLACK);
    ILI9341_FillRect(tx - 10, ty - 1, 21, 3, YELLOW);
    ILI9341_FillRect(tx - 1, ty - 10, 3, 21, YELLOW);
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
                ILI9341_FillRect(16, 155, 288, 23, BLACK);
                ILI9341_DrawStringNoDMA(44, 155, "RELEASE TO CONTINUE", GREEN, BLACK);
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

static bool calibrate_touch(void)
{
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
    {RIGHT_X, LIFT_Y, RIGHT_W, RIGHT_H}, {RIGHT_X, LOWER_Y, RIGHT_W, RIGHT_H}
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
    ILI9341_DrawStringNoDMA(10, 130, "HOLD MENU TO CAL", UI_GREY, BLACK);
}

void hmi_main(void)
{
    ILI9341_Init();
    Touch_Init();
    TouchCalibration cal;
    bool ready = TouchCal_Load(&cal);
    if (ready) Touch_SetCalibration(&cal);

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

    int highlighted = -1, candidate = -1;
    unsigned stable = 0;
    uint32_t menu_start = 0;
    while (1) {
        uint16_t x, y;
        int hit = Touch_GetPoint(&x, &y) ? button_at(x, y) : -1;
        stable = hit == candidate ? stable + (stable < 3) : 1;
        candidate = hit;
        if (stable >= 3 && hit != highlighted) {
            highlight_button(highlighted, UI_GREY);
            highlighted = hit;
            highlight_button(highlighted, GREEN);
            menu_start = HAL_GetTick();
        }
        if (highlighted == 0 && hit == 0 &&
            (uint32_t)(HAL_GetTick() - menu_start) >= 2000) {
            /* A failed recalibration keeps the previously installed mapping. */
            calibrate_touch();
            wait_release(10000);
            highlighted = candidate = -1; stable = 0;
            draw_ready_screen();
        }
        /* UI feedback only; no motor movement or memory-position actions. */
        HAL_Delay(10);
    }
}
