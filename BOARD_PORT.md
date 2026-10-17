# Desk_controller hardware port

This branch ports the existing static 320 x 240 ILI9341 UI to
[FLRHW/Desk_controller](https://github.com/FLRHW/Desk_controller), revision 1.1.0,
hardware commit `70f861a12ad334034ca384e208dea1e6696210c9`.
Assignments were checked against `Microcontroller.kicad_sch` and the U2 pads in
`Desk_controller.kicad_pcb`. It includes the ILI9341 timing fixes from
`fix/ili9341-spi-timing`.

## Wiring

The MCU remains STM32G431K8T with a 20 MHz HSE crystal. The PLL runs the system
and APB2 at 150 MHz. SPI1 remains mode 0, 8-bit, MSB first, DIV16 (9.375 MHz).

| Board signal | MCU pin | Configuration |
| --- | --- | --- |
| DISP_SCK | PA5 | SPI1 SCK |
| DISP_MISO | PA6 | SPI1 MISO |
| DISP_MOSI | PA7 | SPI1 MOSI |
| DISP_CS | PA8 | Output, initially high |
| DISP_DC | PA4 | Output, initially low |
| DISP_RST | PB0 | Output, initially high; pulsed by display initialization |
| TCH_CS | PA3 | Output, initially high |
| TCH_IRQ | PA2 | Input |
| MOT_CS | PA0 | Analog input, not sampled |
| SEL0 | PA1 | Output, held low |
| PWM | PA15 | GPIO output, held low |
| INa / INb | PB5 / PB4 | Outputs, held low |
| BOT_filt / TOP_filt | PA9 / PA10 | Inputs |
| ENCa_filt / ENCb_filt | PB6 / PB7 | Inputs, no timer counting |
| USB DM / DP | PA11 / PA12 | Existing USB CDC peripheral |
| SWDIO / SWCLK / SWO | PA13 / PA14 / PB3 | Debug interface |

Display reset has its own GPIO port; it no longer shares a port with CS.
The display driver's pin aliases use `main.h` to avoid a second wiring table.
`Touch.ioc` uses the same assignments and startup levels.

## Behavior and testing

The screen remains a static UI preview. It does not poll touch, respond to
buttons, or control the motor. The touch driver is remapped, but its old
calibration/orientation has not been validated on the board. No PWM peripheral
is started; PWM, INa, INb and SEL0 stay low. The former ADC setup on PA1–PA3,
USART on PB6/PB7, and PA0 status-LED writes were removed because those pins have
different functions on this board.

Switch to this branch in your local Touch checkout, refresh the project in
CubeIDE, clean and rebuild, then flash the newly built ELF using the existing
STM32G431 debug configuration. Code regeneration is not required to test it.
The display module's hardware jumpers must route its signals as drawn in
`Display.kicad_sch`.

Run the host checks with Python 3 and GCC:

```sh
python3 tests/test_board_port.py
python3 tests/test_display_timing.py
```

The port passes these host tests and syntax checks using the repository's
STM32 headers. A full ARM build, CubeMX regeneration, and physical board tests
have not been run here. At the board, verify the 3.3 V supply, display control
pins and 9.375 MHz SPI clock. Check that PWM and both direction outputs remain
low while the UI is displayed.
