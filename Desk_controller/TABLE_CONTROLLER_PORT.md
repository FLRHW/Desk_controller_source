# Table_Controller display-only port

## Hardware mapping
Derived from U10 pad nets in supplied Table_Controller.kicad_pcb and STM32G431K8Tx LQFP32 pinout.

PA0 MOT_CS (held high); PA1 SEL0 (held low); PA2 TCH_IRQ input pullup; PA3 TCH_CS (high idle); PA4 DISP_DC; PA5 SPI1_SCK; PA6 SPI1_MISO; PA7 SPI1_MOSI; PA8 DISP_RST; PA9 DISP_CS; PA10 BOT_filt; PA11 USB_DM; PA12 USB_DP; PA15 INa (low); PB4 PWM (low); PB5 INb (low); PB6 ENCa_filt; PB7 ENCb_filt.

## Scope and cautions
- This port is display-only. No motor commands or motion handling have been implemented.
- The supplied Touch.ioc belongs to a different pinout and **must not be regenerated** over these hand-modified files. It is retained as an upstream reference, not an accurate board configuration.
- The original ADC, TIM2 and USART1 init calls were disabled to avoid pin conflicts. USB remains as in the source project, but is not validated on this PCB.
- No physical PCB or ARM compiler is available in this environment. This project is not hardware-tested or confirmed to compile.
- Verify boot straps, power supplies, display voltage and SPI signals before flashing. Test with the motor driver disconnected or otherwise prevented from moving.

Project renamed to **Desk_controller** (.project, .cproject, .ioc, debug launch files and root folder).
