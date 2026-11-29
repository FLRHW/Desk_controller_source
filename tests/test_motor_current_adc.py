"""Exercise the actual ADC1 initialization/acquisition code with LL register seams."""
from pathlib import Path
import subprocess,tempfile
root=Path(__file__).resolve().parents[1]
body=(root/'Core/Src/motor_io.c').read_text().split('/* ADC1 is owned')[1]
mock=r'''
#include <stdint.h>
#include <stdbool.h>
#include <assert.h>
#include <stdio.h>
#include <string.h>
typedef struct {unsigned clock,resolution,align,channel,sampling,trigger,length,rank,continuous,overrun;bool regulator,calibrated,enabled,started,it;} ADC_TypeDef;
static ADC_TypeDef adc;
static unsigned tick,fail,sample_at,resets,clears;
static uint16_t samples[32];
static bool current_adc_ready,pwm_enabled=true,sound_running;
static unsigned last_duty=50,lock;
#define ADC1_2_IRQn 3U
static void NVIC_SetPriority(unsigned irq,unsigned priority){assert(irq==3&&priority==2);}
static void NVIC_EnableIRQ(unsigned irq){assert(irq==3);}
static bool sampling;
static unsigned active_clips,off_clips,callbacks;
bool MotorSound_Sampling(void){return sampling;}
void MotorSound_Sample(uint16_t raw,bool active){++callbacks;if(raw>=4090){if(active)++active_clips;else ++off_clips;}}
static uint32_t MotorIO_Lock(void){unsigned old=lock;lock=1;return old;}
static void MotorIO_Unlock(uint32_t old){lock=old;}
uint32_t SystemCoreClock=150000000U;
#define ADC1 (&adc)
#define MOT_CS_GPIO_Port 1
#define MOT_CS_Pin 1
#define LL_GPIO_MODE_ANALOG 3
#define LL_GPIO_PULL_NO 0
#define LL_AHB2_GRP1_PERIPH_ADC12 12
#define LL_RCC_ADC12_CLKSOURCE_PLL 15
#define LL_ADC_CLOCK_ASYNC_DIV1 1
#define LL_ADC_RESOLUTION_12B 12
#define LL_ADC_DATA_ALIGN_RIGHT 0
#define LL_ADC_CHANNEL_1 1
#define LL_ADC_SINGLE_ENDED 0
#define LL_ADC_SAMPLINGTIME_247CYCLES_5 2475
#define LL_ADC_REG_TRIG_SOFTWARE 0
#define LL_ADC_REG_SEQ_SCAN_DISABLE 0
#define LL_ADC_REG_RANK_1 1
#define LL_ADC_REG_CONV_SINGLE 0
#define LL_ADC_REG_OVR_DATA_OVERWRITTEN 1
#define __LL_ADC_COMMON_INSTANCE(a) (a)
static uint32_t HAL_GetTick(void){return tick;}
static void LL_mDelay(unsigned n){tick+=n;}
static void LL_AHB2_GRP1_EnableClock(unsigned n){assert(n==12);}
static void LL_AHB2_GRP1_ForceReset(unsigned n){assert(n==12);memset(&adc,0,sizeof adc);++resets;}
static void LL_AHB2_GRP1_ReleaseReset(unsigned n){assert(n==12);}
static void LL_GPIO_SetPinMode(unsigned p,unsigned n,unsigned m){assert(p==1&&n==1&&m==3);}
static void LL_GPIO_SetPinPull(unsigned p,unsigned n,unsigned m){assert(p==1&&n==1&&m==0);}
static void LL_RCC_SetADCClockSource(unsigned n){assert(n==15);}
#define SETTER(name,field) static void name(ADC_TypeDef *a,unsigned v){assert(a==ADC1);a->field=v;}
SETTER(LL_ADC_SetCommonClock,clock)
SETTER(LL_ADC_SetResolution,resolution)
SETTER(LL_ADC_SetDataAlignment,align)
SETTER(LL_ADC_REG_SetTriggerSource,trigger)
SETTER(LL_ADC_REG_SetSequencerLength,length)
SETTER(LL_ADC_REG_SetContinuousMode,continuous)
SETTER(LL_ADC_REG_SetOverrun,overrun)
static void LL_ADC_DisableDeepPowerDown(ADC_TypeDef *a){assert(a==ADC1);}
static void LL_ADC_EnableInternalRegulator(ADC_TypeDef *a){a->regulator=true;}
static void LL_ADC_SetChannelSingleDiff(ADC_TypeDef *a,unsigned c,unsigned d){assert(c==1&&d==0);a->channel=c;}
static void LL_ADC_SetChannelSamplingTime(ADC_TypeDef *a,unsigned c,unsigned t){assert(c==1);a->sampling=t;}
static void LL_ADC_REG_SetSequencerRanks(ADC_TypeDef *a,unsigned r,unsigned c){assert(r==1&&c==1);a->rank=r;}
static void LL_ADC_StartCalibration(ADC_TypeDef *a,unsigned d){assert(a->regulator&&d==0&&tick>=1);a->calibrated=true;}
static bool LL_ADC_IsCalibrationOnGoing(ADC_TypeDef *a){if(fail==1){++tick;return true;}return false;}
static void LL_ADC_ClearFlag_ADRDY(ADC_TypeDef *a){assert(a==ADC1);}
static void LL_ADC_Enable(ADC_TypeDef *a){assert(a->calibrated);a->enabled=true;}
static bool LL_ADC_IsActiveFlag_ADRDY(ADC_TypeDef *a){if(fail==2){++tick;return false;}return a->enabled;}
static void LL_ADC_REG_StartConversion(ADC_TypeDef *a){assert(a->enabled&&!a->continuous&&lock);a->started=true;}
static void LL_ADC_DisableIT_EOC(ADC_TypeDef*a){a->it=false;}
static void LL_ADC_EnableIT_EOC(ADC_TypeDef*a){a->it=true;}
static void LL_ADC_ClearFlag_EOC(ADC_TypeDef *a){assert(a==ADC1);++clears;}
static void LL_ADC_ClearFlag_EOS(ADC_TypeDef *a){assert(a==ADC1);++clears;}
static void LL_ADC_ClearFlag_OVR(ADC_TypeDef *a){assert(a==ADC1);++clears;}
static bool LL_ADC_IsActiveFlag_EOC(ADC_TypeDef *a){if(fail==3){++tick;return false;}return a->started;}
static uint16_t LL_ADC_REG_ReadConversionData12(ADC_TypeDef *a){assert(sample_at<32);a->started=false;return samples[sample_at++];}
'''
test=r'''
int main(void){
 uint16_t raw;bool clipped;
 assert(!MotorIO_ReadCurrent(&raw,&clipped));
 assert(MotorIO_CurrentInit()&&resets==1);
 assert(adc.clock==1&&adc.resolution==12&&!adc.align&&adc.channel==1&&adc.sampling==2475);
 assert(!adc.trigger&&!adc.length&&adc.rank==1&&adc.continuous==0&&adc.overrun==1);
 for(unsigned i=0;i<32;++i)samples[i]=i%2?1000:2000;
 assert(MotorIO_ReadCurrent(&raw,&clipped)&&raw==1500&&!clipped&&sample_at==32&&clears==96);
 sample_at=0;memset(samples,0,sizeof samples);samples[0]=4095;
 assert(MotorIO_ReadCurrent(&raw,&clipped)&&raw==128&&clipped&&sample_at==32);
 assert(!MotorIO_ReadCurrent(NULL,&clipped)&&!MotorIO_ReadCurrent(&raw,NULL));
 fail=3;tick=UINT32_MAX;unsigned start=tick;
 assert(!MotorIO_ReadCurrent(&raw,&clipped)&&(unsigned)(tick-start)==2);
 for(fail=1;fail<=2;++fail){tick=0;assert(!MotorIO_CurrentInit());assert(!MotorIO_ReadCurrent(&raw,&clipped));}
 fail=0;SystemCoreClock=100000000;assert(!MotorIO_CurrentInit());
 SystemCoreClock=150000000;assert(MotorIO_CurrentInit());
 /* Acquisition crossing shutdown retains its original active tag. */
 sample_at=0;samples[0]=4095;bool active;
 pwm_enabled=true;assert(MotorIO_CurrentPoll(&raw,&active,true)==0);
 pwm_enabled=false;assert(MotorIO_CurrentPoll(&raw,&active,false)==1&&active&&raw==4095);
 sample_at=0;assert(MotorIO_CurrentPoll(&raw,&active,true)==0);
 pwm_enabled=true;assert(MotorIO_CurrentPoll(&raw,&active,false)==1&&!active&&raw==4095);
 assert(MotorIO_CurrentPoll(&raw,&active,false)==2);
 /* Native ADC chain processes32 conversions without a scheduler tick. */
 sample_at=0;tick=0;memset(samples,0,sizeof samples);sound_running=true;pwm_enabled=false;sampling=true;
 assert(MotorIO_SoundSampleStart()&&adc.it);
 for(unsigned i=0;i<31;++i){MotorIO_SoundADCIRQ();assert(sample_at==i+1&&adc_pending&&adc.started);}
 sampling=false;MotorIO_SoundADCIRQ();assert(callbacks==32&&!adc_pending&&!adc.it&&tick==0);
 sample_at=0;samples[0]=4095;sampling=true;sound_running=true;assert(MotorIO_SoundSampleStart());
 sound_running=false;sampling=false;MotorIO_SoundADCIRQ();assert(active_clips==1&&!off_clips);
 sample_at=0;sampling=true;assert(MotorIO_SoundSampleStart());sound_running=true;sampling=false;
 MotorIO_SoundADCIRQ();assert(active_clips==1&&off_clips==1);
 sample_at=0;sampling=true;assert(MotorIO_SoundSampleStart());tick=2;
 assert(!MotorIO_SoundSampleStart());sampling=false;MotorIO_SoundADCIRQ();assert(sample_at==1&&!adc_pending&&!adc.it);
 puts("PASS: ADC1 PA0/channel/clock/sample configuration, calibration/ready timeouts, 32-sample averaging, single-sample clipping, native32-conversion IRQ chain, start-tagged active/off clips, unserviced IRQ deadline, acquisition timeout and tick wrap");
}
'''
with tempfile.TemporaryDirectory() as tmp:
 p=Path(tmp);(p/'adc.c').write_text(mock+'/* ADC1 is owned'+body.split('bool MotorIO_SoundAvailable')[0]+'/* At native conversion cadence'+(root/'Core/Src/motor_io.c').read_text().split('/* At native conversion cadence',1)[1]+test)
 subprocess.run(['gcc','-std=gnu11','-Os','-Wall','-Wextra','-Wno-unused-parameter',str(p/'adc.c'),'-o',str(p/'adc')],check=True)
 subprocess.run([str(p/'adc')],check=True,timeout=5)
