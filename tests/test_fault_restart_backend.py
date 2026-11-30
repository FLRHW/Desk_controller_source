"""Fault/reset/preset retry with production controller AND TIM2/TIM6/ADC backend."""
from pathlib import Path
import ast,re,subprocess,tempfile
root=Path(__file__).resolve().parents[1]
def literal(file,name):
 mod=ast.parse((root/'tests'/file).read_text())
 return next(ast.literal_eval(n.value) for n in mod.body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id==name for t in n.targets))
mock=literal('test_motor_control.py','mock')
mock=mock.replace('bool enabled,channel,preload;','bool enabled,channel,preload,update,irq;').replace('speed, input;','speed, input, BSRR;')
mock=mock.replace('extern TIM_TypeDef tim;','extern TIM_TypeDef tim,tim6;\n#define TIM6 (&tim6)\n#define TIM6_DAC_IRQn 6\n#define LL_APB1_GRP1_PERIPH_TIM6 6')
mock=mock.replace('static void LL_TIM_DisableIT_UPDATE(TIM_TypeDef *t){}','static void LL_TIM_DisableIT_UPDATE(TIM_TypeDef *t){t->irq=false;}')
mock=mock.replace('tim=(TIM_TypeDef){0};','if(v==6)tim6=(TIM_TypeDef){0};else tim=(TIM_TypeDef){0};')
mock=mock.replace('assert(pin==PWM_Pin);if(mode==LL_GPIO_MODE_ALTERNATE)assert(tim.enabled);p->mode=mode;','if(pin==PWM_Pin){if(mode==LL_GPIO_MODE_ALTERNATE)assert(tim.enabled);p->mode=mode;}')
mock=mock.replace('assert(gb.latch&(INa_Pin|INb_Pin));assert(ga.af==1 && t->CCR1<=10000);t->enabled=true;','if(t==TIM2){assert(gb.latch&(INa_Pin|INb_Pin));assert(ga.af==1 && t->CCR1<=t->ARR+1);}t->enabled=true;')
mock=mock.replace('++updates;}','++updates;t->update=true;}')
mock+='\nstatic void LL_TIM_OC_DisablePreload(TIM_TypeDef*t,unsigned c){t->preload=false;}\n'
adc=literal('test_motor_current_adc.py','mock')
struct=adc[adc.index('typedef struct {unsigned clock'):adc.index('static unsigned tick')]
functions=adc[adc.index('#define LL_GPIO_MODE_ANALOG'):]
functions=re.sub(r'static uint32_t HAL_GetTick\(void\)\{[^\n]*\}\n','',functions)
functions=re.sub(r'static void LL_GPIO_SetPinMode\([^\n]+\n','',functions)
functions=functions.replace('unsigned p,unsigned n,unsigned m){assert(p==1&&n==1&&m==0);','GPIO_TypeDef*p,unsigned n,unsigned m){assert(p==GPIOA&&n==1&&m==0);')
functions=functions.replace('&&lock','&&irq_mask').replace('assert(sample_at<32);a->started=false;return samples[sample_at++];','a->started=false;++sample_at;return injected_raw;')
mock+='''
#include <string.h>
#include "motor_io.h"
#define ADC1_2_IRQn 3
#define ADC1 (&adc)
#define MOT_CS_GPIO_Port GPIOA
#define MOT_CS_Pin 1
#define LL_TIM_OCMODE_PWM2 7
static unsigned fail,sample_at,resets,clears;
static uint16_t injected_raw;
static void LL_TIM_EnableIT_UPDATE(TIM_TypeDef*t){t->irq=true;}
static void LL_TIM_ClearFlag_UPDATE(TIM_TypeDef*t){t->update=false;}
static bool LL_TIM_IsActiveFlag_UPDATE(TIM_TypeDef*t){return t->update;}
static unsigned LL_TIM_GetCounter(TIM_TypeDef*t){return t->CNT;}
'''+struct+functions
body='\n'.join(l for l in (root/'Core/Src/motor_io.c').read_text().splitlines() if not l.startswith('#include'))
test=r'''
GPIO_TypeDef ga,gb;TIM_TypeDef tim,tim6;
uint32_t tick,SystemCoreClock=150000000U;unsigned irq_mask,apb,updates,init_calls;
static int64_t count;
void Encoder_Read(EncoderSnapshot*e){*e=(EncoderSnapshot){.ready=true,.epoch=1,.counts=count};}
bool Encoder_TravelCentiCm(int64_t c,uint32_t s,int32_t*p){*p=c*10000/s;return true;}
static void advance(unsigned n,bool progress){while(n--){
 ++tick;Motor_Service();MotorSound_Service(false);Motor_Tick1ms(tick);
 for(unsigned q=0;q<4;++q){
  if(tim6.enabled&&tim6.irq){tim6.CNT=0;tim6.update=true;MotorIO_CurrentTimerIRQ();}
  if(adc.it&&adc.started)MotorIO_SoundADCIRQ();
  if(progress&&output())++count;
 }
}}
int main(void){
 ga.input=BOT_filt_Pin|TOP_filt_Pin;Motor_Init();Motor_CurrentInit();
 DeviceSettings cfg;Settings_Default(&cfg);cfg.counts_configured=1;cfg.counts_per_cm_centi=10000;
 cfg.raise_pct=95;cfg.raise_current_da=cfg.lower_current_da=50;Motor_Configure(&cfg);assert(Motor_SetHeight(90));
 for(unsigned kind=0;kind<2;++kind)for(unsigned repeat=0;repeat<3;++repeat){
  cfg.raise_current_da=kind?1:50;Motor_Configure(&cfg);
  injected_raw=kind?1000:4095;assert(Motor_MoveTo(100));advance(5,false);
  assert(Motor_GetFault()==(kind?MOTOR_FAULT_CURRENT:MOTOR_FAULT_SENSE)&&!output()&&!tim6.enabled);
  injected_raw=0;advance(3100,false);assert(Motor_ResetFault());
  assert(!output()&&!Motor_GetFault());
  /* A fresh retry must physically enable the GPIO/PWM and sampling timer. */
  assert(Motor_MoveTo(100));advance(5,true);
  assert(output()&&tim.CCR1==9500&&tim.mode==LL_TIM_OCMODE_PWM1&&tim6.enabled&&adc.it&&!Motor_GetFault());
  advance(400,true);assert(!Motor_MovingTo()&&!output()&&!Motor_GetFault());
  Motor_Stop();count=0;assert(Motor_SetHeight(90));
 }
 puts("PASS: repeated clipping/overcurrent/reset/fresh preset retry, actual PWM/direction and TIM6/ADC restart, target completion");
}
'''
def run_backend(test):
    with tempfile.TemporaryDirectory() as tmp:
     p=Path(tmp);(p/'restart.c').write_text(mock+body+test)
     subprocess.run(['gcc','-std=gnu11','-O2','-Wno-unused-parameter','-I'+str(root/'Core/Inc'),str(p/'restart.c'),str(root/'Core/Src/motor_control.c'),str(root/'Core/Src/device_settings.c'),'-o',str(p/'restart')],check=True)
     subprocess.run([str(p/'restart')],check=True)

if __name__=="__main__":run_backend(test)
