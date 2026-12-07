"""Execute production PWM2 waveform/IRQ backend with instrumented registers."""
from pathlib import Path
import ast,subprocess,tempfile
root=Path(__file__).resolve().parents[1]
mod=ast.parse((root/'tests/test_motor_control.py').read_text())
mock=next(ast.literal_eval(n.value) for n in mod.body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='mock' for t in n.targets))
mock=mock.replace('unsigned id, latch, mode, af, speed, input;','unsigned id, latch, mode, af, speed, input, BSRR;').replace('bool enabled,channel,preload;','bool enabled,channel,preload,update,irq;')
mock=mock.replace('#define LL_TIM_OCMODE_PWM1 6','#define LL_TIM_OCMODE_PWM1 6\n#define LL_TIM_OCMODE_PWM2 7')
mock=mock.replace('return ga.mode==2 && tim.enabled && tim.channel && tim.CCR1;', 'return ga.mode==2 && tim.enabled && tim.channel && (tim.mode==7?tim.CNT>=tim.CCR1:tim.CCR1!=0);')
mock=mock.replace('t->CCR1<=10000','t->CCR1<=t->ARR+1').replace('static void LL_TIM_DisableIT_UPDATE(TIM_TypeDef *t){}','static void LL_TIM_DisableIT_UPDATE(TIM_TypeDef *t){t->irq=false;}')
mock+='''
#include "motor_io.h"
#define ADC1 1U
#define ADC1_2_IRQn 3U
static bool audio_adc;
static void LL_ADC_DisableIT_EOC(unsigned a){}
static void LL_TIM_EnableIT_UPDATE(TIM_TypeDef*t){t->irq=true;}
static bool LL_TIM_IsActiveFlag_UPDATE(TIM_TypeDef*t){return t->update;}
static void LL_TIM_ClearFlag_UPDATE(TIM_TypeDef*t){t->update=false;}
static unsigned LL_TIM_GetCounter(TIM_TypeDef*t){return t->CNT;}
GPIO_TypeDef ga,gb;TIM_TypeDef tim;
uint32_t tick,SystemCoreClock=150000000U;unsigned irq_mask,apb,updates,init_calls;
static unsigned limits;static MotorFault fault;static bool owned=true;
bool MotorSound_Driving(void){return owned;}
MotorFault Motor_GetFault(void){return fault;}
uint8_t Motor_Limits(void){return limits;}
'''
s=(root/'Core/Src/motor_io.c').read_text();body=s.split('/* ADC1 is owned')[0]+s[s.index('bool MotorIO_SoundAvailable'):]
body=body.split('/* At native conversion cadence')[0]
body=body.replace('static void motion_timer_stop(void);','static void motion_timer_stop(void){}')
body='\n'.join(l for l in body.splitlines() if not l.startswith('#include'))
tests=r'''
static void irq(void){gb.BSRR=0;tim.update=true;MotorIO_SoundIRQ();unsigned b=gb.BSRR;gb.latch=(gb.latch&~(b>>16))|(b&65535U);}
int main(void){
 assert(MotorIO_Init());current_adc_ready=true;
 unsigned hz[]={160,110,200,130,1200,1600,900},duties[]={1,4,10,20,50};
 for(unsigned f=0;f<7;++f)for(unsigned d=0;d<5;++d){
  unsigned duration=55,cycles=(hz[f]*duration+999)/1000;
  MotorIO_SoundDirection();MotorIO_SoundStart(hz[f],duration,duties[d]);
  unsigned counts=150000000U/(2*hz[f]);assert(tim.ARR==counts-1&&tim.mode==7&&tim.CCR1==counts-counts*duties[d]/100&&tim.irq);
  assert(gb.latch==INa_Pin&&sound_positive);
  for(unsigned i=0;i<cycles*2-1;++i){tim.CNT=0;irq();assert(MotorIO_SoundResult()==0);assert(gb.latch==(i%2?INa_Pin:INb_Pin));}
  tim.CNT=0;irq();assert(MotorIO_SoundResult()==1&&!tim.enabled&&!tim.channel&&!tim.irq&&!gb.latch);
  MotorIO_SoundRestore();assert(tim.ARR==9999&&tim.mode==6&&!tim.CCR1);
  MotorIO_Direction(MOTOR_LOWER);MotorIO_PWM(75);assert(tim.ARR==9999&&tim.CCR1==7500&&output());MotorIO_Off();
 }
 MotorIO_SoundDirection();MotorIO_SoundStart(110,55,4);tim.CNT=tim.CCR1;irq();assert(MotorIO_SoundResult()==2&&!output());
 for(unsigned why=0;why<3;++why){
  owned=true;fault=0;limits=0;MotorIO_SoundDirection();MotorIO_SoundStart(1600,65,10);
  if(why==0)limits=1;if(why==1)fault=MOTOR_FAULT_CURRENT;if(why==2)owned=false;
  tim.CNT=0;irq();assert(MotorIO_SoundResult()==3&&!output()&&!tim.irq&&!gb.latch);
 }
 owned=true;limits=0;fault=0;MotorIO_SoundDirection();MotorIO_SoundStart(130,180,4);MotorIO_Off();assert(!output()&&!tim.enabled&&!tim.irq&&!gb.latch);
 puts("PASS: tested two-polarity PWM2 shape, exact ceil cycles/blank/duties, restore15kHz, late IRQ/limit/fault/ownership/emergency aborts");
}
'''
with tempfile.TemporaryDirectory() as tmp:
 p=Path(tmp);(p/'wave.c').write_text(mock+body+tests)
 subprocess.run(['gcc','-std=gnu11','-Os','-I'+str(root/'Core/Inc'),str(p/'wave.c'),'-o',str(p/'wave')],check=True)
 subprocess.run([str(p/'wave')],check=True)
