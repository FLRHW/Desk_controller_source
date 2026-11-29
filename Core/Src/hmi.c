#include "main.h"
#include "hmi.h"
#include "ILI9341_driver.h"
#include "touch.h"
#include "touch_calibration.h"
#include "device_settings.h"
#include "motor_io.h"
#include <stdio.h>

static const unsigned hz[24]={50,65,80,100,130,160,200,250,320,400,500,650,800,900,1200,1600,2200,3000,4000,5500,7500,10000,15000,20000};
static uint16_t ui_background=BLACK,ui_text=WHITE,ui_highlight=GREEN;
static uint32_t ui_last_touch;
static volatile bool running, bipolar, positive;
static volatile uint32_t started, lease, bipolar_blank;
#define BIPOLAR_MIN_BLANK_COUNTS 3000U /* 20 us at 150 MHz */
static bool hw_ok, timer_ready;
static unsigned duty=10;
static DeviceSettings settings;
static TouchCalibration saved_cal;
static bool have_saved_cal;
static const char *status="READY";
void Beep_Stop(void)
{
    uint32_t key=MotorIO_Lock();
    running=false;
    if(timer_ready) {
        LL_TIM_DisableIT_UPDATE(TIM2);
        NVIC_ClearPendingIRQ(TIM2_IRQn);
        MotorIO_Off();
    }
    MotorIO_Unlock(key);
}
static bool limits_clear(void)
{
    uint8_t raw=MotorIO_Limits();
    return settings.limits_nc ? raw==3U : raw==0U;
}
void Beep_Tick(void)
{
    if(running && (!limits_clear() || (uint32_t)(HAL_GetTick()-started)>=1000U ||
       (uint32_t)(HAL_GetTick()-lease)>=50U)) Beep_Stop();
}
void Beep_TimerIRQ(void)
{
    if(!LL_TIM_IsActiveFlag_UPDATE(TIM2)) return;
    LL_TIM_ClearFlag_UPDATE(TIM2);
    uint32_t key=MotorIO_Lock();
    if(!running || !bipolar) { MotorIO_Unlock(key); return; }
    if(!limits_clear()) { Beep_Stop(); MotorIO_Unlock(key); return; }
    if(bipolar_blank && LL_TIM_GetCounter(TIM2)>=bipolar_blank) {
        Beep_Stop(); MotorIO_Unlock(key); return;
    }
    positive=!positive;
    GPIOB->BSRR=positive ? (INa_Pin | ((uint32_t)INb_Pin<<16)) :
                           (INb_Pin | ((uint32_t)INa_Pin<<16));
    if(positive) LL_GPIO_SetOutputPin(SEL0_GPIO_Port,SEL0_Pin);
    else LL_GPIO_ResetOutputPin(SEL0_GPIO_Port,SEL0_Pin);
    MotorIO_Unlock(key);
}
static bool prepare_height(void)
{
    if(!settings.height_saved || settings.height_dirty) return true;
    if(!have_saved_cal) return false;
    DeviceSettings next=settings;
    next.height_dirty=true;
    if(!TouchCal_SaveSettings(&saved_cal,&next)) return false;
    settings=next;
    return true;
}
static bool start_tone(unsigned f)
{
    Beep_Stop();
    if(!hw_ok || !limits_clear() || !duty ||
       (bipolar && f>3000U) || !prepare_height()) return false;
    HAL_Delay(250);
    if(!limits_clear()) return false;
    uint32_t counts=150000000U/(bipolar ? 2U*f : f);
    MotorIO_Direction(MOTOR_RAISE);
    HAL_Delay(1); /* driver wake-up before PWM */
    uint32_t key=MotorIO_Lock();
    if(!limits_clear()) { MotorIO_Unlock(key); Beep_Stop(); return false; }
    LL_TIM_SetAutoReload(TIM2,counts-1U);
    /* PWM2 leaves a low interval before each polarity pulse.
       100% preserves the original continuous square wave. */
    bipolar_blank=0;
    if(bipolar && duty<100U) {
        bipolar_blank=counts-(counts*duty)/100U;
        if(bipolar_blank<BIPOLAR_MIN_BLANK_COUNTS)
            bipolar_blank=BIPOLAR_MIN_BLANK_COUNTS;
        LL_TIM_OC_SetMode(TIM2,LL_TIM_CHANNEL_CH1,LL_TIM_OCMODE_PWM2);
        LL_TIM_OC_SetCompareCH1(TIM2,bipolar_blank);
    } else {
        LL_TIM_OC_SetMode(TIM2,LL_TIM_CHANNEL_CH1,LL_TIM_OCMODE_PWM1);
        LL_TIM_OC_SetCompareCH1(TIM2,(counts*duty)/100U);
    }
    LL_TIM_SetCounter(TIM2,0);
    LL_TIM_GenerateEvent_UPDATE(TIM2);
    LL_TIM_ClearFlag_UPDATE(TIM2);
    positive=true;
    started=lease=HAL_GetTick();
    running=true;
    if(bipolar) LL_TIM_EnableIT_UPDATE(TIM2);
    LL_TIM_EnableCounter(TIM2);
    LL_GPIO_SetPinMode(PWM_GPIO_Port,PWM_Pin,LL_GPIO_MODE_ALTERNATE);
    LL_TIM_CC_EnableChannel(TIM2,LL_TIM_CHANNEL_CH1);
    MotorIO_Unlock(key);
    return true;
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

static bool calibrate_touch(void)
{
    Beep_Stop();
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
    Touch_SetCalibration(&cal);
    return true;
}


static void tile(unsigned x,unsigned y,unsigned w,unsigned h,const char *label,uint16_t color)
{
    ILI9341_DrawRect(x,y,w,h,1,color);
    ILI9341_DrawStringNoDMA(x+3,y+(h-23U)/2U,label,color,BLACK);
}
static void draw(void)
{
    char b[24];
    ILI9341_FillScreen(BLACK);
    ILI9341_DrawStringNoDMA(3,0,status,WHITE,BLACK);
    for(unsigned i=0;i<24;i++){
        snprintf(b,sizeof b,"%u",hz[i]);
        tile((i%4U)*80U+1U,24U+(i/4U)*28U,78,27,b,
             bipolar && hz[i]>3000U ? 0x7BEF : WHITE);
    }
    snprintf(b,sizeof b,"DUTY %u%%",duty);
    tile(1,195,118,40,b,WHITE);
    tile(120,195,119,40,bipolar?"BIPOLAR":"UNIPOLAR",WHITE);
    tile(240,195,79,40,"STOP",RED);
}
static int hit(uint16_t x,uint16_t y)
{
    if(x>=320 || y>=240) return -1;
    if(y>=24 && y<192 && x%80U>0 && x%80U<79 && (y-24U)%28U<27)
        return (int)((y-24U)/28U*4U+x/80U);
    if(y>=195 && y<235) return x<120?24:x<240?25:26;
    return -1;
}
static void duty_menu(void)
{
    char b[24];
    while(1){
        ILI9341_FillScreen(BLACK);
        snprintf(b,sizeof b,"DUTY %u%%",duty);
        ILI9341_DrawStringNoDMA(10,5,b,WHITE,BLACK);
        if(bipolar) ILI9341_DrawStringNoDMA(10,27,"EACH POLARITY",WHITE,BLACK);
        tile(5,50,150,40,"- 1%",WHITE);tile(165,50,150,40,"+ 1%",WHITE);
        tile(5,100,150,40,"- 10%",WHITE);tile(165,100,150,40,"+ 10%",WHITE);
        tile(5,160,310,50,"DONE",GREEN);
        uint16_t x,y;
        while(!Touch_GetPoint(&x,&y)) HAL_Delay(10);
        if(!wait_release(10000)) continue;
        if(y>=160 && y<210) return;
        int delta=0;
        if(y>=50 && y<90) delta=x<160?-1:1;
        if(y>=100 && y<140) delta=x<160?-10:10;
        int d=(int)duty+delta; duty=d<1?1:d>100?100:(unsigned)d;
    }
}
void hmi_main(void)
{
    Beep_Stop();
    ILI9341_Init(); Touch_Init();
    bool timer_ok=MotorIO_Init();
    timer_ready=true;
    hw_ok=timer_ok && MotorIO_CurrentInit();
    NVIC_SetPriority(TIM2_IRQn,1); NVIC_EnableIRQ(TIM2_IRQn);
    have_saved_cal=TouchCal_Load(&saved_cal);
    TouchCal_LoadSettings(&settings);
    if(have_saved_cal) Touch_SetCalibration(&saved_cal);
    else while(!calibrate_touch()) {}
    while(!wait_release(10000)) {}
    if(!hw_ok) status="HARDWARE ERROR";
    draw();
    while(1){
        uint16_t x,y;
        if(!Touch_GetPoint(&x,&y)){ HAL_Delay(10);continue; }
        int i=hit(x,y);
        if(!wait_release(10000)) continue;
        if(i==24){ duty_menu();status="READY";draw(); }
        else if(i==25){ bipolar=!bipolar;status=bipolar?"BIPOLAR MAX 3 KHZ":"READY";draw(); }
        else if(i==26){ Beep_Stop();status="STOPPED";draw(); }
        else if(i>=0 && i<24){
            char playing[24];
            snprintf(playing,sizeof playing,"TEST %u HZ",hz[i]);
            status=playing; draw();
            if(!start_tone(hz[i])){ status="START BLOCKED";draw();continue; }
            /* No drawing or flash while energized. Touch anywhere stops.
               Current sensing is averaged and cannot guarantee peak protection. */
            const char *result="STOPPED";
            while(running){
                uint16_t raw;bool clipped;
                if(Touch_IsPressed()) { Beep_Stop(); break; }
                if(!MotorIO_ReadCurrent(&raw,&clipped)) { result="ADC READ FAILED"; Beep_Stop(); break; }
                if(clipped) { result="ADC CLIPPED"; Beep_Stop(); break; }
                if(raw>1982U) { result="3A CURRENT STOP"; Beep_Stop(); break; }
                lease=HAL_GetTick();
            }
            Beep_Stop();
            status=result;
            draw();
            while(!wait_release(10000)) {}
        }
    }
}
