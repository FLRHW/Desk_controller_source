"""Execute production IWDG setup/service with a register/timer model; no board."""
from pathlib import Path
import subprocess,tempfile
root=Path(__file__).resolve().parents[1]
mock=r'''
#ifndef HOST_MAIN_H
#define HOST_MAIN_H
#include <stdint.h>
#include <stdbool.h>
#include <assert.h>
typedef struct {uint32_t KR,PR,RLR,SR,WINR;} IWDG_TypeDef;
IWDG_TypeDef *watchdog_regs(void);
#define IWDG watchdog_regs()
#define GPIOA 0U
#define GPIOB 1U
#define PWM_Pin (1U<<15)
#define SEL0_Pin (1U<<1)
#define INa_Pin (1U<<5)
#define INb_Pin (1U<<4)
#define LL_AHB2_GRP1_PERIPH_GPIOA 1U
#define LL_AHB2_GRP1_PERIPH_GPIOB 2U
#define LL_GPIO_MODE_OUTPUT 1U
#define LL_DBGMCU_APB1_GRP1_IWDG_STOP 1U
void LL_AHB2_GRP1_EnableClock(uint32_t);
void LL_GPIO_ResetOutputPin(unsigned,uint32_t);
void LL_GPIO_SetPinMode(unsigned,uint32_t,unsigned);
unsigned LL_RCC_IsActiveFlag_IWDGRST(void);
void LL_RCC_ClearResetFlags(void);
void LL_DBGMCU_APB1_GRP1_FreezePeriph(uint32_t);
void LL_DBGMCU_APB1_GRP1_UnFreezePeriph(uint32_t);
#endif
'''
fixture=r'''
#include "main.h"
#include "watchdog.h"
#include <stdio.h>
#include <string.h>
#include <setjmp.h>
static IWDG_TypeDef regs;
static unsigned ms,refreshed,refresh_at,clocks,latch[2],output[2],updates;
static bool started,reset_flag,cleared,freeze,stuck;
static uint32_t keys[8];static unsigned nkeys;
static jmp_buf reset;
static void sync(void){
 if(regs.KR){
  uint32_t key=regs.KR;regs.KR=0;
  if(nkeys<8)keys[nkeys++]=key;
  if(key==0xCCCC)started=true;
  if(key==0xAAAA){assert(started);++refreshed;refresh_at=ms;}
 }
}
IWDG_TypeDef *watchdog_regs(void){
 assert(clocks==3 && !latch[0] && !latch[1]);
 assert(output[0]==(PWM_Pin|SEL0_Pin)&&output[1]==(INa_Pin|INb_Pin));
 sync();
 if(started && stuck){if(++updates>20)longjmp(reset,1);regs.SR=3;}
 else if(started && updates++<3)regs.SR=3;else regs.SR=0;
 return &regs;
}
void LL_AHB2_GRP1_EnableClock(uint32_t c){clocks|=c;}
void LL_GPIO_ResetOutputPin(unsigned p,uint32_t bits){assert(clocks==3);latch[p]&=~bits;}
void LL_GPIO_SetPinMode(unsigned p,uint32_t pin,unsigned mode){assert(mode==1&&!(latch[p]&pin));output[p]|=pin;}
unsigned LL_RCC_IsActiveFlag_IWDGRST(void){assert(!cleared);return reset_flag;}
void LL_RCC_ClearResetFlags(void){cleared=true;reset_flag=false;}
void LL_DBGMCU_APB1_GRP1_FreezePeriph(uint32_t p){freeze=true;}
void LL_DBGMCU_APB1_GRP1_UnFreezePeriph(uint32_t p){freeze=false;}
static void setup(bool watchdog_cause){
 memset(&regs,0,sizeof regs);ms=refreshed=refresh_at=clocks=updates=nkeys=0;
 latch[0]=PWM_Pin|SEL0_Pin;latch[1]=INa_Pin|INb_Pin;output[0]=output[1]=0;
 started=cleared=stuck=false;reset_flag=watchdog_cause;freeze=true;
 Watchdog_Init();sync();
 assert(cleared&&Watchdog_WasReset()==watchdog_cause);
 assert(keys[0]==0xCCCC && keys[1]==0x5555 && keys[2]==0xAAAA);
 assert(regs.PR==3&&regs.RLR==1999&&regs.WINR==4095&&refreshed==1);
#ifdef WATCHDOG_DEBUG_FREEZE
 assert(freeze);
#else
 assert(!freeze);
#endif
}
static bool expired(unsigned lsi){sync();return (uint64_t)(ms-refresh_at)*lsi>=(uint64_t)(regs.RLR+1)*32*1000;}
int main(void){
 setup(true);
 for(ms=1;ms<10000;++ms){Watchdog_Tick();Watchdog_Service();assert(!expired(34000));}
 unsigned count=refreshed;for(unsigned i=0;i<100;++i)Watchdog_Service();sync();assert(refreshed==count);
 /* Foreground hung: safety IRQs keep running, but never refresh IWDG. */
 for(unsigned i=0;i<2200;++i){++ms;Watchdog_Tick();}assert(expired(29500)&&refreshed==count);
 setup(false);
 /* Missing safety tick/interrupts: repeated foreground service cannot feed. */
 for(ms=1;ms<2200;++ms){Watchdog_Service();assert(refreshed==1);}assert(expired(29500));
 setup(true);ms=900;Watchdog_Tick();Watchdog_Service();assert(!expired(34000));
 /* A bounded flash/display pause is tolerated without feeding in that driver. */
 ms+=1100;assert(!expired(34000));Watchdog_Tick();Watchdog_Service();sync();assert(refreshed==3);
 /* Starting before the update wait covers that wait too. */
 regs=(IWDG_TypeDef){0};started=false;updates=refreshed=0;stuck=true;cleared=false;
 if(setjmp(reset)==0){Watchdog_Init();assert(0);}assert(started&&!refreshed);
 puts("PASS: early OFF GPIO order, real IWDG keys/config, reset-cause capture, foreground+safety progress, both hang modes, bounded pauses and stuck startup update");
}
'''
with tempfile.TemporaryDirectory() as d:
 p=Path(d);(p/'main.h').write_text(mock);(p/'test.c').write_text(fixture)
 for flags in ([],['-DDEBUG'],['-DWATCHDOG_DEBUG_FREEZE']):
  subprocess.run(['gcc','-std=gnu11','-O2','-Wall',*flags,'-I'+d,'-I'+str(root/'Core/Inc'),str(p/'test.c'),str(root/'Core/Src/watchdog.c'),'-o',str(p/'test')],check=True)
  subprocess.run([str(p/'test')],check=True)
# Ensure no generated/callback path introduces blind ISR refreshes.
main=(root/'Core/Src/main.c').read_text();irq=(root/'Core/Src/stm32g4xx_it.c').read_text()
assert main.index('Watchdog_Init();')<main.index('  SystemClock_Config();')
assert irq.index('Motor_Tick1ms(HAL_GetTick());')<irq.index('Encoder_Tick1ms(HAL_GetTick());')<irq.index('Watchdog_Tick();')
assert 'Watchdog_Service' not in irq
assert (root/'Debug/Core/Src/subdir.mk').read_text().count('../Core/Src/watchdog.c')==1
assert (root/'Debug/objects.list').read_text().count('./Core/Src/watchdog.o')==1
