"""Host tests for affine mapping, flash persistence and the actual HMI calibration flow.

Requires Python 3, GCC and Linux mmap. No target hardware is accessed.
"""
from pathlib import Path
import subprocess
import tempfile

root = Path(__file__).resolve().parents[1]
mock_header = r'''
#ifndef TEST_MAIN_H
#define TEST_MAIN_H
#include <stdint.h>
typedef enum {HAL_OK,HAL_ERROR} HAL_StatusTypeDef;
typedef struct {uint32_t TypeErase,Banks,Page,NbPages;} FLASH_EraseInitTypeDef;
#define FLASH_BASE 0x08000000U
#define FLASH_PAGE_SIZE 2048U
#define FLASH_TYPEERASE_PAGES 0
#define FLASH_BANK_1 1
#define FLASH_TYPEPROGRAM_DOUBLEWORD 0
HAL_StatusTypeDef HAL_FLASH_Unlock(void);
HAL_StatusTypeDef HAL_FLASH_Lock(void);
HAL_StatusTypeDef HAL_FLASHEx_Erase(FLASH_EraseInitTypeDef *,uint32_t *);
HAL_StatusTypeDef HAL_FLASH_Program(uint32_t,uint32_t,uint64_t);
uint32_t HAL_GetTick(void);
void HAL_Delay(uint32_t);
#endif
'''
fixture = r'''
#define _GNU_SOURCE
#include "main.h"
#include "desk_usb.h"
#include "touch.h"
#include "motor_io.h"
#include "encoder.h"
#include "encoder_io.h"
#include "ILI9341_driver.h"
#include <assert.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <setjmp.h>
#include <sys/mman.h>
static uint8_t *flash;
static int locked=1,programs,fail_after=-1,erase_fail;
static unsigned erases;
HAL_StatusTypeDef HAL_FLASH_Unlock(void){locked=0;programs=0;return HAL_OK;}
HAL_StatusTypeDef HAL_FLASH_Lock(void){locked=1;return HAL_OK;}
HAL_StatusTypeDef HAL_FLASHEx_Erase(FLASH_EraseInitTypeDef *e,uint32_t *error){
    assert(!locked && e->Page==31 && e->NbPages==1 && e->Banks==FLASH_BANK_1);
    if(erase_fail)return HAL_ERROR;
    memset(flash,255,2048);programs=0;++erases;return HAL_OK;
}
HAL_StatusTypeDef HAL_FLASH_Program(uint32_t type,uint32_t addr,uint64_t value){
    assert(!locked && addr>=0x0800f800 && addr+8<=0x08010000 && addr%8==0);
    if(programs==fail_after)return HAL_ERROR;
    for(unsigned i=0;i<8;++i)assert(*(uint8_t *)(uintptr_t)(addr+i)==255);
    memcpy((void *)(uintptr_t)addr,&value,8);++programs;return HAL_OK;
}
void ILI9341_WaitForIdle(void){}
/* Run the real controller with a motor I/O seam; hardware GPIO/TIM ordering
   is exercised independently by test_motor_control.py. */
static bool motor_output;
static uint8_t physical_limits;
uint8_t MotorIO_Limits(void){return physical_limits;}
static MotorDirection motor_direction;
static unsigned motor_duty, motor_runs, motor_raises, motor_lowers;
static uint32_t motor_last_off, motor_first_lower;
bool MotorIO_Init(void){motor_output=false;motor_direction=MOTOR_STOP;return true;}
static uint16_t current_adc_raw;
static bool current_adc_ok=true, current_adc_clipped;
bool MotorIO_CurrentInit(void){return current_adc_ok;}
bool MotorIO_ReadCurrent(uint16_t *raw,bool *clipped){
    *raw=current_adc_raw;*clipped=current_adc_clipped;return current_adc_ok;
}
void MotorIO_Off(void){if(motor_output)motor_last_off=HAL_GetTick();motor_output=false;motor_direction=MOTOR_STOP;}
void MotorIO_Direction(MotorDirection d){assert(!motor_output);motor_direction=d;}
void MotorIO_PWM(unsigned p){
    assert(motor_direction!=MOTOR_STOP && p>0 && p<=100);
    if(!motor_output){++motor_runs;if(motor_direction==MOTOR_LOWER && !motor_first_lower)motor_first_lower=HAL_GetTick();}
    motor_output=true;motor_duty=p;
    if(motor_direction==MOTOR_RAISE)++motor_raises;else ++motor_lowers;
}
/* Emulate the independent4-kHz ADC for host HMI/controller tests. */
static bool host_adc_enabled=true;
static void host_adc_tick(void){
    if(!host_adc_enabled || !motor_output || MotorSound_Driving())return;
    if(!current_adc_ok){Motor_CurrentError();return;}
    for(unsigned i=0;i<4;++i)Motor_CurrentSample(current_adc_clipped?4095:current_adc_raw,true);
}
uint32_t MotorIO_Millis(void){return HAL_GetTick();}
uint32_t MotorIO_Lock(void){return 0;}
void MotorIO_Unlock(uint32_t key){}
static uint16_t encoder_counter;
static uint8_t encoder_ab;
static uint16_t (*encoder_counter_override)(void);
void EncoderIO_Init(void){encoder_counter=0;encoder_ab=0;}
uint16_t EncoderIO_Counter(void){return encoder_counter_override?encoder_counter_override():encoder_counter;}
uint8_t EncoderIO_AB(void){return encoder_ab;}
uint32_t EncoderIO_Millis(void){return HAL_GetTick();}
uint32_t EncoderIO_Lock(void){return 0;}
void EncoderIO_Unlock(uint32_t key){}
static uint32_t tick,stage_start,ready_at;
static int step=-1,targets,ready_count,goal,boot_hold,wrong_check,save_error,green;
static int menu_test;
static jmp_buf stop;
static bool (*point_override)(uint16_t *,uint16_t *);
static bool (*pressed_override)(void);
static void (*label_override)(const char *);
static TouchCalibration active;
static const uint16_t target[5][2]={{24,24},{295,24},{24,215},{295,215},{159,119}};
__attribute__((weak)) void Watchdog_Service(void){}
__attribute__((weak)) bool Watchdog_WasReset(void){return false;}
__attribute__((weak)) bool DeskUSB_TxIdle(void){return true;}
__attribute__((weak)) bool DeskUSB_Transmit(uint8_t *bytes,unsigned count){return false;}
uint32_t HAL_GetTick(void){return tick;}
void HAL_Delay(uint32_t ms){
    for(uint32_t i=0;i<ms;++i){++tick;host_adc_tick();Motor_Tick1ms(tick);Encoder_Tick1ms(tick);}
    if(step>=0)assert(!motor_output);
    if(step<0 && ready_count>=goal && tick-ready_at>350)longjmp(stop,1);
    assert(tick<120000);
}
void ILI9341_Init(void){Motor_Init();Encoder_Init();}
void ILI9341_FillScreen(uint16_t c){}
void ILI9341_FillRect(uint16_t x,uint16_t y,uint16_t w,uint16_t h,uint16_t c){
    assert(x+w<=320 && y+h<=240);
    if(step<0 && ready_count && c==GREEN)++green;
}
void ILI9341_DrawRect(uint16_t x,uint16_t y,uint16_t w,uint16_t h,uint16_t t,uint16_t c){assert(x+w<=320 && y+h<=240);}
void ILI9341_DrawStringScale(uint16_t x,uint16_t y,const char *s,uint8_t z,uint16_t c,uint16_t b){if(strcmp(s,"90 cm")==0){step=-1;ready_at=tick;++ready_count;}}
void ILI9341_DrawUpArrow(uint16_t x,uint16_t y,uint16_t c){step=-1;ready_at=tick;++ready_count;}
void ILI9341_DrawDownArrow(uint16_t x,uint16_t y,uint16_t c){}
void ILI9341_DrawStringNoDMA(uint16_t x,uint16_t y,const char *s,uint16_t c,uint16_t b){
    assert(x+strlen(s)*11<=320 && y+23<=240);
    if(strncmp(s,"POINT ",6)==0){step=s[6]-'1';stage_start=tick;++targets;}
    assert(strcmp(s,"HOLD MENU TO CAL")!=0);
    if(label_override)label_override(s);
    if(strcmp(s,"CHECK POINT MISSED")==0)wrong_check=0;
    if(strcmp(s,"FLASH SAVE FAILED")==0)save_error=1;
}
void Touch_Init(void){step=-1;}
bool Touch_IsPressed(void){
    if(pressed_override && step<0)return pressed_override();
    if(step<0)return boot_hold && tick<2500;
    return tick-stage_start>=60 && tick-stage_start<250;
}
bool Touch_ReadRawPoint(uint16_t *x,uint16_t *y){
    if(!Touch_IsPressed() || step<0)return false;
    unsigned sx=target[step][0],sy=target[step][1];
    if(wrong_check && step==3){sx=100;sy=100;}
    *x=400+10*sx;*y=300+12*sy;return true;
}
void Touch_SetCalibration(const TouchCalibration *c){active=*c;}
bool Touch_GetPoint(uint16_t *x,uint16_t *y){
    if(point_override)return point_override(x,y);
    if(menu_test && ready_count==1){*x=20;*y=20;return true;}
    unsigned t=tick-ready_at;
    if(t>=20 && t<160){*x=30;*y=180;return true;}
    return false;
}
extern void hmi_main(void);
static void boot(unsigned expected_targets,int force,int bad,int failed,int menu){
    tick=ready_at=0;step=-1;targets=ready_count=green=save_error=0;
    boot_hold=force;wrong_check=bad;menu_test=menu;goal=menu?2:1;
    fail_after=failed?0:-1;
    if(setjmp(stop)==0)hmi_main();
    assert(targets==(int)expected_targets && ready_count==goal && green>=4);
    assert(save_error==failed);
}
static void raw_for(unsigned mode,unsigned x,unsigned y,uint16_t *r){
    switch(mode){
    case 0:r[0]=400+10*x;r[1]=300+12*y;break;
    case 1:r[0]=3600-10*x;r[1]=3400-12*y;break;
    case 2:r[0]=300+12*y;r[1]=3600-10*x;break;
    default:r[0]=400+8*x+2*y;r[1]=300+x+12*y;break;
    }
}
int main(void){
    flash=mmap((void *)0x0800f000,4096,PROT_READ|PROT_WRITE,
        MAP_PRIVATE|MAP_ANONYMOUS|MAP_FIXED,-1,0);
    assert(flash!=MAP_FAILED);flash+=2048;
    memset(flash,255,2048);
    TouchCalibration cal,loaded;
    assert(!TouchCal_Load(&loaded));
    for(unsigned mode=0;mode<4;++mode){
        uint16_t raw[3][2];
        for(unsigned i=0;i<3;++i)raw_for(mode,target[i][0],target[i][1],raw[i]);
        assert(TouchCal_Build(&cal,raw,target));
        for(unsigned x=0;x<320;x+=17)for(unsigned y=0;y<240;y+=19){
            uint16_t r[2],sx,sy;raw_for(mode,x,y,r);
            assert(TouchCal_Apply(&cal,r[0],r[1],&sx,&sy));
            assert(abs((int)sx-(int)x)<=1 && abs((int)sy-(int)y)<=1);
        }
        assert(TouchCal_Save(&cal) && locked && programs==21);
        assert(TouchCal_Load(&loaded) && memcmp(&cal,&loaded,sizeof cal)==0);
    }
    uint16_t same[3][2]={{1000,1000},{1000,1000},{1000,1000}};
    assert(!TouchCal_Build(&loaded,same,target));
    uint16_t line[3][2]={{100,100},{1000,1000},{2000,2000}};
    assert(!TouchCal_Build(&loaded,line,target));
    uint16_t sx,sy;assert(!TouchCal_Apply(&cal,65535,0,&sx,&sy));
    for(int interrupted=0;interrupted<21;++interrupted){
        memset(flash,255,2048);fail_after=interrupted;
        assert(!TouchCal_Save(&cal) && locked && !TouchCal_Load(&loaded));
    }
    fail_after=-1;assert(TouchCal_Save(&cal));
    memset(flash,255,2048);assert(TouchCal_Save(&cal));
    flash[128+12]^=1;assert(!TouchCal_Load(&loaded));
    assert(TouchCal_Save(&cal));
    memset(flash,255,2048);
    for(unsigned i=0;i<11;++i)assert(TouchCal_Save(&cal));
    erase_fail=1;assert(!TouchCal_Save(&cal) && locked);
    assert(TouchCal_Load(&loaded));erase_fail=0;
    puts("PASS: rotated/swapped/skewed mappings, degenerate taps, CRC, interrupted writes, flash errors");
    memset(flash,255,2048);boot(5,0,0,0,0);assert(TouchCal_Load(&loaded));
    unsigned before=erases;boot(0,0,0,0,0);assert(erases==before);
    boot(5,1,0,0,0); /* Raw boot hold forces recalibration. */

    memset(flash,255,2048);boot(9,0,1,0,0); /* Bad independent check is retried. */
    memset(flash,255,2048);boot(5,0,0,1,0);assert(!TouchCal_Load(&loaded));
    puts("PASS: first boot, saved boot, boot recovery, missed target retry, save failure and button feedback");
    return 0;
}
'''
def run_test(source=fixture, diagnostics=False):
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp)
        (path / 'main.h').write_text(mock_header)
        (path / 'fixture.c').write_text(source)
        exe = path / 'calibration'
        subprocess.run(['gcc', '-std=gnu11', '-O2', '-no-pie', '-Wall',
                        *(['-DMOTOR_SOUND_DIAGNOSTICS'] if diagnostics else []),
                        '-Wno-pointer-to-int-cast', '-I'+tmp, '-I'+str(root/'Core/Inc'),
                        str(path/'fixture.c'), str(root/'Core/Src/touch_calibration.c'),
                        str(root/'Core/Src/hmi.c'), str(root/'Core/Src/desk_usb.c'), str(root/'Core/Src/device_settings.c'),
                        str(root/'Core/Src/motor_control.c'),str(root/'tests/sound_io_stub.c'), str(root/'Core/Src/encoder.c'),
                        '-Wl,--defsym=_touch_calibration_start=0x0800f800',
                        '-o', str(exe)], check=True)
        subprocess.run([str(exe)], check=True, timeout=15)

        # Exercise the real linker script: both code/constants and RAM initializers
        # must fit in the 62 KB firmware region. Supply empty archives for the
        # script's embedded-only /DISCARD entries; the stub has no library calls.
        for library in ['libc.a', 'libm.a', 'libgcc.a']:
            subprocess.run(['ar', 'rcs', str(path/library)], check=True)
        for ro_kb, data_kb, fits in [(60, 1, True), (63, 0, False), (61, 2, False)]:
            stub = 'void Reset_Handler(void){}\n'
            stub += f'const char image[{ro_kb}*1024]={{1}};\n'
            if data_kb:
                stub += f'char initialized[{data_kb}*1024]={{1}};\n'
            (path/'layout.c').write_text(stub)
            subprocess.run(['gcc', '-c', '-ffreestanding', '-fno-asynchronous-unwind-tables',
                            str(path/'layout.c'), '-o', str(path/'layout.o')], check=True)
            result = subprocess.run(['ld', '-L'+tmp, '-T', str(root/'STM32G431K8TX_FLASH.ld'),
                                     str(path/'layout.o'), '-o', str(path/'layout.elf')],
                                    capture_output=True, text=True)
            assert (result.returncode == 0) == fits, result.stderr
        print('PASS: linker protects calibration page against code and initialized-data overflow')

if __name__ == "__main__":
    run_test()


