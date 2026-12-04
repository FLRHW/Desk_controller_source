"""Run with python3 tests/test_display_timing.py (requires host GCC).

Exercise the actual driver with a simulated SPI FIFO and shift-register tail.
This checks software ordering; it does not replace measurements at the LCD pins.
"""
from pathlib import Path
import re
import subprocess
import tempfile

root = Path(__file__).resolve().parents[1]
driver = (root / 'Core/Src/ILI9341_driver.c').read_text()
touch = (root / 'Core/Src/touch.c').read_text()
strip_includes = lambda source: re.sub(r'^\s*#include[^\n]*', '', source, flags=re.M)
mock = r'''
#include <assert.h>
#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>
#include <stdio.h>
#include "ILI9341_driver.h"
#include "touch.h"
#include "fonts.h"
uint16_t font11x23[FONT_GLYPH_COUNT][CHARHEIGHT] = {[65-FONT_FIRST_CHAR]={[0]=0x8000,[1]=0x4000}, ['?'-FONT_FIRST_CHAR]={[0]=0x2000}};
void Font_Init(void){}
uint8_t loopcnt;
typedef struct { uint32_t DR; } SPI_TypeDef;
typedef struct { uint32_t CCR; } DMA_TypeDef;
typedef struct { int id; } GPIO_TypeDef;
static SPI_TypeDef spi;
static DMA_TypeDef dma;
static GPIO_TypeDef ga={0}, gb={1};
#define SPI1 (&spi)
#define DMA1 (&dma)
#define DMA1_Channel2 (&dma)
#define GPIOA (&ga)
#define GPIOB (&gb)
#define LL_GPIO_PIN_0 1
#define LL_GPIO_PIN_3 8
#define LL_GPIO_PIN_4 16
#define LL_GPIO_PIN_8 256
#define LL_GPIO_PIN_10 1024
#define LL_GPIO_PIN_15 32768
#define DISP_CS_GPIO_Port GPIOA
#define DISP_CS_Pin LL_GPIO_PIN_8
#define DISP_DC_GPIO_Port GPIOA
#define DISP_DC_Pin LL_GPIO_PIN_4
#define DISP_RST_GPIO_Port GPIOB
#define DISP_RST_Pin LL_GPIO_PIN_0
#define TCH_CS_GPIO_Port GPIOA
#define TCH_CS_Pin LL_GPIO_PIN_3
#define TCH_IRQ_GPIO_Port GPIOA
#define TCH_IRQ_Pin 4
#define LL_DMA_CHANNEL_2 2
#define DMA_CCR_EN 1
#define LL_SPI_TX_FIFO_EMPTY 0
#define LL_SPI_RX_FIFO_EMPTY 0
#define LL_SPI_BAUDRATEPRESCALER_DIV16 16
#define LL_SPI_BAUDRATEPRESCALER_DIV128 128
static unsigned pending, tail, received, tc, rate=16, clocks;
static unsigned cs=1, dc=1, last_cs, last_dc, sent;
static uint8_t bytes[200000], modes[200000];
static uint8_t reply[32];
static unsigned reply_pos, reply_size;
bool TouchCal_Apply(const TouchCalibration *c,uint16_t rx,uint16_t ry,uint16_t *x,uint16_t *y){return false;}
static unsigned LL_GPIO_IsInputPinSet(GPIO_TypeDef *p,uint32_t pin){return 1;}
static void nop(void) { ++clocks; }
#define __NOP() nop()
#define __DSB() ((void)0)
static void gpio(GPIO_TypeDef *port, uint32_t pin, unsigned high) {
    assert((port==DISP_CS_GPIO_Port && pin==DISP_CS_Pin) ||
           (port==DISP_DC_GPIO_Port && pin==DISP_DC_Pin) ||
           (port==DISP_RST_GPIO_Port && pin==DISP_RST_Pin) ||
           (port==TCH_CS_GPIO_Port && pin==TCH_CS_Pin));
    if ((port==DISP_CS_GPIO_Port && pin==DISP_CS_Pin) ||
        (port==DISP_DC_GPIO_Port && pin==DISP_DC_Pin)) {
        assert(pending==0 && tail==0); /* No queued byte or final bit. */
        if (port==DISP_CS_GPIO_Port && pin==DISP_CS_Pin) { cs=high; last_cs=clocks; }
        else { dc=high; last_dc=clocks; }
    }
}
static void LL_GPIO_SetOutputPin(GPIO_TypeDef *p,uint32_t n){gpio(p,n,1);}
static void LL_GPIO_ResetOutputPin(GPIO_TypeDef *p,uint32_t n){gpio(p,n,0);}
static unsigned LL_SPI_GetTxFIFOLevel(SPI_TypeDef *s) {
    if (pending) { --pending; ++received; tail=3; return 1; }
    return 0;
}
static unsigned LL_SPI_IsActiveFlag_BSY(SPI_TypeDef *s) {
    if (pending) { --pending; ++received; tail=3; return 1; }
    if (tail) { --tail; return 1; }
    return 0;
}
static unsigned LL_SPI_GetRxFIFOLevel(SPI_TypeDef *s){return received;}
static uint8_t LL_SPI_ReceiveData8(SPI_TypeDef *s){if(received)--received;return reply_pos<reply_size?reply[reply_pos++]:0;}
static void LL_SPI_ClearFlag_OVR(SPI_TypeDef *s){}
static unsigned LL_SPI_IsActiveFlag_TXE(SPI_TypeDef *s){return 1;}
static unsigned LL_SPI_IsActiveFlag_RXNE(SPI_TypeDef *s){if(pending){--pending;++received;tail=3;}return received;}
static void LL_SPI_TransmitData8(SPI_TypeDef *s,uint8_t b) {
    assert(!cs || rate==128);
    if(rate==16)assert(clocks-last_cs>=6 && clocks-last_dc>=2);
    assert(sent<sizeof(bytes)); bytes[sent]=b; modes[sent++]=dc; ++pending;
}
static void LL_SPI_Enable(SPI_TypeDef *s){}
static void LL_SPI_Disable(SPI_TypeDef *s){assert(!pending && !tail && !dma.CCR);}
static void LL_SPI_SetBaudRatePrescaler(SPI_TypeDef *s,unsigned r){rate=r;}
static void LL_SPI_DisableDMAReq_TX(SPI_TypeDef *s){}
static void LL_SPI_EnableDMAReq_TX(SPI_TypeDef *s){}
static void LL_mDelay(unsigned ms){while(LL_SPI_IsActiveFlag_BSY(SPI1));}
void uDMA1_Channel2_IRQHandler(void);
static unsigned LL_DMA_IsEnabledChannel(DMA_TypeDef *d,unsigned ch) {
    /* Deliver completion while foreground code waits for a previous DMA. */
    if(d->CCR && tc) uDMA1_Channel2_IRQHandler();
    return d->CCR;
}
static unsigned LL_DMA_IsActiveFlag_TC2(DMA_TypeDef *d){return tc;}
static void LL_DMA_ClearFlag_TC2(DMA_TypeDef *d){tc=0;}
static void LL_DMA_DisableChannel(DMA_TypeDef *d,unsigned ch){d->CCR=0;}
static void LL_DMA_EnableChannel(DMA_TypeDef *d,unsigned ch){d->CCR=1;}
static void LL_DMA_SetPeriphAddress(DMA_TypeDef *d,unsigned ch,uint32_t a){}
static void LL_DMA_SetMemoryAddress(DMA_TypeDef *d,unsigned ch,uint32_t a){}
static void LL_DMA_SetDataLength(DMA_TypeDef *d,unsigned ch,uint16_t n){}
static void LL_DMA_EnableIT_TC(DMA_TypeDef *d,unsigned ch){}
'''
tests = r'''
static void reset_log(void){ assert(!pending && !tail); sent=0; }
/* Decode the actual command/data byte stream into controller RAM. These
   checks exercise rendering, not a stub of DrawRect/DrawUpArrow. */
static uint16_t framebuffer[240][320];
static void paint_log(void){
    unsigned x0=0,x1=0,y0=0,y1=0;
    for(unsigned i=0;i<sent;){
        assert(!modes[i]);unsigned command=bytes[i++];
        if(command==0x2a || command==0x2b){
            assert(i+4<=sent);
            for(unsigned n=0;n<4;++n)assert(modes[i+n]);
            unsigned lo=(bytes[i]<<8)|bytes[i+1],hi=(bytes[i+2]<<8)|bytes[i+3];i+=4;
            if(command==0x2a){x0=lo;x1=hi;}else{y0=lo;y1=hi;}
        }else{
            assert(command==0x2c && x0<=x1 && y0<=y1 && x1<320 && y1<240);
            for(unsigned y=y0;y<=y1;++y)for(unsigned x=x0;x<=x1;++x){
                assert(i+2<=sent && modes[i] && modes[i+1]);
                framebuffer[y][x]=(bytes[i]<<8)|bytes[i+1];i+=2;
            }
        }
    }
}
static void rendering_checks(void){
    /* Light UI: an outline must not paint a black interior or destroy content. */
    reset_log();ILI9341_FillScreen(WHITE);paint_log();
    reset_log();ILI9341_FillRect(15,15,3,3,RED);paint_log();
    reset_log();ILI9341_DrawRect(10,10,30,20,3,0x1234);paint_log();
    for(unsigned y=0;y<240;++y)for(unsigned x=0;x<320;++x){
        uint16_t expected=(x>=15 && x<18 && y>=15 && y<18)?RED:WHITE;
        if(x>=10 && x<40 && y>=10 && y<30 &&
           (x<13 || x>=37 || y<13 || y>=27))expected=0x1234;
        assert(framebuffer[y][x]==expected);
    }
    /* Up/down triangles preserve the surrounding white pixels. */
    reset_log();ILI9341_DrawUpArrow(80,40,BLUE);paint_log();
    reset_log();ILI9341_DrawDownArrow(130,40,BLUE);paint_log();
    for(unsigned row=0;row<18;++row)for(int col=-17;col<=17;++col){
        assert(framebuffer[40+row][80+col]==((col>=-(int)row && col<=(int)row)?BLUE:WHITE));
        int half=17-row;
        assert(framebuffer[40+row][130+col]==((col>=-half && col<=half)?BLUE:WHITE));
    }
    /* Both font paths must transmit foreground AND white background pixels. */
    reset_log();ILI9341_DrawStringNoDMA(160,40,"A",RED,WHITE);paint_log();
    reset_log();ILI9341_DrawStringScale(180,40,"A",2,RED,WHITE);paint_log();
    for(unsigned y=0;y<23;++y)for(unsigned x=0;x<11;++x){
        uint16_t expected=((y==0 && x==0) || (y==1 && x==1))?RED:WHITE;
        assert(framebuffer[40+y][160+x]==expected);
        for(unsigned dy=0;dy<2;++dy)for(unsigned dx=0;dx<2;++dx)
            assert(framebuffer[40+y*2+dy][180+x*2+dx]==expected);
    }
    reset_log();ILI9341_DrawStringD(0,0,"A",RED,WHITE);
    for(unsigned y=0;y<23;++y)for(unsigned x=0;x<11;++x){
        uint16_t expected=((y==0 && x==0) || (y==1 && x==1))?RED:WHITE;
        unsigned at=2*(y*11+x);
        assert(((areabuff[at]<<8)|areabuff[at+1])==expected);
    }
    tc=1;uDMA1_Channel2_IRQHandler();assert(cs && !dma.CCR);
    /* Dark UI and degenerate outlines use the same background-free primitive. */
    reset_log();ILI9341_FillScreen(BLACK);paint_log();
    reset_log();ILI9341_DrawRect(4,4,10,8,1,WHITE);paint_log();
    assert(framebuffer[4][4]==WHITE && framebuffer[5][5]==BLACK);
    reset_log();ILI9341_DrawRect(4,4,2,2,10,RED);paint_log();
    assert(framebuffer[4][4]==RED && framebuffer[5][5]==RED);
    reset_log();ILI9341_DrawRect(319,239,2,2,1,RED);assert(!sent);
    ILI9341_DrawRect(0,0,0,2,1,RED);assert(!sent);
    puts("PASS: actual SPI pixels for white/dark outlines, preserved interiors, both arrows and scaled/unscaled/DMA glyph backgrounds");
}
int main(void) {
    ILI9341_Init();
    assert(cs && sent==136);
    const uint8_t prefix[]={0x01,0x11,0x3a,0x55,0x2d};
    for(unsigned i=0;i<sizeof(prefix);++i){
        assert(bytes[i]==prefix[i]);assert(modes[i]==(i==3));
    }
    for(unsigned i=0;i<128;++i){
        unsigned expected;
        if(i<32)expected=i*2+(i>=16);
        else if(i<96)expected=i-32;
        else expected=(i-96)*2+(i>=112);
        assert(modes[5+i] && bytes[5+i]==expected && bytes[5+i]<=63);
    }
    /* Near-full red must remain near full, rather than depend on random LUT
       entries: D81F/E01F/E81F/F81F contain red codes 27/28/29/31. */
    assert(bytes[5+27]==55 && bytes[5+28]==57 && bytes[5+29]==59 && bytes[5+31]==63);
    assert(bytes[5+96+31]==63); /* Blue stays at full scale for all four. */
    assert(bytes[133]==0x36 && !modes[133]);
    assert(bytes[134]==0x28 && modes[134]);
    assert(bytes[135]==0x29 && !modes[135]);
    puts("PASS: complete 128-byte RGB565 conversion LUT before display-on, all channel ramps/endpoints and near-full red levels");
    reset_log();
    ILI9341_SetAddress(0x12,0x34,0x56,0x78);
    const uint8_t expected[]={0x2a,0,0x12,0,0x56,0x2b,0,0x34,0,0x78,0x2c};
    for(unsigned i=0;i<sizeof(expected);++i) {
        assert(bytes[i]==expected[i]);
        assert(modes[i]==(i!=0 && i!=5 && i!=10));
    }
    CS_HIGH();
    reset_log(); ILI9341_FillScreen(0xabcd); assert(cs && sent==11+320*240*2);
    reset_log(); ILI9341_FillRect(0,0,2,2,0x1234); assert(cs && sent==19);
    reset_log(); ILI9341_DrawRect(0,0,2,2,1,0); assert(cs);
    reset_log(); ILI9341_DrawStringNoDMA(0,0,"A",0,0); assert(cs);
    /* The 24-character ratio hint spans 264 columns: counters must not wrap
       at 255 and freeze before the editor draws its keypad. */
    reset_log(); ILI9341_DrawStringNoDMA(8,51,"0.10-1000.00 / STEP 0.01",0,0);
    assert(cs && sent==11+24*11*23*2);
    /* Also cover the DMA renderer at the widest complete font-cell row. */
    reset_log(); ILI9341_DrawStringD(0,0,"12345678901234567890123456789",0,0);
    assert(dma.CCR && !cs);
    tc=1; uDMA1_Channel2_IRQHandler(); assert(cs && !dma.CCR);
    reset_log(); ILI9341_DrawStringScale(0,0,"A",1,0,0); assert(cs);
    reset_log(); ILI9341_DrawUpArrow(20,0,0); assert(cs);
    reset_log(); ILI9341_DrawStringD(0,0,"A",0,0); assert(dma.CCR && !cs);
    /* DMA TC arrives with bytes still queued and the shift register busy. */
    pending=3; tail=3; tc=1; uDMA1_Channel2_IRQHandler();
    assert(cs && !pending && !tail && !dma.CCR);
    reset_log(); ILI9341_DrawStringD(0,0,"A",0,0);
    pending=3; tail=3; tc=1;
    Touch_SPI_Begin(); assert(cs && rate==128 && !dma.CCR);
    /* A 12-bit conversion is shifted by 3, not 4; verify full-scale and midscale. */
    uint16_t value;
    reply[0]=0; reply[1]=0x7f; reply[2]=0xf8; reply_pos=0; reply_size=3;
    assert(Touch_Read12(0xd0,&value) && value==4095);
    reply[0]=0; reply[1]=0x40; reply[2]=0x00; reply_pos=0;
    assert(Touch_Read12(0xd0,&value) && value==2048);
    reply_size=reply_pos=0;
    /* Simulate the touch receive flag arriving before the final clock ends. */
    pending=1; tail=3; Touch_SPI_End(); assert(rate==16 && !pending && !tail);
    reset_log(); ILI9341_DrawStringD(0,0,"A",0,0);
    pending=3; tail=3; tc=1;
    ILI9341_FillRect(0,0,1,1,0); assert(cs && !dma.CCR);
    rendering_checks();
    /* Exercise every non-NUL byte through all three real rendering paths,
       including signed-char high bytes and the final printable '~'. */
    for (unsigned c=1;c<=255;++c) {
        char text[2]={(char)c,0};
        const uint16_t *glyph=Font_Glyph((uint8_t)c);
        reset_log(); ILI9341_DrawStringNoDMA(0,0,text,RED,WHITE);
        for(unsigned y=0;y<23;++y)for(unsigned x=0;x<11;++x) {
            unsigned at=11+2*(y*11+x);
            unsigned expected=(glyph[y] & (1U<<(15-x)))?RED:WHITE;
            assert(((bytes[at]<<8)|bytes[at+1])==expected);
        }
        reset_log(); ILI9341_DrawStringD(0,0,text,RED,WHITE);
        for(unsigned y=0;y<23;++y)for(unsigned x=0;x<11;++x) {
            unsigned at=2*(y*11+x);
            unsigned expected=(glyph[y] & (1U<<(15-x)))?RED:WHITE;
            assert(((areabuff[at]<<8)|areabuff[at+1])==expected);
        }
        tc=1;uDMA1_Channel2_IRQHandler();
        reset_log(); ILI9341_DrawStringScale(0,0,text,1,RED,WHITE);
        for(unsigned y=0;y<23;++y)for(unsigned x=0;x<11;++x) {
            unsigned at=11+2*(y*11+x);
            unsigned expected=(glyph[y] & (1U<<(15-x)))?RED:WHITE;
            assert(((bytes[at]<<8)|bytes[at+1])==expected);
        }
    }
    puts("PASS: all byte values map safely through polling, DMA and scaled text");
    puts("PASS: init, command/data boundaries, polling draws, long text, DMA tail, bus handoff");
}
'''
with tempfile.TemporaryDirectory() as tmp:
    src = Path(tmp) / 'timing.c'
    src.write_text(mock + strip_includes(driver) + strip_includes(touch) + tests)
    exe = Path(tmp) / 'timing'
    subprocess.run(['gcc', '-std=gnu11', '-O2', '-Wno-pointer-to-int-cast',
                    '-I'+str(root/'Core/Inc'), str(src), '-o', str(exe)], check=True)
    subprocess.run([str(exe)], check=True, timeout=10)
assert 'SPI_BAUDRATEPRESCALER_16' in (root/'Desk_controller.ioc').read_text()
assert 'SPI1.CalculateBaudRate=9.375 MBits/s' in (root/'Desk_controller.ioc').read_text()
ioc=(root/'Desk_controller.ioc').read_text()
pclk=int(re.search(r'^RCC.APB2Freq_Value=(\d+)', ioc, re.M)[1])
divider=int(re.search(r'^SPI1.BaudRatePrescaler=SPI_BAUDRATEPRESCALER_(\d+)', ioc, re.M)[1])
period_ns=1e9*divider/pclk
assert period_ns>=100 and period_ns/2>=40
for p in ['main.c','touch.c']:
    text=(root/'Core/Src'/p).read_text()
    assert 'LL_SPI_BAUDRATEPRESCALER_DIV16' in text
    assert not re.search(r'LL_SPI_BAUDRATEPRESCALER_DIV[24]\b', text)
print('PASS: source and CubeMX prescalers agree at 9.375 MHz')

