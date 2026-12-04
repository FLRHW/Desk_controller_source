"""Verify Desk_controller rev 1.1.0 pin mapping and execute GPIO startup on host GCC."""
from pathlib import Path
import re
import subprocess
import tempfile

root = Path(__file__).resolve().parents[1]
header = (root / 'Core/Inc/main.h').read_text()
source = (root / 'Core/Src/main.c').read_text()
ioc = dict(line.split('=', 1) for line in (root / 'Desk_controller.ioc').read_text().splitlines()
           if '=' in line)
# U2 pads/nets independently checked against both the schematic and PCB at
# FLRHW/Desk_controller commit 70f861a12ad334034ca384e208dea1e6696210c9.
pins = {
    'MOT_CS': ('PA0', 'ADC1_IN1'), 'SEL0': ('PA1', 'GPIO_Output'),
    'TCH_IRQ': ('PA2', 'GPIO_Input'), 'TCH_CS': ('PA3', 'GPIO_Output'),
    'DISP_DC': ('PA4', 'GPIO_Output'), 'DISP_SCK': ('PA5', 'SPI1_SCK'),
    'DISP_MISO': ('PA6', 'SPI1_MISO'), 'DISP_MOSI': ('PA7', 'SPI1_MOSI'),
    'DISP_RST': ('PB0', 'GPIO_Output'), 'DISP_CS': ('PA8', 'GPIO_Output'),
    'BOT_filt': ('PA9', 'GPIO_Input'), 'TOP_filt': ('PA10', 'GPIO_Input'),
    'PWM': ('PA15', 'S_TIM2_CH1'), 'INb': ('PB4', 'GPIO_Output'),
    'INa': ('PB5', 'GPIO_Output'), 'ENCa_filt': ('PB6', 'S_TIM4_CH1'),
    'ENCb_filt': ('PB7', 'S_TIM4_CH2'),
}
for name, (pin, signal) in pins.items():
    assert re.search(rf'^#define {name}_Pin LL_GPIO_PIN_{pin[2:]}$', header, re.M)
    assert re.search(rf'^#define {name}_GPIO_Port GPIO{pin[1]}$', header, re.M)
    assert ioc[f'{pin}.GPIO_Label'] == name
    assert ioc[f'{pin}.Signal'] == signal
for pin in ['PA3', 'PA8', 'PB0']:
    assert ioc[f'{pin}.PinState'] == 'GPIO_PIN_SET'
for old in ['MX_ADC1_Init', 'MX_USART1_UART_Init', 'MX_TIM2_Init', 'ST_LED']:
    assert old not in source
assert ioc['RCC.HSE_VALUE'] == '20000000'
assert ioc['RCC.APB2Freq_Value'] == '150000000'
assert ioc['RCC.APB1TimFreq_Value'] == '150000000'
assert ioc['TIM2.Prescaler'] == '0' and ioc['TIM2.Period'] == '9999'
assert ioc[r'TIM2.Pulse-PWM\ Generation1\ CH1'] == '0'
assert 'Motor_Init();' in source
interrupts=(root/'Core/Src/stm32g4xx_it.c').read_text()
assert 'Motor_Tick1ms(HAL_GetTick());' in interrupts
assert interrupts.count('Motor_EmergencyStop();')==5
assert 'Motor_EmergencyStop();' in source
backend=(root/'Core/Src/motor_io.c').read_text()
assert 'LL_GPIO_AF_1' in backend and 'LL_TIM_CHANNEL_CH1' in backend
assert not any(k.startswith(('TIM3.', 'SH.S_TIM3')) for k in ioc)
assert ioc['TIM4.EncoderMode']=='TIM_ENCODERMODE_TI12'
assert ioc['TIM4.Period']=='65535' and ioc['TIM4.Prescaler']=='0'
assert ioc['TIM4.IC1Filter']==ioc['TIM4.IC2Filter']=='12'
assert 'Encoder_Init();' in source and 'Encoder_Tick1ms(HAL_GetTick());' in interrupts

# Execute the actual startup function. Assert output latches are preloaded
# before pins become outputs, and motor pins never receive a high level.
defines = '\n'.join(re.findall(r'^#define \w+_(?:Pin|GPIO_Port) .+$', header, re.M))
gpio = source.split('static void MX_GPIO_Init(void)\n{', 1)[1]
gpio = 'static void MX_GPIO_Init(void)\n{' + gpio.split('/* USER CODE BEGIN 4 */')[0]
mock = r'''
#include <assert.h>
#include <stdint.h>
#include <stdio.h>
typedef struct { unsigned id, latch, written; int modes[16]; } GPIO_TypeDef;
static GPIO_TypeDef ga={0},gb={1},gf={2};
#define GPIOA (&ga)
#define GPIOB (&gb)
#define GPIOF (&gf)
typedef struct { unsigned Pin,Mode,Speed,OutputType,Pull; } LL_GPIO_InitTypeDef;
#define LL_GPIO_MODE_OUTPUT 1
#define LL_GPIO_MODE_INPUT 2
#define LL_GPIO_MODE_ANALOG 3
#define LL_GPIO_SPEED_FREQ_LOW 0
#define LL_GPIO_OUTPUT_PUSHPULL 0
#define LL_GPIO_PULL_NO 0
#define LL_AHB2_GRP1_PERIPH_GPIOF 0
#define LL_AHB2_GRP1_PERIPH_GPIOA 1
#define LL_AHB2_GRP1_PERIPH_GPIOB 2
static void LL_AHB2_GRP1_EnableClock(unsigned v){}
static void LL_GPIO_ResetOutputPin(GPIO_TypeDef *p,unsigned mask){p->written|=mask;p->latch&=~mask;}
static void LL_GPIO_SetOutputPin(GPIO_TypeDef *p,unsigned mask){
    assert(!(p==GPIOA && (mask & ((1U<<1)|(1U<<15)))));
    assert(!(p==GPIOB && (mask & ((1U<<4)|(1U<<5)))));
    p->written|=mask;p->latch|=mask;
}
static void LL_GPIO_Init(GPIO_TypeDef *p,LL_GPIO_InitTypeDef *s){
    if(s->Mode==LL_GPIO_MODE_OUTPUT)assert((p->written&s->Pin)==s->Pin);
    for(unsigned i=0;i<16;++i)if(s->Pin&(1U<<i))p->modes[i]=s->Mode;
}
'''
mock += '\n'.join(f'#define LL_GPIO_PIN_{i} (1U<<{i})' for i in range(16))
checks = '\nint main(void){ MX_GPIO_Init();\n'
for name, (pin, signal) in pins.items():
    # PWM deliberately stays a preloaded low GPIO until a validated command.
    if name == 'PWM': signal = 'GPIO_Output'
    if name in ['ENCa_filt','ENCb_filt']: signal = 'GPIO_Input'
    if signal.startswith('GPIO_'):
        mode = {'GPIO_Output': 1, 'GPIO_Input': 2, 'GPIO_Analog': 3}[signal]
        checks += f'assert(GPIO{pin[1]}->modes[{pin[2:]}]=={mode});\n'
for name in ['PWM', 'INa', 'INb', 'SEL0']:
    checks += f'assert(!({name}_GPIO_Port->latch & {name}_Pin));\n'
for name in ['DISP_CS', 'TCH_CS', 'DISP_RST']:
    checks += f'assert({name}_GPIO_Port->latch & {name}_Pin);\n'
checks += 'puts("PASS: board mapping, GPIO directions, preloaded outputs, motor-off startup");}\n'
with tempfile.TemporaryDirectory() as tmp:
    src = Path(tmp) / 'startup.c'
    src.write_text(mock + '\n' + defines + '\n' + gpio + checks)
    exe = Path(tmp) / 'startup'
    subprocess.run(['gcc', '-std=gnu11', '-O2', str(src), '-o', str(exe)], check=True)
    subprocess.run([str(exe)], check=True)

