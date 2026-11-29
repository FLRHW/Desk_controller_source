"""Run the real motor controller and TIM2/GPIO backend against instrumented LL I/O."""
from pathlib import Path
import subprocess
import tempfile

root = Path(__file__).resolve().parents[1]
mock = r'''
#include <assert.h>
#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>
#include "motor_control.h"
uint8_t MotorIO_Limits(void);
#include "encoder.h"
typedef struct {unsigned id, latch, mode, af, speed, input;} GPIO_TypeDef;
typedef struct {unsigned CCR1,ARR,PSC,CNT,mode,polarity;bool enabled,channel,preload;} TIM_TypeDef;
extern GPIO_TypeDef ga,gb;
extern TIM_TypeDef tim;
extern uint32_t tick,SystemCoreClock;
extern unsigned irq_mask,apb,updates,init_calls;
#define GPIOA (&ga)
#define GPIOB (&gb)
#define TIM2 (&tim)
#define TIM2_IRQn 2
static void NVIC_SetPriority(unsigned n,unsigned p){}
static void NVIC_EnableIRQ(unsigned n){}
static void NVIC_ClearPendingIRQ(unsigned n){}
static void LL_TIM_DisableIT_UPDATE(TIM_TypeDef *t){}
#define PWM_GPIO_Port GPIOA
#define PWM_Pin (1U<<15)
#define SEL0_GPIO_Port GPIOA
#define SEL0_Pin (1U<<1)
#define BOT_filt_Pin (1U<<9)
#define TOP_filt_Pin (1U<<10)

#define limit_levels ga.input
static inline uint32_t LL_GPIO_ReadInputPort(GPIO_TypeDef *p){return p->input;}
#define INa_GPIO_Port GPIOB
#define INa_Pin (1U<<5)
#define INb_GPIO_Port GPIOB
#define INb_Pin (1U<<4)
#define LL_APB1_GRP1_PERIPH_TIM2 1
#define LL_RCC_APB1_DIV_1 0
#define LL_TIM_COUNTERMODE_UP 0
#define LL_TIM_CLOCKSOURCE_INTERNAL 0
#define LL_TIM_CHANNEL_CH1 1
#define LL_TIM_OCMODE_PWM1 6
#define LL_TIM_OCPOLARITY_HIGH 0
#define LL_GPIO_AF_1 1
#define LL_GPIO_MODE_OUTPUT 1
#define LL_GPIO_MODE_ALTERNATE 2
#define LL_GPIO_SPEED_FREQ_MEDIUM 1
static inline unsigned output(void){return ga.mode==2 && tim.enabled && tim.channel && tim.CCR1;}
static inline uint32_t HAL_GetTick(void){return tick;}
static inline uint32_t __get_PRIMASK(void){return irq_mask;}
static inline void __disable_irq(void){irq_mask=1;}
static inline void __set_PRIMASK(uint32_t v){irq_mask=v;}
static inline void LL_APB1_GRP1_EnableClock(unsigned v){++init_calls;}
static inline void LL_APB1_GRP1_ForceReset(unsigned v){tim=(TIM_TypeDef){0};}
static inline void LL_APB1_GRP1_ReleaseReset(unsigned v){}
static inline unsigned LL_RCC_GetAPB1Prescaler(void){return apb;}
static inline void LL_GPIO_ResetOutputPin(GPIO_TypeDef *p,unsigned pins){
    if(p==GPIOB || pins==SEL0_Pin)assert(!output());
    p->latch&=~pins;
}
static inline void LL_GPIO_SetOutputPin(GPIO_TypeDef *p,unsigned pins){
    assert(!output());p->latch|=pins;
    assert((gb.latch&(INa_Pin|INb_Pin))!=(INa_Pin|INb_Pin));
}
static inline void LL_GPIO_SetPinMode(GPIO_TypeDef *p,unsigned pin,unsigned mode){assert(pin==PWM_Pin);if(mode==LL_GPIO_MODE_ALTERNATE)assert(tim.enabled);p->mode=mode;}
static inline void LL_GPIO_SetPinSpeed(GPIO_TypeDef *p,unsigned pin,unsigned speed){p->speed=speed;}
static inline void LL_GPIO_SetAFPin_8_15(GPIO_TypeDef *p,unsigned pin,unsigned af){p->af=af;}
static inline void LL_TIM_DisableCounter(TIM_TypeDef *t){t->enabled=false;}
static inline void LL_TIM_EnableCounter(TIM_TypeDef *t){
    assert(gb.latch&(INa_Pin|INb_Pin));assert(ga.af==1 && t->CCR1<=10000);t->enabled=true;
}
static inline void LL_TIM_SetPrescaler(TIM_TypeDef *t,unsigned v){t->PSC=v;}
static inline void LL_TIM_SetCounterMode(TIM_TypeDef *t,unsigned v){}
static inline void LL_TIM_SetAutoReload(TIM_TypeDef *t,unsigned v){t->ARR=v;}
static inline void LL_TIM_EnableARRPreload(TIM_TypeDef *t){}
static inline void LL_TIM_SetClockSource(TIM_TypeDef *t,unsigned v){}
static inline void LL_TIM_OC_SetMode(TIM_TypeDef *t,unsigned ch,unsigned v){t->mode=v;}
static inline void LL_TIM_OC_SetPolarity(TIM_TypeDef *t,unsigned ch,unsigned v){t->polarity=v;}
static inline void LL_TIM_OC_EnablePreload(TIM_TypeDef *t,unsigned ch){t->preload=true;}
static inline void LL_TIM_OC_SetCompareCH1(TIM_TypeDef *t,unsigned v){t->CCR1=v;}
static inline void LL_TIM_GenerateEvent_UPDATE(TIM_TypeDef *t){++updates;}
static inline void LL_TIM_SetCounter(TIM_TypeDef *t,unsigned v){t->CNT=v;}
static inline void LL_TIM_CC_DisableChannel(TIM_TypeDef *t,unsigned ch){t->channel=false;}
static inline void LL_TIM_CC_EnableChannel(TIM_TypeDef *t,unsigned ch){t->channel=true;}
'''
tests = r'''
void Encoder_Read(EncoderSnapshot *e){*e=(EncoderSnapshot){0};}
bool Encoder_TravelCentiCm(int64_t c,uint32_t s,int32_t *p){return false;}
const char *Settings_Error(const DeviceSettings *s){return 0;}
bool MotorIO_CurrentInit(void){return false;}
bool MotorIO_ReadCurrent(uint16_t *r,bool *c){return false;}

GPIO_TypeDef ga,gb;
TIM_TypeDef tim;
uint32_t tick,SystemCoreClock=150000000;
unsigned irq_mask,apb,updates,init_calls;
static void step(unsigned ms){while(ms--){++tick;Motor_Tick1ms(tick);}}
static void held(MotorDirection dir,unsigned percent,unsigned ms){
    while(ms--){Motor_Request(dir,percent);step(1);}
}
static void off(void){assert(!output() && !ga.latch && !gb.latch);}
int main(void){
    Motor_ReadStatus(NULL);Motor_Tick1ms(0);Motor_Stop();Motor_EmergencyStop();assert(init_calls==0);
    limit_levels=BOT_filt_Pin|TOP_filt_Pin;
    Motor_Init();off();assert(Motor_GetState()==MOTOR_STOPPED && !Motor_GetFault());
    assert(!MotorIO_Limits());limit_levels=TOP_filt_Pin;assert(MotorIO_Limits()==1);
    limit_levels=BOT_filt_Pin;assert(MotorIO_Limits()==2);limit_levels=0;assert(MotorIO_Limits()==3);
    limit_levels=BOT_filt_Pin|TOP_filt_Pin;
    assert(tim.ARR==9999 && tim.PSC==0 && tim.mode==6 && tim.preload);
    assert(SystemCoreClock/(tim.ARR+1)==MOTOR_PWM_HZ);
    Motor_Request(MOTOR_RAISE,50);step(1);
    assert(Motor_GetState()==MOTOR_STARTING && !output() && (gb.latch&INa_Pin));
    step(1);assert(!output());step(1);
    assert(output() && tim.CCR1==5000 && (ga.latch&SEL0_Pin));
    MotorStatus status;Motor_ReadStatus(&status);
    assert(status.state==MOTOR_RAISING && status.command==MOTOR_RAISE && status.direction==MOTOR_RAISE && status.duty_percent==50);
    unsigned old_updates=updates;held(MOTOR_RAISE,25,20);
    assert(output() && tim.CCR1==2500 && updates==old_updates); /* No PWM restart per poll. */
    held(MOTOR_RAISE,100,10);assert(tim.CCR1==10000);
    Motor_Stop();off();assert(Motor_GetState()==MOTOR_STOPPED);
    Motor_ReadStatus(&status);assert(!status.duty_percent && status.command==MOTOR_STOP && status.direction==MOTOR_STOP);
    Motor_Request(MOTOR_LOWER,75);step(1);assert(Motor_GetState()==MOTOR_REVERSING);off();
    Motor_ReadStatus(&status);assert(!status.duty_percent && status.direction==MOTOR_STOP && status.command==MOTOR_LOWER);
    held(MOTOR_LOWER,75,248);off();
    held(MOTOR_LOWER,75,1);assert(Motor_GetState()==MOTOR_STARTING && !output());
    held(MOTOR_LOWER,75,2);assert(output() && tim.CCR1==7500 && !(ga.latch&SEL0_Pin) && (gb.latch&INb_Pin));
    /* Direct reversal also stops first; releasing during the interval cancels it. */
    Motor_Request(MOTOR_RAISE,50);step(1);off();assert(Motor_GetState()==MOTOR_REVERSING);
    Motor_Stop();step(500);off();assert(Motor_GetState()==MOTOR_STOPPED);
    held(MOTOR_RAISE,0,20);off();
    held(MOTOR_RAISE,1,4);assert(output() && tim.CCR1==100);
    /* Foreground stalls: SysTick expires the lease despite a held/stuck touch. */
    step(MOTOR_COMMAND_LEASE_MS);off();assert(Motor_GetFault()==MOTOR_FAULT_TIMEOUT);
    held(MOTOR_RAISE,50,50);off(); /* Cannot restart until a real release. */
    Motor_Release();assert(!Motor_GetFault());held(MOTOR_RAISE,50,4);assert(output());
    Motor_EmergencyStop();off();assert(Motor_GetFault()==MOTOR_FAULT_EMERGENCY);
    Motor_Release();held(MOTOR_LOWER,50,300);off();assert(Motor_GetFault()==MOTOR_FAULT_EMERGENCY);
    /* Reset restarts safely; lock restores an already masked caller. */
    irq_mask=1;Motor_Init();assert(irq_mask==1);irq_mask=0;
    held(MOTOR_RAISE,50,4);Motor_Request(MOTOR_RAISE,101);off();assert(Motor_GetState()==MOTOR_FAULT);
    SystemCoreClock=100000000;Motor_Init();off();assert(Motor_GetFault()==MOTOR_FAULT_CLOCK);
    SystemCoreClock=150000000;apb=1;Motor_Init();off();assert(Motor_GetFault()==MOTOR_FAULT_CLOCK);
    apb=0;tick=UINT32_MAX-10U;Motor_Init();held(MOTOR_RAISE,50,5);assert(output());
    Motor_Stop();held(MOTOR_LOWER,50,249);off();held(MOTOR_LOWER,50,4);assert(output());
    step(50);off();assert(Motor_GetFault()==MOTOR_FAULT_TIMEOUT);
    Motor_Init();held(MOTOR_RAISE,25,15);assert(output() && (gb.latch&INa_Pin));
    Motor_SetReversed(true);off();
    held(MOTOR_RAISE,25,249);off();held(MOTOR_RAISE,25,3);
    assert(output() && (gb.latch&INb_Pin) && !(ga.latch&SEL0_Pin));
    MotorStatus flipped;Motor_ReadStatus(&flipped);assert(flipped.direction==MOTOR_RAISE && flipped.duty_percent==25);
    Motor_SetReversed(false);off();held(MOTOR_LOWER,75,4);
    assert(output() && (gb.latch&INb_Pin) && tim.CCR1==7500);
    Motor_Stop();
    puts("PASS: startup/PWM, duty changes, direction-before-PWM, stop/reversal, lease/fault recovery, clock guards and tick wrap");
}
'''
with tempfile.TemporaryDirectory() as tmp:
    path=Path(tmp)
    (path/'main.h').write_text(mock)
    (path/'test.c').write_text('#include "main.h"\n'+tests)
    (path/'motor_io.c').write_text((root/'Core/Src/motor_io.c').read_text().split('/* ADC1 is owned')[0])
    exe=path/'motor'
    subprocess.run(['gcc','-std=gnu11','-O2','-Wall','-Wextra','-Wno-unused-parameter',
        '-I'+tmp,'-I'+str(root/'Core/Inc'),str(path/'test.c'),
        str(root/'Core/Src/motor_control.c'),str(root/'tests/sound_io_stub.c'),str(path/'motor_io.c'),'-o',str(exe)],check=True)
    subprocess.run([str(exe)],check=True,timeout=10)

