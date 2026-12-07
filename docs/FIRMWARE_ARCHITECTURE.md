# Desk controller firmware – architecture and design

This guide explains the current firmware at a high level: what owns each job,
how movement is started and supervised, and why the main boundaries exist.
It describes the implemented controller, including the encoder direction and
progress checks used by manual jogs and automatic travel.

## 1. What the controller does

The board converts user requests into supervised motor movement. Inputs come
from either a resistive touchscreen or USB; position normally comes from a
quadrature encoder. The motor driver provides current feedback, and two physical
switches identify the ends of travel.

The controller owns the meaning of Raise, Lower, a requested height, working
limits, fault recovery and calibration. The PC is a remote user interface:
it sends requests and displays status.
The main movement screen is called **Home**. It shows height and movement status,
with Raise/Lower, M1–M3 and access to settings. The current PC interface reproduces
these movement controls; settings and calibration are operated on the board.
The PC does not generate PWM, calculate a separate movement trajectory or replace
the board's protections.

```mermaid
flowchart TD
    Touch["Touch acquisition"] --> UI["Local screen and input logic"]
    UI --> Display["Display drawing and SPI transfer"]
    UI --> Motion["Motion decisions and supervision"]
    USB["USB requests and status replies"] <--> Motion
    Position["Encoder counting and height calculation"] --> Motion
    Monitor["Current monitoring and switch status"] --> Motion
    Motion --> Output["Motor GPIO, PWM and ADC access"]
    UI <--> Store["Settings and calibration storage"]
```

These blocks are software responsibilities. Local screen logic interprets touch
and chooses visible content; the display driver sends that content to the panel.
Encoder tracking and the saved height reference produce the current height.
Current monitoring and switch decoding supply protection information. Motor I/O
writes the control pins and timer registers that drive the external VNH7070AS;
the driver IC itself is hardware, not a firmware module.

## 2. Bare-metal execution, with two kinds of work

There is no RTOS and no collection of independent application threads.
`main()` initializes the board and enters `hmi_main()`. The HMI runs Home,
settings, calibration and diagnostics through ordinary C loops.

The important distinction is between **foreground work** and **interrupt work**:

| Context | Responsibilities | Why here? |
| --- | --- | --- |
| Foreground | Touch interpretation, menus, USB command execution, motor service, height checkpoints and sound sequencing | These operations coordinate user interaction and persistent changes. |
| SysTick, every 1 ms | Motion state/safety supervision, encoder extension and watchdog progress indication | Safety checks continue while the display or foreground is occupied. |
| TIM6, every 250 µs during ordinary drive | Start one current conversion and advance a requested stop taper | Sampling and taper steps do not depend on UI polling speed. |
| ADC completion | Process the individual conversion with its acquisition-time drive tag | Detect current/clipping without waiting for a foreground block of samples. |
| TIM2 update during sound | Alternate motor polarity and terminate at complete bipolar periods | Waveform timing must not depend on drawing or menu loops. |
| Display DMA / USB interrupts | Move display bytes and receive/transmit USB data | Peripheral transfers proceed separately from application interpretation. |

UI waiting is cooperative. The local `ui_delay()` helper services USB, sound and
watchdog refresh around short waits. This lets menus remain responsive to status
requests and cancellation without allowing remote motion on a commissioning page.

Interrupts do not draw menus or save flash. Short critical sections protect shared
snapshots and ownership changes. Peripheral code still contains some blocking
waits; this is not a claim that every operation is asynchronous or has a proven
worst-case execution time. The watchdog is the final recovery layer for a stall.

## 3. Startup and hardware resources

Startup follows this order:

1. HAL establishes the basic platform and tick support.
2. Early safety initialization forces PWM, INA, INB and SEL0 low, then starts
   the independent watchdog.
3. Clock setup establishes the 150 MHz system clock and peripheral clocks.
4. GPIO, display DMA/SPI and USB are initialized, followed by motor and encoder.
5. The HMI loads saved configuration, establishes the available reference and
   presents any required recovery or touch-calibration screen.

Starting the watchdog before crystal/peripheral waits means a stuck startup wait
cannot silently leave the firmware hung indefinitely. Initializing the motor
module does not itself command movement.

| Resource | Use |
| --- | --- |
| TIM2 | Ordinary motor PWM at 15 kHz, or the sound waveform; exclusive ownership |
| TIM4 | Hardware quadrature encoder counting, X4 decoding |
| TIM6 | Ordinary-motion current sampling and stop-taper schedule |
| ADC1 | Motor current-sense input |
| SPI1 / display DMA | ILI9341 communication; SPI clock is 150 MHz / 16 = 9.375 MHz |
| USB FS CDC | Framed commands and telemetry over a virtual serial port |
| IWDG | Independent watchdog, nominally 2 seconds |
| Final 2 KiB flash page | Settings, calibration and height journal |

The code deliberately mixes STM32 HAL and LL. HAL supplies parts of platform,
USB and flash support; LL/direct peripheral access provides explicit timer,
GPIO, encoder and ADC control. This avoids rewriting a working USB stack while
keeping timing-critical motor behaviour visible in the application code.

## 4. Requests, motion states and output ownership

The motion controller separates the **requested action** from the **physical
output state**. A request is not permission to energize immediately: fault,
reference, target, switch, current-readiness and ownership checks still apply.

```mermaid
stateDiagram-v2
    [*] --> Stopped
    Stopped --> Starting: Accepted request
    Starting --> Moving: Setup complete
    Moving --> Stopping: User stop
    Stopping --> Stopped: PWM reaches zero
    Moving --> Stopped: Target or bound reached
    Moving --> Reversing: Opposite request
    Reversing --> Starting: Outputs off and delay complete
    Starting --> Fault: Protection trip
    Moving --> Fault: Protection trip
    Stopping --> Fault: Protection trip
    Fault --> Stopped: Healthy reset accepted
```

This is a conceptual view of the actual STOPPED, STARTING, RAISING, LOWERING,
REVERSING, STOPPING and FAULT states. A fault can latch before a permitted short
stop taper has physically finished; logical fault state does not imply zero
output at that exact instruction.

Manual motion requires repeated renewal from a freshly validated held control.
Automatic target travel is retained by the controller and renewed through
`Motor_Service()`. Both depend on foreground progress: a 50 ms command/service
lease prevents an old request from remaining active if application servicing stops.
A reversal first removes drive and enforces a 250 ms direction-change interval;
normal direction setup has a 2 ms guard.

Ramp-up applies to manual and automatic starts. Deceleration reduces the requested
duty as the desk approaches an automatic target or configured height boundary.
A minimum PWM floor avoids commanding an approach duty below the motor's useful
range; it is capped at the selected cruise duty. These are duty profiles, not
closed-loop speed regulation or a guarantee of a particular mechanical speed.

Automatic travel has a separate proportional run-time budget. The configured
full-travel time refers to Max height minus Min height. The move receives its
fraction of that time, plus 10% margin and ramp allowance; setup/reversal waits
do not consume its active-motion budget. In encoder mode, both preset travel and manual jogs check progress and wrong-way
displacement. Wrong-way displacement beyond the greater of approximately 0.1 cm
or four decoded counts latches WRONG DIRECTION; no new best count for one second
after ramp-up latches NO PROGRESS. Home displays the fault and a held-reset button.
Repeated command renewal does not reset the displacement baseline or progress timer.
The checks also work on a manual jog without an absolute height reference.

Motor Test bypasses those two inferences and configured software height bounds,
including approach deceleration, so incorrect encoder signs cannot prevent a
diagnostic reversal. The title row says HEIGHT LIMITS OFF in the configured Values colour. Raw
count/current/height/PWM readings share one column; A/B input bits and encoder
state occupy a separate right-hand column. Labels use Text and readings use
Values. X4 is omitted because hardware decoding is fixed. Physical end switches and current protection stay active.
Leaving that screen stops drive and removes the bypass. Teaching retains its dedicated commissioning path, and timed operation
cannot infer real movement from encoder counts. Current, switches, leases and
emergency protections remain active. The configurable proportional run-time budget
remains a preset policy; it is not added to ordinary manual jogs.

### Example PWM profile

![Example ramp-up, cruise and deceleration](images/motion_profile.svg)

Here the target is50 cm, deceleration distance 5 cm, cruise duty 50%, ramp-up 1 s and
minimum approach duty 20%. Deceleration begins at 45 cm. The ramp starts at zero;
the approach floor does not force a jump to 20% at startup. The plotted height uses
an illustrative motor model solely to place the phases on a time axis. Firmware
commands PWM duty; actual speed depends on the motor, load and mechanism.

## 5. Position, calibration and timed mode

TIM4 counts qualified transitions on both encoder channels in hardware. Software
extends its 16-bit counter into a signed 64-bit position by sampling modular
differences. This assumes fewer than 32,768 net counts between samples; an exactly
ambiguous half-wrap and a 64-bit accumulation overflow latch an encoder fault.
A sampled counter alone cannot identify every violation of that rate assumption.

The setting is **decoded counts per centimetre**: the X4 multiplier is already
included. The configured scale must not be multiplied by four again.

A height reference pairs a known height with an encoder count. Subsequent height
is that reference plus count displacement divided by scale. Encoder snapshots
also carry an epoch: reinitialization, zeroing or sign changes invalidate old
relationships rather than silently reusing their count origin.

Two-point calibration measures count displacement between two operator-entered
heights and derives the scale. Calibrated physical endpoints are retained
separately from the working Min/Max limits. Presets must lie within the working
limits. Manually setting current height changes the position anchor; it does not
repeat the two-point scale measurement. An encoder-scale override is an explicit
commissioning change, not an ordinary preset edit.

**Timed mode is a distinct, unfinished-accuracy operating mode.** It estimates
height using accumulated applied duty × time and separately learned raise/lower
travel integrals. Guided calibration includes profile verification. A changed
cruise speed, ramp or deceleration profile requires recalibration before M1–M3
can be used again. An unambiguous physical end switch can anchor the estimate.
Without encoder feedback, the estimator cannot prove that commanded movement
actually occurred; load variation and drift remain development concerns.

## 6. Current monitoring and stop priorities

Current is a protection input, not a feedback loop that continuously regulates
PWM to a current setpoint. The nominal conversion uses a 620 Ω sense resistor,
VNH7070 ratio K = 1540 and 3.3 V ADC reference. Motor current is estimated as:

`current = ADC voltage × 1540 / 620 Ω`

Each direction has a piecewise-constant, three-stage envelope. Point 1 and Point 2
have end times measured from excitation start; Point 3 is the steady ceiling.

![Example three-stage current ceiling](images/current_envelope.svg)

For this example, Point 1 permits 4.0 A until 50 ms, Point 2 permits 2.0 A until 250 ms,
and Point 3 holds 1.2 A thereafter. Both times are measured from the same excitation
start, rather than Point 2 specifying a further 250 ms. These are selected limits,
not a prediction of actual motor current.

Four freshly acquired samples form the ordinary-motion mean, about 1 ms at the
250 µs schedule. Changing stages resets the averaging history so an earlier stage
does not dilute the next limit. Current-sample freshness is supervised separately.

Point 1 can be configured Unlimited, and there is an explicit development setting
for startup clipping bypass during that first interval. Unlimited current and
clipping bypass are separate policies; neither is silently applied to sound.

| Stop reason | Intended electrical response |
| --- | --- |
| Manual release, user Stop/touch cancellation, USB session loss | Linear PWM reduction over 50 ms |
| Maximum automatic run time | Fault latches, with a 50 ms reduction where allowed |
| Ordinary-motion overcurrent | Fault latches, with a 1 ms reduction where allowed |
| Active ADC clipping/sense failure, emergency, relevant end switch and other hard-stop conditions | Immediate output shutdown |
| Automatic target or working bound crossed | Output shutdown; approach deceleration occurs beforehand |

The 1 ms and 50 ms tapers use TIM6 steps, maintain direction and continue safety
supervision. A harder condition can truncate a taper. Fault reset acknowledges a
healthy stopped state and clears the latch; it never replays an old command.
A retained Last fault snapshot is diagnostic history, not proof of an active fault.

## 7. Sounds share the motor, not the motion trajectory

Notifications use the tested two-polarity bipolar waveform. The sound engine
exclusively owns TIM2 while playing and restores normal motor PWM configuration
before releasing it. Foreground service advances notes and 30 ms gaps; timer
interrupts generate polarity timing. Ordinary motion and stop requests take priority.
Normal note termination occurs at a complete bipolar period; emergency cancellation
is immediate. A latched fault does not get bypassed to play a fault melody.

There are three playable events: prohibited action, successful settings save and
successful target arrival. Their requests are event-driven, not repeatedly generated
by polling an unchanged invalid/fault condition. UI → Sounds selects mute, an
independent current ceiling and one shared duty percentage for all notes.

Each ADC conversion is tagged with the drive state **when acquisition starts**.
An active-drive sample that completes after shutdown still belongs to active drive;
clipping protection remains effective. Off-state clipping is handled separately.
No entire overlapping acquisition block is discarded. Sound sampling chains
individual ADC conversions at its own cadence; it is not the ordinary-motion
250 µs sampling schedule. Sound and motion use different averaging/trip policies.

## 8. Persistence and interrupted movement

Touch calibration and device settings share an append-only journal in the final
2 KiB flash page. A record contains format information, calibration/settings,
a CRC and a final commit marker. Loading accepts a valid committed record rather
than trusting a partially programmed slot.

Before movement, the foreground preparation path records a **dirty height marker**
while outputs are stopped. After movement and a quiet interval, it writes a clean
stopped-height checkpoint. It does not write on every encoder pulse or every UI
poll. Flash writes are excluded while ordinary drive or sound is energizing the
motor, and display transfers are allowed to finish before flash operations.

For example: the desk is saved at 74 cm, marks that reference dirty, then moves
toward 84 cm. If power fails at 79 cm, the stored 74 cm is not silently treated as
an exact current position. On restart, movement stays off and the user is prompted
to check/re-establish height; timed mode retains its explicit stale-estimate policy.
If the move instead stops normally and is checkpointed, that stopped height can
be restored after a normal power cycle.

CRC/commit validation protects append operations, but **single-page rollover is
not fully power-fail atomic**. If the page fills, erase is required before writing
its replacement. Power loss in that gap can lose all settings/calibration. Dirty
position handling does not remove this separate storage limitation.

## 9. USB control and desktop behaviour

USB CDC transports framed semantic commands with sequence/session checks.
The receive callback copies/frames data; foreground `DeskUSB_Poll()` executes
commands and invokes the same motion paths used by the display.

The PC sends one request and waits for its reply before sending the next. The
firmware has space to hold one waiting command and one reply being transmitted.
It must keep the reply bytes unchanged until the USB peripheral has finished
sending them. USB sometimes needs an additional empty packet to mark the end of
a transfer; the firmware waits for that too before reusing the buffer. This
prevents a later reply from corrupting an earlier one. An uncertain acknowledgement
never causes an automatic movement retry.

ACQUIRE creates remote ownership; valid renewals maintain its separate 300 ms
lease. STATUS reads alone do not renew motion. JOG/PRESET/TARGET preparation marks
position dirty before drive, then rechecks link/cancellation state. The board must
be on an eligible Home screen; local touch revokes remote ownership and consumes
that touch before local movement can start.

The GUI must keep renewing a preset while inactive or minimised. For a manual jog,
release or focus loss sends Stop and ends renewal. Closing the GUI, unplugging USB
or losing keepalives ends remote movement. Reconnection restores telemetry and
requires a fresh movement command. DTR wakes/holds the display awake, but opening
a port alone does not authorize movement. See [USB_PROTOCOL.md](USB_PROTOCOL.md)
for the wire format and exact command contract.

## 10. Watchdog, memory and design tradeoffs

The independent watchdog is nominally 2 seconds, driven by its own oscillator.
Only foreground service refreshes it, and only after the completed SysTick path
has advanced a progress counter. Interrupts continuing while foreground is hung
are insufficient; foreground looping without safety-tick progress is also
insufficient. After expiry, outputs initialize low and a local watchdog notice
requires acknowledgement. No prior command is automatically resumed.

The STM32 has 64 KiB flash and 32 KiB RAM; 2 KiB flash is reserved for persistence.
The verified build consumes 63,296 of 63,488 application bytes and 25,016 RAM bytes,
including linker heap/stack reservation. This drove choices such as fixed-size
protocol buffers, integer/fixed-point calculations, -Os/LTO and a compressed font
expanded once into RAM. There is no full-screen framebuffer. Display DMA does
not imply that the entire graphics interface is non-blocking.

The motion controller decides what action is allowed and when to stop. The motor
I/O module performs the actual GPIO, timer and ADC operations. Keeping these jobs
separate makes the hardware-specific code easier to inspect and lets automated
checks supply simulated inputs while running the real control decisions. A
simulated encoder can, for example, be made to count backwards or stop counting
without physically rewiring a board. Physical measurements are still needed to
check electrical timing and mechanical behaviour.

## Source map

| File | Main responsibility |
| --- | --- |
| [main.c](../Core/Src/main.c) | Startup and clock/peripheral configuration |
| [hmi.c](../Core/Src/hmi.c) | Local screens, calibration flow, draft settings and height preparation/checkpoints |
| [motor_control.c](../Core/Src/motor_control.c) | Motion states, target supervision, current envelopes, faults and sound sequencing |
| [motor_io.c](../Core/Src/motor_io.c) | Driver GPIO, timers, ADC, taper steps and sound waveform |
| [encoder.c](../Core/Src/encoder.c), [encoder_io.c](../Core/Src/encoder_io.c) | Logical count tracking and TIM4 hardware boundary |
| [device_settings.c](../Core/Src/device_settings.c) | Defaults, validation, numeric fields, themes and calibration settings |
| [touch_calibration.c](../Core/Src/touch_calibration.c) | Touch transform, record validation/migration and flash journal |
| [desk_usb.c](../Core/Src/desk_usb.c) | USB framing, sessions, command execution and telemetry |
| [watchdog.c](../Core/Src/watchdog.c) | Early output safety, IWDG initialization and supervised refresh |
| [stm32g4xx_it.c](../Core/Src/stm32g4xx_it.c) | Interrupt entry points |
| [ILI9341_driver.c](../Core/Src/ILI9341_driver.c), [touch.c](../Core/Src/touch.c) | Display and touch access |

[Project README](../README.md) · [Release notes](RELEASE_NOTES.md) ·
[Engineering handover](PROJECT_HANDOVER.md)
