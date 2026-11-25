# Motor driver: manual operation, direction setup and current diagnostics

Branch `driver` starts from `port/desk-controller` commit
`cc12a0b0bc6f38549d39aaaf9171c6d559daff7d`, retaining the UI, calibration,
settings and screensavers. The user reports the fitted driver operates correctly
from main Lower/Raise controls. The latest independent flips and ADC current
readout are offline-tested and still need board validation. Closed-loop motion
control is not implemented.

## Steps implemented

| Development step | Status in this branch |
| --- | --- |
| 1. Hardware interface | MCU pins and VNH7070 pin functions checked; TIM2 CH1 on PA15, 15 kHz active-high PWM |
| 2. Motor state machine | Stopped, starting, raising, lowering, reversing and fault; boot stopped |
| 3. Manual operation | Hold main LIFT/LOWER or combined-test RAISE/LOWER for saved duty; release, drag-off or invalid samples stop output |
| 4. Signal verification | User confirmed PWM/direction and later fitted-driver Lower/Raise operation |
| 5. Encoder acquisition / relative conversion | TIM4 hardware x4 counting and live diagnostics implemented; absolute height still pending |
| 6. Limits, current protection and movement supervision | Not implemented; the independent command-expiry stop is present |
| 7. Height reference and preset motion | Not implemented; M1/M2/M3 remain feedback-only |

The saved speed percentages now set PWM duty independently for raising and
lowering. They are not measured or regulated motor speeds. The height remains
the existing 90 cm preview. Current limits, height limits, encoder counts/cm and presets
remain saved configuration; none is enforced against real motor movement yet.
See [ENCODER_BRINGUP.md](ENCODER_BRINGUP.md) for testing the encoder using an
external encoder testing and the combined Motor Test. The main height remains
a preview and does not use encoder feedback yet.

The encoder scale is now 0.10–1,000,000.00 decoded counts/cm in 0.01 steps,
shown as ENC SCALE / cnt/cm. Existing rev/cm records become NOT SET while their
other settings and calibration are retained. The new value must be explicitly
entered and saved for relative travel; closed-loop height control is still pending.
Physical TOP/BOT inputs are not used for motor inhibition in this stage.
Manual motion still requires operator supervision; these firmware protections
are pending.

## Combined test screen

Page 8 MOTOR TEST adds held RAISE/LOWER controls beside live encoder information.
The saved speeds set PWM duty; the displayed applied duty is zero throughout
setup and reversal. Commanded output and observed encoder direction are shown
separately because an external supply still determines physical movement during
the original driver-absent test. Page 7 now contains DIRECTIONS; the encoder-only
entry was replaced. Motor Test works with the fitted driver as well.

The combined view renews commands only after fresh valid touch samples, polling
between LCD value regions. It retains the command lease, release/drag-off stop,
reversal interval and fault recovery. ZERO requires a fresh tap begun stopped and
cannot be activated by dragging a motion contact onto it. SCALE/BACK stop outputs
before their action. See ENCODER_BRINGUP.md for the screen controls.

## Current protection design (not implemented yet)

The existing raise/lower current settings remain stored configuration. Overload
protection, a no-progress/stall detector and a fast severe-overcurrent cutoff
serve different purposes. A higher stall-current threshold cannot be reached if
current regulation already caps the current below it. A single current threshold
can support several responses when combined with timing and encoder progress;
separate thresholds are useful only with a defined priority/time response.

The proposed next stage is independent overload and timed no-progress faults,
with current helping classify the event. Startup allowance must be tuned for
stall detection without masking severe overcurrent. A stall can indicate an end
stop, an obstruction or another failure, so it should stop/latch a fault rather
than establish a new height reference. No automatic reversal is proposed here.
Actual thresholds need measured startup/loaded behavior and calibrated sensing
against the fitted driver and actual mechanical load. See [TI's stall-detection brief](https://www.ti.com/lit/ab/slvafq3/slvafq3.pdf)
and [VNH7070AS current-sense specifications](https://www.st.com/resource/en/datasheet/vnh7070as.pdf).

## Driver interface

Hardware: Desk_controller rev 1.1.0. The MCU net assignments and U3 pin functions
were checked against the repository schematics. The driver's symbol is VNH7070;
the matching pinout and behavior are specified in ST's
[VNH7070AS datasheet, DocID028088 Rev 5](https://www.st.com/resource/en/datasheet/vnh7070as.pdf).
See Table 3 for pins, Table 8 for PWM frequency, and Table 11 for the truth table.
The device supports PWM up to 20 kHz; this implementation uses 15 kHz. Its
standby-exit recommendation is direction first, then PWM after 20 microseconds.
The controller waits two SysTick counts after setting direction (at least about
1 ms with a 1 ms tick) before enabling PWM.

[STM32G431 datasheet](https://www.st.com/resource/en/datasheet/stm32g431c8.pdf)
alternate-function tables assign PA15 AF1 to TIM2 CH1. APB1 timer clock is
150 MHz, prescaler 0 and ARR 9999, giving 10000 timer counts per period.
`Touch.ioc` has the same channel, period and initial compare of zero.

| State | PA15 / PWM | PB5 / INa | PB4 / INb | PA1 / SEL0 |
| --- | --- | --- | --- | --- |
| Stopped, boot, ordinary menus, calibration, screensaver | Low | Low | Low | Low |
| Preparing raise | Low | High | Low | High |
| Holding LIFT | Configured raise duty | High | Low | High |
| Preparing lower | Low | Low | High | Low |
| Holding LOWER | Configured lower duty | Low | High | Low |
| Reversal waiting interval | Low | Low | Low | Low |
| Fault | Low | Low | Low | Low |

Raise/lower are logical conventions. Actual mechanical direction depends on the
motor wiring and must be confirmed later. SEL0 selects the active high-side's
sense channel, including when MOTOR is reversed. PA0/ADC1 now samples CS for
the diagnostic current readout.
Stopped means the VNH7070 all-off/standby combination, not active braking. PWM is
forced low before either direction input changes. At 0% duty no direction is
asserted; 100% is a continuous high level while the button is held.

## Timing and stopping

A movement command requires three consecutive valid touch readings on the same
movement button. Each subsequent valid reading renews a 50 ms command lease.
Release, movement outside that button, an invalid coordinate reading or entering
a modal screen stops output before drawing UI feedback. The next motor-loop
iteration follows a 10 ms delay plus touch acquisition and any small border draw;
measure actual release-to-low latency on the board rather than assuming a fixed
physical stop time.

SysTick checks command expiry every millisecond independently of foreground
LCD/SPI work. If no valid command arrives for 50 ms, it forces PWM/directions low
and latches a timeout fault. Holding a button cannot restart from that fault:
release contact and press again. The UI shows RELEASE TO RETRY. Other motor
faults show MOTOR FAULT: RESET and require reset. SysTick itself must still run;
this is not a hardware watchdog or protection against every CPU/interrupt failure.

Changing direction requires a nominal 250 ms interval with all outputs low,
followed by the direction setup interval. The timing uses unsigned differences
and is tested across tick wraparound. Releasing while waiting cancels the pending
start. Repeated stop commands do not postpone or bypass the original interval.

Motor access shared between foreground and SysTick uses brief interrupt-masked
sections. PWM generation is hardware TIM2, not software bit-banging. Duty changes
use compare preload and do not restart each period. Stops disable the timer
channel and restore PA15 as a driven-low GPIO, including from 100% duty.

Ordinary menus, calibration, flash saves and screensavers start with the motor
stopped. MOTOR TEST is an explicit manual-control exception inside settings.
Screensavers can start only in the stopped state. Wake contact still cannot
activate motion. Error_Handler, NMI and the Cortex fault handlers request an
emergency stop before entering their existing loops. Reset starts again with
low GPIO latches; hardware pulls determine pin levels before firmware takes over.

## Probe without the driver installed

Use board ground as the scope reference. Probe the MCU side first, then the
corresponding empty U3 pads if the series components are fitted:

| Signal | MCU pin | Empty U3 pad |
| --- | --- | --- |
| PWM | PA15 | 11 (`PWM''`) |
| INa | PB5 | 3 (`INa'`) |
| INb | PB4 | 6 (`INb'`) |
| SEL0 | PA1 | 14 (`SEL0''`) |

Signals pass through the board's input networks, so compare MCU and U3-pad edges.
Expected logic levels at MCU pins are approximately 0/3.3 V.

1. Reset with no touch. Confirm all four signals stay low during initialization,
   calibration (if needed) and normal idle operation. Also reset while holding
   the screen: calibration recovery must not command PWM.
2. Save raise speed 25% and lower speed 75%. Hold each movement button. Confirm
   the direction and SEL0 table above, and direction becoming valid before PWM.
3. PWM period should be approximately 66.67 microseconds (15 kHz). At 25%, high
   time is about 16.67 microseconds; at 50%, 33.33 microseconds; at 75%, 50
   microseconds. Check 0% stays low and 100% stays high only while commanded.
4. Trigger on PWM stopping when the finger releases or slides out of the button.
   Record release-to-low latency. Both direction inputs must subsequently be low.
5. Move directly from LIFT to LOWER while keeping contact. Check the stopped
   interval is approximately 250 ms before the opposite direction is prepared,
   then the setup delay before PWM. Release during that interval: no later pulse
   should appear.
6. Open settings, run calibration, let each screensaver start, and wake over a
   movement button. All should leave motor outputs stopped except an explicit
   RAISE/LOWER hold in MOTOR TEST. A second deliberate
   press after waking can command motion.

To test the independent lease on hardware, temporarily block foreground code
for longer than 50 ms while leaving SysTick enabled (for example a deliberate
HAL_Delay in the main touch loop in a disposable test build). Do not use a
normal debugger halt as a substitute: it can stop SysTick too. The host tests
already exercise a blocked foreground and require a fresh press after timeout.

## Build and tests

The Debug configuration uses size optimization (`-Os`) with debug symbols (`-g3`).
The unoptimized `-O0` firmware exceeds the 62 KB application region; keep the
last 2 KB reserved for persistent calibration/settings. Optimized debugging may
step less predictably or omit some variables. Both the CubeIDE C/C++ settings
and tracked Debug C make fragments select `-Os` so regeneration retains it.

After pulling a build-settings change, close/reopen the project (or restart
CubeIDE), clean/rebuild all files, and program only after the link succeeds.
Check compiler command lines show `-Os`. A clean build is needed to replace old
`-O0` objects; an incremental build can leave a mixture of optimization levels.
Refresh the project, clean/rebuild and program the new ELF. No CubeMX code
regeneration is needed. Motor_Init lives in main's USER CODE block and owns the
TIM2 setup and GPIO gating. If regenerating, preserve the existing flash-page
reservation and verify generated TIM2 CH1 still has zero initial pulse and no
automatic start. The two motor source files are also included in the tracked
Debug make fragment/object list; CubeIDE managed builds can regenerate these.

Run with Python 3 and host GCC:

```sh
python3 tests/test_encoder.py
python3 tests/test_encoder_hmi.py
python3 tests/test_motor_encoder_hmi.py
python3 tests/test_motor_control.py
python3 tests/test_motor_hmi.py
python3 tests/test_board_port.py
python3 tests/test_display_timing.py
python3 tests/test_touch_calibration.py
python3 tests/test_settings.py
python3 tests/test_screensaver.py
```

The motor tests execute the actual controller and hardware backend with
instrumented LL I/O, and the actual HMI/controller with scripted contacts. They
check startup, PWM registers and ordering, duty changes, clock guards, reversal,
0/100% behavior, lease expiry, emergency faults, release acknowledgement, invalid
touches, drag-off, blocked touch acquisition and tick wrap. Existing UI/flash/SPI
checks remain applicable. Host syntax checks use the repository's STM32 headers.
A full ARM build and physical waveform tests have not been run here.


## Current readout and direction settings

See [BOARD_PORT.md](BOARD_PORT.md#direction-setup-and-measured-current-driver-branch)
for the two independent flip flags, save/cancel semantics and ADC scaling.
Motor Test replaces the cnt/s row with current in amps, retaining counts and
relative travel. Current is diagnostic only; it does not implement overload,
stall/end-stop detection or software current limiting. Compare readings with a
meter/bench supply before using the estimate as a protection input.

Hardware check for this change: set low suitable duty, confirm actual Raise,
flip MOTOR only if logical Raise moves down, then Save. Confirm both commands
and release stopping. Independently flip ENCODER only if actual upward movement
reduces COUNT/REL cm, then Save and verify both directions. Reboot and recheck.
Observe CURRENT in both directions and compare with an independent measurement;
check OFF after stopping. Do not confuse desk supply current under PWM with
motor winding current: the selected high-side sense measures the latter.
