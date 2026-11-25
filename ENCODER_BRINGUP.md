# Encoder counting and external-motor test

Branch `driver` now counts the existing encoder inputs without requiring the
encoder model. This adds acquisition and a diagnostic view, not automatic height
control, homing or encoder-based motor protection.

## Hardware and counting

| Board signal | Probe point | MCU input | Timer channel |
| --- | --- | --- | --- |
| ENCa_filt | TP12 | PB6 AF2 | TIM4 CH1 |
| ENCb_filt | TP13 | PB7 AF2 | TIM4 CH2 |

These are the board's existing filtered signals, not new wiring assignments.
The schematic routes A/B through R12/R13 (2.2 kohm) with C23/C22 (1 nF) at the
filtered nodes, and C27/C26 (10 nF) on the encoder side. The firmware retains that
circuitry and configures both MCU pins as timer inputs, without internal pulls.

The [STM32G431 alternate-function tables](https://www.st.com/resource/en/datasheet/stm32g431r8.pdf)
assign these pins to TIM4. Encoder mode TI12 counts both edges of both channels:
one complete quadrature cycle produces four decoded counts. Input polarity is
non-inverted, with no input prescaling. The digital filter is ICxF=12 (eight
samples at fDTS/16, approximately 0.85 microseconds at this board's 150 MHz).
`Touch.ioc` describes the same pins, x4 mode, filters and 65535 period.

Hardware captures edges continuously while the foreground draws or waits for
touch. SysTick samples its 16-bit counter every millisecond and extends signed
modular differences into a signed 64-bit software count. Forward/reverse wraps
therefore do not reset the displayed count. Snapshots and ZERO use short critical
sections so a foreground read cannot tear a 64-bit value.

The extension requires fewer than 32768 net counts between samples. A half-wrap
ambiguity or software count overflow latches COUNT FAULT; ZERO clears it and
establishes a fresh reference. The timer cannot identify every missed/glitched
transition, and a longer interruption can alias a wrap without detection. Do not
save settings, erase flash or halt the debugger while evaluating count fidelity
with an externally powered moving motor. Normal foreground LCD activity leaves
SysTick running. Configuration's upper counts/cm bound is not a guarantee that
any corresponding encoder pulse frequency can pass the electrical/digital filters.

## Diagnostic screen

The former page-7 ENCODER TEST menu item is now DIRECTIONS. Its read-only purpose
was useful for testing an externally powered motor with this board's outputs
off. With the fitted driver, use page-9 MOTOR TEST: entering it leaves PWM off
until a deliberate held RAISE/LOWER command. External encoder motion is still
visible with no command held.

Motor Test shows COUNT, CURRENT (amps), REL cm, A/B/X4 and independent logical
motor/observed encoder status. The former count-rate row is used for current.
ZERO resets software counts/rate/fault while stopped, SCALE edits the normal
counts/cm draft, and BACK stops outputs before leaving. Fresh touch, reversal
wait and the command lease continue to apply.

DIRECTIONS has independent MOTOR and ENCODER toggles. MOTOR reverses physical
output polarity without swapping logical speed settings. ENCODER reverses future
count deltas/rate/direction, leaving the accumulated count unchanged, and clears
the rate window. Accept with OK then parent SAVE; BACK/CANCEL discard edits.
Counts increase for physical raising once the sign is configured correctly.
Relative travel is still not an absolute desk height or a homing reference.

## Combined manual output test

MOTOR TEST is the final menu entry, on page 9, first row. It combines the encoder readouts
with two 150 x 58 pixel RAISE/LOWER hold buttons. It uses the saved raise/lower
speed percentages, as the main screen does. Save any speed edits before entering
this test. The independent MOTOR/ENCODER direction settings are on page 8,
first row; ENC SCALE is on page 8, second row. DECEL DISTANCE and MIN PWM affect only preset
moves; the manual test retains its selected constant PWM duty.

The compact combined screen shows COUNT, CURRENT and REL cm, with A/B/X4 in the
header. The status line distinguishes applied output (for example PWM RAISE 25%)
from observed encoder direction (ENC POS/NEG/IDLE). START/WAIT show zero applied
PWM during direction setup or reversal. Motor faults show the release/reset
instruction. The screen stays awake, and updates continue while a button is held.

Commands require three valid same-button samples at least 10 ms apart. Release,
drag-off, invalid samples and leaving the view stop output. A direct RAISE-to-LOWER
slide uses the existing 250 ms reversal interval. The independent 50 ms command
lease and release/fresh-press timeout recovery remain active. Large screen clears
and SCALE editing happen stopped. During live drawing, the UI polls fresh touch
coordinates between value regions; it never renews from a cached held position.

ZERO is dimmed and cannot execute during a running, starting, reversing or faulted
motor state. It requires a fresh stable tap begun while the MCU command is
stopped; dragging from a movement button onto ZERO cannot reset the count. SCALE
and BACK likewise require their own stable tap. They stop outputs before editing
or returning. ZERO's guard refers to this MCU's command, not to an externally
powered motor, whose actual movement remains independent.

With the driver absent, holding RAISE/LOWER only generates signals to probe at
PA15/PB5/PB4/PA1. The external drive still controls actual motor movement and may
produce an encoder direction different from the MCU command. Current shutdown is now active for MCU-driven manual commands. Preset-only
progress/wrong-sign guards are not applied to an independently powered motor.
External motion still needs separate control. Follow the separate motor bring-up procedure to test 0/100% duty, reversal
and stop signals. Stop the external motor before saving settings to flash.

## Test with the external on/off drive

1. Flash a successful clean build, power the board/encoder using the existing
   interface, and open MOTOR TEST without holding RAISE/LOWER. Use separate hardware to power the
   motor briefly; this board's motor driver remains unused for the test.
2. With the motor stopped, press ZERO. COUNT should be near zero and stable;
   encoder direction should settle to IDLE. Any continuing count drift while
   stationary is worth checking at TP12/TP13.
3. Run the motor briefly. COUNT should move consistently in one direction, and REL cm should change if ENC SCALE is configured.
   On power-off, coasting pulses are still counted. If the external drive can
   reverse, verify the count direction reverses too.
4. Probe TP12 and TP13 if needed: look for two phase-shifted signals. The screen's
   A/B indicators are snapshots and do not replace a scope waveform at speed.
5. When the mechanism can move a measured distance, calculate
   `counts/cm = abs(change in COUNT) / measured travel in cm`, then enter it in
   SCALE and save. For example, 210000 decoded counts over 10 cm is 21000 counts/cm.

The main screen requires a measured reference (tap SET HEIGHT) before first
preset use. Clean stopped-height checkpoints survive reboot; an interrupted move
requires confirmation instead of automatically trusting its last saved height. Current cutoff and referenced soft limits are active;
see MOTOR_BRINGUP.md. ZERO/sign changes invalidate that absolute reference;
relative diagnostics remain available without it. Automatic homing and physical
limit switches remain planned.

## Validation

`tests/test_encoder.py` runs the real counter extension and TIM4/GPIO backend with
instrumented LL I/O and an independent ideal quadrature model. It checks x4 input
configuration, filtering, direction, counter wraps and reversal, atomic ZERO
without hardware reset, rate/idle indication, values beyond signed 32 bits,
SysTick wrap and checked travel conversion.

`tests/test_directions_hmi.py` checks all four independent saved direction
combinations, both cancellation levels, reboot and actual motor/encoder signs. Existing motor/UI/SPI/flash tests
remain applicable. `tests/test_motor_encoder_hmi.py` checks the combined view's
saved duty, applied-duty status, reversal/cancellation, invalid-sample stop,
ZERO/BACK gesture guards, slow drawing with fresh renewals, blocked-draw lease
expiry/recovery, external encoder independence and 0/100% duty. Host checks cannot replace the target ARM build and real
encoder waveforms.

