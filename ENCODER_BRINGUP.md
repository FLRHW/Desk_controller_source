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

Open the gear menu and cycle NEXT to page 7, then select ENCODER TEST (after
SCREENSAVER). Motor PWM, INa, INb and SEL0 stay stopped throughout the view. No
movement command is issued on entry, ZERO, SCALE or BACK. Counting also runs
outside this view, independently of the manual motor command state.

| Field | Meaning |
| --- | --- |
| A / B | Instantaneous filtered logic levels; they can appear steady at speed due to display sampling |
| X4 | Both edges of both encoder channels are counted |
| COUNT | Signed decoded counts since firmware startup or the last ZERO |
| cnt/s | Signed count rate averaged over approximately 100 ms |
| REL cm | Signed relative centimetres calculated from COUNT and ENC SCALE |
| DIR | POSITIVE / NEGATIVE for the observed counter direction; STOPPED after 250 ms with no observed change |

POSITIVE/NEGATIVE deliberately do not claim raise/lower or clockwise/anticlockwise;
that relationship depends on the motor/encoder wiring and will be verified later.
REL cm is not an absolute desk height. It shows SET SCALE if no counts/cm value
has been configured, INVALID COUNT on a count fault, or OUT OF RANGE if travel
cannot be displayed. Travel uses checked 64-bit fixed-point arithmetic and two
decimal places, without floating point.

- ZERO atomically resets the software count/rate/fault at the sampled hardware
  position. The hardware timer keeps running, so later edges are retained. No
  flash is written, and no home/absolute position is established.
- SCALE opens the existing encoder-scale keypad. The diagnostic uses that menu
  draft immediately; use menu SAVE after leaving the view to persist it. Menu
  CANCEL discards the setting change as usual.
- BACK returns to the same settings page. Screensaver inactivity is suspended
  while observing this diagnostic; it resumes when leaving. The normal screens
  retain their configured screensaver behavior.

Values refresh without touch, around five times per second plus drawing time.
Only changed value regions are redrawn; the whole panel is not repeatedly cleared.

## Combined manual output test

MOTOR TEST is the final menu entry, on page 8. It combines the encoder readouts
with two 150 x 58 pixel RAISE/LOWER hold buttons. It uses the saved raise/lower
speed percentages, as the main screen does. Save any speed edits before entering
this test. The separate page-7 ENCODER TEST remains an output-inhibited observer.

The compact combined screen shows COUNT, cnt/s and REL cm, with A/B/X4 in the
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
produce an encoder direction different from the MCU command. No automatic
current/stall/no-progress or command-versus-encoder protection is enabled by this
view. Follow the separate motor bring-up procedure to test 0/100% duty, reversal
and stop signals. Stop the external motor before saving settings to flash.

## Test with the external on/off drive

1. Flash a successful clean build, power the board/encoder using the existing
   interface, and enter ENCODER TEST. Use the separate hardware to power the
   motor briefly; this board's motor driver remains unused for the test.
2. With the motor stopped, press ZERO. COUNT should be near zero and stable;
   cnt/s and DIR should settle to zero/STOPPED. Any continuing count drift while
   stationary is worth checking at TP12/TP13.
3. Run the motor briefly. COUNT should move consistently in one direction, cnt/s
   should become nonzero, and REL cm should change if ENC SCALE is configured.
   On power-off, coasting pulses are still counted. If the external drive can
   reverse, verify the count direction reverses too.
4. Probe TP12 and TP13 if needed: look for two phase-shifted signals. The screen's
   A/B indicators are snapshots and do not replace a scope waveform at speed.
5. When the mechanism can move a measured distance, calculate
   `counts/cm = abs(change in COUNT) / measured travel in cm`, then enter it in
   SCALE and save. For example, 210000 decoded counts over 10 cm is 21000 counts/cm.

The main screen still shows its existing 90 cm preview, and manual hold-to-run
retains its prior behavior. Actual height, reference/homing, limits, stall/current
protection and preset moves remain later stages.

## Validation

`tests/test_encoder.py` runs the real counter extension and TIM4/GPIO backend with
instrumented LL I/O and an independent ideal quadrature model. It checks x4 input
configuration, filtering, direction, counter wraps and reversal, atomic ZERO
without hardware reset, rate/idle indication, values beyond signed 32 bits,
SysTick wrap and checked travel conversion.

`tests/test_encoder_hmi.py` exercises the actual UI and count logic with pulses
changing without touch. It checks live signed values, relative travel, ZERO,
stay-awake behavior, SCALE editing/saving, large counts, drawing bounds, no
unintended flash writes and motor inhibition. Existing motor/UI/SPI/flash tests
remain applicable. `tests/test_motor_encoder_hmi.py` checks the combined view's
saved duty, applied-duty status, reversal/cancellation, invalid-sample stop,
ZERO/BACK gesture guards, slow drawing with fresh renewals, blocked-draw lease
expiry/recovery, external encoder independence and 0/100% duty. Host checks cannot replace the target ARM build and real
encoder waveforms.
