"""Exercise actual encoder extension, travel conversion and TIM4/GPIO backend."""
from pathlib import Path
import subprocess
import tempfile
root=Path(__file__).resolve().parents[1]
mock=r'''
#include <assert.h>
#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>
#include "encoder.h"
typedef struct {uint32_t idr,af[2],mode[2],pull[2];} GPIO_TypeDef;
typedef struct {uint16_t cnt;unsigned arr,psc,clock_div,encoder,channels,filter[2],input[2],polarity[2],prescale[2];bool enabled;} TIM_TypeDef;
extern GPIO_TypeDef gb;
extern TIM_TypeDef tim;
extern uint32_t tick;
extern unsigned mask,init_calls,counter_writes;
#define GPIOB (&gb)
#define TIM4 (&tim)
#define ENCa_filt_Pin (1U<<6)
#define ENCb_filt_Pin (1U<<7)
#define LL_APB1_GRP1_PERIPH_TIM4 4
#define LL_TIM_CLOCKSOURCE_INTERNAL 0
#define LL_TIM_CLOCKDIVISION_DIV1 0
#define LL_TIM_ENCODERMODE_X4_TI12 3
#define LL_TIM_CHANNEL_CH1 1
#define LL_TIM_CHANNEL_CH2 2
#define LL_TIM_ACTIVEINPUT_DIRECTTI 1
#define LL_TIM_ICPSC_DIV1 0
#define LL_TIM_IC_POLARITY_RISING 0
#define LL_TIM_IC_FILTER_FDIV16_N8 12
#define LL_GPIO_AF_2 2
#define LL_GPIO_PULL_NO 0
#define LL_GPIO_MODE_ALTERNATE 2
static inline uint32_t HAL_GetTick(void){return tick;}
static inline uint32_t __get_PRIMASK(void){return mask;}
static inline void __disable_irq(void){mask=1;}
static inline void __set_PRIMASK(unsigned v){mask=v;}
static inline void LL_APB1_GRP1_EnableClock(unsigned v){assert(v==4);++init_calls;}
static inline void LL_APB1_GRP1_ForceReset(unsigned v){tim=(TIM_TypeDef){0};}
static inline void LL_APB1_GRP1_ReleaseReset(unsigned v){}
static inline void LL_TIM_DisableCounter(TIM_TypeDef *t){t->enabled=false;}
static inline void LL_TIM_EnableCounter(TIM_TypeDef *t){assert(t->encoder==3 && t->channels==3);t->enabled=true;}
static inline void LL_TIM_SetClockSource(TIM_TypeDef *t,unsigned v){t->encoder=0;}
static inline void LL_TIM_SetPrescaler(TIM_TypeDef *t,unsigned v){t->psc=v;}
static inline void LL_TIM_SetClockDivision(TIM_TypeDef *t,unsigned v){t->clock_div=v;}
static inline void LL_TIM_SetAutoReload(TIM_TypeDef *t,unsigned v){t->arr=v;}
static inline void LL_TIM_SetEncoderMode(TIM_TypeDef *t,unsigned v){t->encoder=v;}
static inline unsigned channel(unsigned c){assert(c==1 || c==2);return c-1;}
static inline void LL_TIM_IC_SetActiveInput(TIM_TypeDef *t,unsigned c,unsigned v){t->input[channel(c)]=v;}
static inline void LL_TIM_IC_SetPrescaler(TIM_TypeDef *t,unsigned c,unsigned v){t->prescale[channel(c)]=v;}
static inline void LL_TIM_IC_SetPolarity(TIM_TypeDef *t,unsigned c,unsigned v){t->polarity[channel(c)]=v;}
static inline void LL_TIM_IC_SetFilter(TIM_TypeDef *t,unsigned c,unsigned v){t->filter[channel(c)]=v;}
static inline void LL_TIM_SetCounter(TIM_TypeDef *t,unsigned v){++counter_writes;t->cnt=v;}
static inline unsigned LL_TIM_GetCounter(TIM_TypeDef *t){assert(init_calls);return t->cnt;}
static inline void LL_TIM_GenerateEvent_UPDATE(TIM_TypeDef *t){}
static inline void LL_TIM_ClearFlag_UPDATE(TIM_TypeDef *t){}
static inline unsigned pin(unsigned p){assert(p==ENCa_filt_Pin || p==ENCb_filt_Pin);return p==ENCa_filt_Pin?0:1;}
static inline void LL_GPIO_SetAFPin_0_7(GPIO_TypeDef *p,unsigned n,unsigned v){p->af[pin(n)]=v;}
static inline void LL_GPIO_SetPinPull(GPIO_TypeDef *p,unsigned n,unsigned v){p->pull[pin(n)]=v;}
static inline void LL_GPIO_SetPinMode(GPIO_TypeDef *p,unsigned n,unsigned v){assert(v==2);p->mode[pin(n)]=v;}
static inline unsigned LL_GPIO_ReadInputPort(GPIO_TypeDef *p){return p->idr;}
static inline void LL_TIM_CC_EnableChannel(TIM_TypeDef *t,unsigned c){t->channels=c;}
'''
extra=r'''
GPIO_TypeDef gb;
TIM_TypeDef tim;
uint32_t tick;
unsigned mask,init_calls,counter_writes;
static EncoderSnapshot read_snapshot(void){EncoderSnapshot s;Encoder_Read(&s);return s;}
/* Independent ideal quadrature model supplies the timer result. Firmware uses
   TIM4's hardware decoder, not this software lookup on the target. */
static void edge(unsigned ab){
    static const int8_t delta[16]={0,1,-1,0,-1,0,0,1,1,0,0,-1,0,-1,1,0};
    unsigned old=(gb.idr>>6)&3;assert(tim.enabled && tim.encoder==3);
    tim.cnt=(uint16_t)(tim.cnt+delta[old*4+ab]);gb.idr=ab<<6;
}
static void positive(void){edge(1);edge(3);edge(2);edge(0);}
static void negative(void){edge(2);edge(3);edge(1);edge(0);}
static void step(void){++tick;Encoder_Tick1ms(tick);}
int main(void){
    Encoder_Tick1ms(0);Encoder_Read(NULL);assert(!read_snapshot().ready && !init_calls);
    mask=1;Encoder_Init();assert(mask==1);mask=0;
    assert(tim.arr==65535 && tim.psc==0 && tim.encoder==3 && tim.channels==3 && tim.enabled);
    for(unsigned i=0;i<2;++i)assert(gb.af[i]==2 && gb.mode[i]==2 && !gb.pull[i] &&
        tim.filter[i]==12 && tim.input[i]==1 && !tim.polarity[i] && !tim.prescale[i]);
    positive();step();EncoderSnapshot s=read_snapshot();assert(s.ready && s.counts==4 && s.direction==1);
    negative();step();s=read_snapshot();assert(s.counts==0 && s.direction==-1);
    for(unsigned ab=0;ab<4;++ab){gb.idr=ab<<6;assert(read_snapshot().ab==ab);}gb.idr=0;
    Encoder_Zero();unsigned writes=counter_writes;
    for(unsigned i=0;i<100;++i){positive();step();}
    s=read_snapshot();assert(s.counts==400 && s.counts_per_second==4000);
    for(unsigned i=0;i<250;++i)step();
    s=read_snapshot();assert(!s.direction && !s.counts_per_second);
    /* Forward/reverse wrap and a reversal directly at the wrap boundary. */
    tim.cnt=65534;Encoder_Zero();positive();step();assert(read_snapshot().counts==4 && tim.cnt==2);
    tim.cnt=1;Encoder_Zero();negative();step();assert(read_snapshot().counts==-4 && tim.cnt==65533);
    tim.cnt=65535;Encoder_Zero();tim.cnt=0;step();tim.cnt=65535;step();assert(read_snapshot().counts==0);
    assert(counter_writes==writes); /* ZERO never stops/resets hardware counting. */
    Encoder_Zero();tim.cnt=(uint16_t)(tim.cnt+32768U);step();assert(read_snapshot().fault);
    Encoder_Zero();assert(!read_snapshot().fault && read_snapshot().counts==0);
    /* Extend beyond signed 32 bits while the foreground never reads a value. */
    for(unsigned i=0;i<70000;++i){tim.cnt=(uint16_t)(tim.cnt+32760);step();}
    assert(read_snapshot().counts==2293200000LL && !read_snapshot().fault);
    tick=UINT32_MAX-5U;Encoder_Zero();for(unsigned i=0;i<100;++i){positive();step();}
    s=read_snapshot();assert(s.counts==400 && s.counts_per_second==4000 && s.direction==1);
    int32_t cm;
    assert(Encoder_TravelCentiCm(210000,2100000,&cm) && cm==1000);
    assert(Encoder_TravelCentiCm(-210000,2100000,&cm) && cm==-1000);
    assert(Encoder_TravelCentiCm(180000000,100000000,&cm) && cm==18000);
    assert(Encoder_TravelCentiCm(1,10,&cm) && cm==1000);
    assert(!Encoder_TravelCentiCm(1,0,&cm));assert(!Encoder_TravelCentiCm(INT64_MAX,10,&cm));
    assert(!Encoder_TravelCentiCm(INT64_MIN,10,&cm));assert(!Encoder_TravelCentiCm(100000000,10,&cm));
    assert(Encoder_TravelCentiCm(-999999999,10000,&cm) && cm==-999999999);
    Encoder_Init();positive();step();assert(read_snapshot().counts==4);
    positive();Encoder_SetReversed(true);assert(read_snapshot().counts==8);
    positive();step();s=read_snapshot();assert(s.counts==4 && s.direction==-1);
    negative();step();assert(read_snapshot().counts==8 && read_snapshot().direction==1);
    Encoder_SetReversed(false);assert(read_snapshot().counts==8);
    positive();step();assert(read_snapshot().counts==12);
    puts("PASS: TIM4 x4/filter/input configuration, quadrature model, signed wraps, zero/reversal, rate/idle, 64-bit extension, tick wrap and travel arithmetic");
}
'''
with tempfile.TemporaryDirectory() as tmp:
    path=Path(tmp);(path/'main.h').write_text(mock);(path/'test.c').write_text('#include "main.h"\n'+extra)
    exe=path/'encoder'
    subprocess.run(['gcc','-std=gnu11','-Os','-Wall','-Wextra','-Wno-unused-parameter',
        '-I'+tmp,'-I'+str(root/'Core/Inc'),str(path/'test.c'),str(root/'Core/Src/encoder.c'),
        str(root/'Core/Src/encoder_io.c'),'-o',str(exe)],check=True)
    subprocess.run([str(exe)],check=True,timeout=10)

