#include "main.h"
#include "hmi.h"
#include "ILI9341_driver.h"
#include "touch.h"
#include "touch_calibration.h"
#include "device_settings.h"
#include "motor_io.h"
#include <stdio.h>

static const unsigned hz[]={50,65,80,100,130,160,200,250,320,400,500,650,800,900,1200,1600,2200,3000};
enum { TONE_COUNT=18, MELODY_COUNT=4, DUTY_TILE=24, DURATION_TILE=25, STOP_TILE=26 };
typedef struct { uint16_t hz, ms; } Note;
typedef struct { const char *name; const Note *notes; unsigned count; unsigned duty; } Melody;
/* Event-specific original motifs. Initial duty values are bench candidates,
   not validated sound pressure or current limits. Zero Hz is a rest. */
static const Note invalid[]={{160,55},{110,55}};
static const Note fault[]={{200,150},{130,180},{200,150},{130,180}};
static const Note save[]={{1200,55},{1600,65}};
static const Note reached[]={{900,90},{1200,90},{1600,180}};
#define MELODY(n,a,d) {n,a,sizeof(a)/sizeof((a)[0]),d}
static Melody melodies[]={MELODY("INVAL",invalid,4),MELODY("FAULT",fault,4),MELODY("SAVE",save,10),MELODY("TARGET",reached,10)};
typedef enum { PLAY_IDLE, PLAY_ACTIVE, PLAY_DONE, PLAY_TOUCH, PLAY_LIMIT,
    PLAY_LEASE, PLAY_TIMING, PLAY_ADC, PLAY_CLIPPED, PLAY_CURRENT, PLAY_BLOCKED } PlayResult;
static volatile PlayResult play_result;
static volatile uint32_t note_ms, cycles_left;
static unsigned off_clip_count;
static uint16_t ui_background=BLACK,ui_text=WHITE,ui_highlight=GREEN;
static uint32_t ui_last_touch;
static volatile bool running, positive;
static bool drive_active(void) { return running; }
static volatile uint32_t started, lease, bipolar_blank;
#define BIPOLAR_MIN_BLANK_COUNTS 3000U /* 20 us at 150 MHz */
static bool hw_ok, timer_ready;
static unsigned duty=10;
/* Pure-tone duration in tenths of a second; RAM-only, default 1.0 s. */
static unsigned tone_ds=10;
#define TONE_MAX_MS 10000U
static DeviceSettings settings;
static TouchCalibration saved_cal;
static bool have_saved_cal;
static const char *status="READY";
void Beep_Stop(void)
{
    uint32_t key=MotorIO_Lock();
    running=false;
    if(play_result==PLAY_ACTIVE) play_result=PLAY_BLOCKED;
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
/* First stop reason wins, including interrupts during ADC acquisition. */
static void finish(PlayResult why)
{
    uint32_t key=MotorIO_Lock();
    if(play_result==PLAY_ACTIVE) {
        play_result=why;
        Beep_Stop();
    }
    MotorIO_Unlock(key);
}
void Beep_Tick(void)
{
    if(!running) return;
    uint32_t now=HAL_GetTick();
    if(!limits_clear()) finish(PLAY_LIMIT);
    else if((uint32_t)(now-lease)>=50U) finish(PLAY_LEASE);
    /* Independent deadline if timer IRQs fail. Longest period is 20 ms. */
    else if((uint32_t)(now-started)>=note_ms+22U) finish(PLAY_TIMING);
}
void Beep_TimerIRQ(void)
{
    if(!LL_TIM_IsActiveFlag_UPDATE(TIM2)) return;
    LL_TIM_ClearFlag_UPDATE(TIM2);
    uint32_t key=MotorIO_Lock();
    if(!running) { MotorIO_Unlock(key); return; }
    if(!limits_clear()) { finish(PLAY_LIMIT); MotorIO_Unlock(key); return; }
    if(bipolar_blank && LL_TIM_GetCounter(TIM2)>=bipolar_blank) {
        finish(PLAY_TIMING); MotorIO_Unlock(key); return;
    }
    /* End after a negative half-cycle, before commanding the next positive. */
    if(!positive && --cycles_left==0U) {
        finish(PLAY_DONE); MotorIO_Unlock(key); return;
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
/* Called only while stopped. Gaps are cancellable; no flash or drawing
   during any note. The initial 250 ms off guard is retained per selection. */
static PlayResult off_wait(unsigned ms)
{
    uint32_t at=HAL_GetTick();
    do {
        if(Touch_IsPressed()) return PLAY_TOUCH;
        if(!limits_clear()) return PLAY_LIMIT;
        HAL_Delay(1);
    } while((uint32_t)(HAL_GetTick()-at)<ms);
    return PLAY_DONE;
}
static PlayResult play_note(unsigned f,unsigned ms,unsigned drive_duty)
{
    Beep_Stop();
    if(!f) return off_wait(ms);
    if(!hw_ok || !drive_duty || drive_duty>100U || f<50U || f>3000U || !ms || ms>TONE_MAX_MS)
        return PLAY_BLOCKED;
    if(!limits_clear()) return PLAY_LIMIT;
    if(Touch_IsPressed()) return PLAY_TOUCH;
    uint32_t counts=150000000U/(2U*f);
    MotorIO_Direction(MOTOR_RAISE);
    PlayResult wait=off_wait(2);
    if(wait!=PLAY_DONE) { Beep_Stop(); return wait; }
    uint32_t key=MotorIO_Lock();
    if(!limits_clear()) { MotorIO_Unlock(key); Beep_Stop(); return PLAY_LIMIT; }
    LL_TIM_SetAutoReload(TIM2,counts-1U);
    bipolar_blank=0;
    if(drive_duty<100U) {
        bipolar_blank=counts-(counts*drive_duty)/100U;
        if(bipolar_blank<BIPOLAR_MIN_BLANK_COUNTS)
            bipolar_blank=BIPOLAR_MIN_BLANK_COUNTS;
        LL_TIM_OC_SetMode(TIM2,LL_TIM_CHANNEL_CH1,LL_TIM_OCMODE_PWM2);
        LL_TIM_OC_SetCompareCH1(TIM2,bipolar_blank);
    } else {
        LL_TIM_OC_SetMode(TIM2,LL_TIM_CHANNEL_CH1,LL_TIM_OCMODE_PWM1);
        LL_TIM_OC_SetCompareCH1(TIM2,counts);
    }
    LL_TIM_SetCounter(TIM2,0);
    LL_TIM_GenerateEvent_UPDATE(TIM2);
    LL_TIM_ClearFlag_UPDATE(TIM2);
    NVIC_ClearPendingIRQ(TIM2_IRQn);
    positive=true;
    note_ms=ms;
    cycles_left=(f*ms+999U)/1000U; /* Round up to a complete bipolar period. */
    started=lease=HAL_GetTick();
    play_result=PLAY_ACTIVE;
    running=true;
    LL_TIM_EnableIT_UPDATE(TIM2);
    LL_TIM_EnableCounter(TIM2);
    LL_GPIO_SetPinMode(PWM_GPIO_Port,PWM_Pin,LL_GPIO_MODE_ALTERNATE);
    LL_TIM_CC_EnableChannel(TIM2,LL_TIM_CHANNEL_CH1);
    MotorIO_Unlock(key);
    while(running) {
        uint32_t sum=0;
        unsigned n=0;
        PlayResult fault=PLAY_IDLE;
        if(Touch_IsPressed()) fault=PLAY_TOUCH;
        for(unsigned i=0;i<32U && fault==PLAY_IDLE;i++) {
            uint16_t raw; bool active;
            if(!MotorIO_ReadCurrentSample(drive_active,&raw,&active)) {
                fault=PLAY_ADC; break;
            }
            if(active) {
                if(raw>=4090U) { fault=PLAY_CLIPPED; break; }
                sum+=raw; ++n;
            } else if(raw>=4090U) {
                ++off_clip_count;
            }
        }
        /* Keep every active sample, including the final partial block. */
        if(fault==PLAY_IDLE && n && (sum+n/2U)/n>1982U) fault=PLAY_CURRENT;
        if(fault!=PLAY_IDLE) {
            finish(fault);
            return fault; /* Even a fault spanning normal completion aborts. */
        }
        lease=HAL_GetTick();
    }
    PlayResult result=play_result;
    Beep_Stop();
    if(result!=PLAY_DONE) return result;
    /* Observe the first 1 ms or more of the intentional off state,
       including delayed driver diagnostics. No drive can restart here. */
    uint32_t at=HAL_GetTick();
    do {
        if(Touch_IsPressed()) return PLAY_TOUCH;
        if(!limits_clear()) return PLAY_LIMIT;
        uint16_t raw; bool active;
        if(!MotorIO_ReadCurrentSample(drive_active,&raw,&active)) return PLAY_ADC;
        if(active) return PLAY_BLOCKED;
        if(raw>=4090U) ++off_clip_count;
    } while((uint32_t)(HAL_GetTick()-at)<2U);
    return PLAY_DONE;
}

static PlayResult play_sequence(const Note *notes,unsigned count,unsigned drive_duty)
{
    Beep_Stop();
    off_clip_count=0;
    if(!hw_ok || !prepare_height()) return PLAY_BLOCKED;
    PlayResult r=off_wait(250);
    if(r!=PLAY_DONE) return r;
    for(unsigned i=0;i<count;i++) {
        r=play_note(notes[i].hz,notes[i].ms,drive_duty);
        if(r!=PLAY_DONE) return r;
        if(i+1<count) {
            r=off_wait(30);
            if(r!=PLAY_DONE) return r;
        }
    }
    return PLAY_DONE;
}
static const char *result_text(PlayResult r)
{
    switch(r) {
    case PLAY_DONE: return off_clip_count ? "FINISHED / OFF CLIP" : "FINISHED";
    case PLAY_TOUCH: return "TOUCH STOP";
    case PLAY_LIMIT: return "LIMIT STOP";
    case PLAY_LEASE: return "LEASE STOP";
    case PLAY_TIMING: return "TIMING STOP";
    case PLAY_ADC: return "ADC READ FAILED";
    case PLAY_CLIPPED: return "ADC CLIPPED";
    case PLAY_CURRENT: return "3A CURRENT STOP";
    default: return "START BLOCKED";
    }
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
    for(unsigned i=0;i<TONE_COUNT+MELODY_COUNT;i++){
        const char *label=b;
        if(i<TONE_COUNT) snprintf(b,sizeof b,"%u",hz[i]);
        else label=melodies[i-TONE_COUNT].name;
        tile((i%4U)*80U+1U,24U+(i/4U)*28U,78,27,label,
             i<TONE_COUNT ? WHITE : GREEN);
    }
    snprintf(b,sizeof b,"DUTY %u%%",duty);
    tile(1,195,118,40,b,WHITE);
    snprintf(b,sizeof b,"TIME %u.%us",tone_ds/10U,tone_ds%10U);
    tile(120,195,119,40,b,WHITE);
    tile(240,195,79,40,"STOP",RED);
}
static int hit(uint16_t x,uint16_t y)
{
    if(x>=320 || y>=240) return -1;
    if(y>=24 && y<192 && x%80U>0 && x%80U<79 && (y-24U)%28U<27) {
        unsigned slot=(y-24U)/28U*4U+x/80U;
        return slot<TONE_COUNT+MELODY_COUNT?(int)slot:-1;
    }
    if(y>=195 && y<235) {
        if(x>=1 && x<119) return DUTY_TILE;
        if(x>=120 && x<239) return DURATION_TILE;
        if(x>=240 && x<319) return STOP_TILE;
    }
    return -1;
}
static void edit_duty(unsigned *value,const char *heading)
{
    char b[24];
    while(1){
        ILI9341_FillScreen(BLACK);
        snprintf(b,sizeof b,"DUTY %u%%",*value);
        ILI9341_DrawStringNoDMA(10,5,b,WHITE,BLACK);
        ILI9341_DrawStringNoDMA(10,27,heading,WHITE,BLACK);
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
        int d=(int)*value+delta; *value=d<1?1:d>100?100:(unsigned)d;
    }
}
/* Shared entry to separately adjustable, RAM-only pure-tone and melody duties. */
static void duty_menu(void)
{
    Beep_Stop();
    for(;;) {
        char b[24];
        ILI9341_FillScreen(BLACK);
        ILI9341_DrawStringNoDMA(10,5,"SELECT DUTY",WHITE,BLACK);
        snprintf(b,sizeof b,"TONE %u%%",duty);
        tile(5,35,150,42,b,WHITE);
        for(unsigned j=0;j<MELODY_COUNT;j++) {
            snprintf(b,sizeof b,"%s %u%%",melodies[j].name,melodies[j].duty);
            unsigned slot=j+1U;
            tile(5+(slot%2U)*160U,35+(slot/2U)*48U,150,42,b,GREEN);
        }
        tile(5,185,310,45,"DONE",GREEN);
        uint16_t x,y;
        while(!Touch_GetPoint(&x,&y)) HAL_Delay(10);
        if(!wait_release(10000)) continue;
        if(x>=5 && x<315 && y>=185 && y<230) return;
        if(y<35 || y>=179 || (y-35U)%48U>=42U) continue;
        if(!((x>=5 && x<155)||(x>=165 && x<315))) continue;
        unsigned slot=(y-35U)/48U*2U+(x>=165);
        if(slot==0) edit_duty(&duty,"PURE TONE");
        else if(slot<=MELODY_COUNT) edit_duty(&melodies[slot-1].duty,melodies[slot-1].name);
    }
}
/* Separate stopped-only duration editor. Melody timing never uses tone_ds. */
static void duration_menu(void)
{
    char b[24];
    Beep_Stop();
    while(1) {
        ILI9341_FillScreen(BLACK);
        ILI9341_DrawStringNoDMA(10,5,"PURE TONE DURATION",WHITE,BLACK);
        snprintf(b,sizeof b,"%u.%u s (0.1-10.0)",tone_ds/10U,tone_ds%10U);
        ILI9341_DrawStringNoDMA(10,29,b,GREEN,BLACK);
        tile(5,60,150,40,"- 0.1 s",WHITE);
        tile(165,60,150,40,"+ 0.1 s",WHITE);
        tile(5,110,150,40,"- 1.0 s",WHITE);
        tile(165,110,150,40,"+ 1.0 s",WHITE);
        tile(5,170,310,50,"DONE",GREEN);
        uint16_t x,y;
        while(!Touch_GetPoint(&x,&y)) HAL_Delay(10);
        if(!wait_release(10000)) continue;
        if(x>=5 && x<315 && y>=170 && y<220) return;
        int step=0;
        if(y>=60 && y<100) step=1;
        else if(y>=110 && y<150) step=10;
        if(x>=5 && x<155) step=-step;
        else if(!(x>=165 && x<315)) step=0;
        int next=(int)tone_ds+step;
        tone_ds=next<1?1U:next>100?100U:(unsigned)next;
    }
}
void hmi_main(void)
{
    Beep_Stop();
    ILI9341_Init(); Touch_Init();
    bool timer_ok=MotorIO_Init();
    timer_ready=true;
    hw_ok=timer_ok && MotorIO_CurrentInitSingle();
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
        if(i==DUTY_TILE){ duty_menu();status="READY";draw(); }
        else if(i==DURATION_TILE){ duration_menu();status="READY";draw(); }
        else if(i==STOP_TILE){ Beep_Stop();status="STOPPED";draw(); }
        else if(i>=0 && i<TONE_COUNT+MELODY_COUNT){
            char playing[24];
            const Note *notes;
            unsigned count, drive_duty=duty;
            Note single;
            if(i<TONE_COUNT) {
                single=(Note){hz[i],tone_ds*100U};
                notes=&single; count=1;
                snprintf(playing,sizeof playing,"TEST %u HZ",hz[i]);
            } else {
                const Melody *m=&melodies[i-TONE_COUNT];
                notes=m->notes; count=m->count; drive_duty=m->duty;
                snprintf(playing,sizeof playing,"PLAY %s %u%%",m->name,drive_duty);
            }
            status=playing; draw();
            PlayResult result=play_sequence(notes,count,drive_duty);
            Beep_Stop();
            status=result_text(result);
            draw();
            while(!wait_release(10000)) {}
        }
    }
}
