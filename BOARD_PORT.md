# Desk_controller hardware port

This branch ports the 320 x 240 ILI9341 UI to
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

On first boot, the UI presents five crosses in sequence. Hold each cross
steadily until prompted to release. The first three touches determine an affine
mapping; the final corner and center touches must be within 12 pixels of their
targets. Unstable readings, repeated points and failed checks prompt a retry.
The mapping handles swapped/reversed axes and the display's mounting rotation.

After calibration, the normal UI appears and button borders turn green while
touched. These are visual responses only: memory buttons do not store desk
positions and lift/lower do not move the motor. No PWM peripheral is started;
PWM, INa, INb and SEL0 stay low. The former ADC setup on PA1–PA3,
USART on PB6/PB7, and PA0 status-LED writes were removed because those pins have
different functions on this board.

Calibration is stored in bank 1, page 31 (`0x0800F800`–`0x0800FFFF`), the last
2 KB page of the STM32G431K8's flash. The linker limits firmware to the preceding
62 KB, including load images for initialized RAM data. Do not replace this
linker reservation when regenerating project files. The record includes a
version, dimensions, orientation, CRC and a final commit marker. Invalid or
incomplete records trigger calibration again. A normal boot only reads flash;
it does not erase or rewrite the record. Flash save errors are shown on screen;
that calibration remains usable in RAM until reset.

To recalibrate, hold the menu/gear button for two seconds. For recovery from an
incorrect mapping, hold any part of the screen during startup for two seconds,
then release and follow the targets. A full-chip erase also removes calibration;
selective firmware programming can preserve it. The record is tied to the
current display orientation, so changing that orientation triggers calibration.

The XPT2046 uses 1.172 MHz SPI (DIV128), with explicit CS guard time and correct
12-bit sample alignment. Display writes restore DIV16 (9.375 MHz).

Switch to this branch in your local Touch checkout, refresh the project in
CubeIDE, clean and rebuild, then flash the newly built ELF using the existing
STM32G431 debug configuration. Code regeneration is not required to test it.
The display module's hardware jumpers must route its signals as drawn in
`Display.kicad_sch`.

Run the host checks with Python 3 and GCC:

```sh
python3 tests/test_board_port.py
python3 tests/test_display_timing.py
python3 tests/test_touch_calibration.py
```

The host tests cover GPIO startup, SPI ordering/decoding, affine mappings,
calibration screen flow, persistence, interrupted record writes, flash errors,
button feedback and linker overflow protection. Syntax checks use the
repository's STM32 headers. A full ARM build and physical calibration tests
have not been run here. On the board, complete calibration, test the button
borders, then power-cycle and check that calibration is skipped. Check that
PWM and both direction outputs remain low throughout.
