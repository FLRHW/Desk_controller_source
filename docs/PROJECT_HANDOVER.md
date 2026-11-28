# Desk controller firmware handover

Repository: FLRHW/Touch. Active branch: `driver`; draft PR #3 targets
`port/desk-controller`. Hardware: FLRHW/Desk_controller rev 1.1.0.
Implementation source: `bf83ca1be412fc83c376c09f2c0b7c80a69a7840` (2026-11-28).
Read SESSION_STATE.md for this delivery, evidence and bench steps. Update both
files after important changes/hardware tests; conversation history is not the
project record. DEVELOPMENT_HISTORY.md preserves superseded snapshots and
historical decisions; BACKLOG.md tracks pending firmware and hardware work.

## Architecture

- STM32G431K8T: 64-KB flash, 150 MHz from 20-MHz HSE; firmware must fit 62 KB.
  Last 2 KB at 0x0800F800 is the touch/settings journal, not firmware space.
- ILI9341 SPI1 mode 0, 8-bit MSB-first, 9.375 MHz; XPT2046 touch temporarily
  uses 1.172 MHz on the shared bus. Drain DMA/FIFO/shift tails before changing
  control lines or bus ownership. No framebuffer. DIV2 was out of spec; retain
  the corrected divisors in both source and .ioc. User estimated SCK at 50 ns
  high/50 ns low by eye, not a precision timing verification.
- TIM2 CH1/PA15: 15-kHz active-high PWM, ARR9999 at 150 MHz. PB5/PB4: VNH7070
  INa/INb; PA1 SEL0 follows the physically active high-side sense leg. Stops
  force PWM and direction inputs low (all-off, not active braking).
- TIM4/PB6/PB7 counts quadrature x4. SysTick 1 ms extends counts and supervises
  motor outputs. Motor/encoder/ADC use LL backends, existing HAL tick/flash.
- PA0/ADC1_IN1 senses CS through R10 2.2-kohm series, R11 820-ohm burden/filter.
  ADC: single-ended calibrated 12-bit, asynchronous 15 MHz, 247.5-cycle sampling,
  average 32 fresh samples (~0.55 ms). Bounded waits; interrupts remain enabled.
- `motor_control.c`: state machine, ramps, referenced position and protection.
  `motor_io.c`: GPIO/TIM2/ADC. `encoder.c`/`encoder_io.c`: acquisition/conversion.
  `hmi.c`: touch UI, drafts, teaching and stopped checkpoints. `device_settings.c`:
  integer-only bounds/parsing/theme/calibration model. `touch_calibration.c`:
  affine touch mapping and shared flash journal. No new build units or .ioc changes.

## UI and settings

Root four tiles: Height presets/UI across top; Motion control/Calibration below.
Submenus retain a common four-tile geometry (150x64, x4/166, y34/110); Back keeps
parent draft/page, root Cancel discards, Save validates/persists/applies and exits.
Single-page menus omit 1/1; * means unsaved settings. Numeric keypad rejects
invalid extra digits. Values right-align at x232, units start at x243.

UI: Colours/Theme/Screensaver/Sounds. Colours: Boxes/Text/Highlights/Values,
12 swatches in 3 rows x 4 columns; user-tuned F816 magenta/C81B violet retained.
Light/Dark preserves chosen colours except a foreground equal to the background
uses the opposite neutral. Screensavers: Blank/Bounce/Rain/Stars, 10–300 s.

Calibration: Height/Touch screen/Current height/Results. Motion page 1:
Speed profile, Directions, Current envelope, Mode. Page 2: Height limits,
Max run time, Calibration overrides, Diagnostics. Speed profile: Lower/Raise
speed, Ramp up time, Deceleration; Deceleration: Distance/Minimum PWM.
Diagnostics is one four-tile page: Motor test/Encoder test/Limit switch (PLANNED)/
Fault / Reset. Both tests now provide held Lower left/Raise right and Back only,
with left-justified COUNT/CURRENT/HEIGHT/PWM, live A/B/x4/status. Motor test
uses saved motion settings; an unsaved settings draft does not drive hardware.
Very long diagnostic counts show COUNT OVERFLOW instead of drawing off-screen.

Heights/presets are whole cm, 0–180; max>min, presets inside height limits.
After height teaching, height limits must also remain inside taught physical
travel; these are separate concepts. Encoder scale is 0.10–1,000,000.00 decoded
counts/cm in 0.01 steps. Do not multiply already-x4 counts by four again.
Motor and encoder direction flips are independent persistent flags. Encoder
scale/sign change invalidates absolute height; cosmetic edits preserve it.

## Motion, ramps and protection

Boot stopped. Three stable fresh touch readings authorize held motion. Release,
drag-off/invalid samples stop; fresh coordinates renew commands between display
regions. SysTick independently expires the 50-ms command/service lease. Reversal
waits 250 ms off, then two setup ticks before PWM. A fault/error handler stops
outputs. No cached-touch blind keepalive or automatic fault retry.

Ramp up time: 0–5 s in 0.1-s steps, default/migration 0 (disabled). User explicitly
selected starting from zero. Every actual start after setup, including manual,
preset, diagnostics/teaching jogs and reversal, ramps linearly in whole-percent
PWM from zero to logical direction cruise duty. Release/fault stops immediately.
Minimum PWM is an approach-only floor; it does not jump-start this zero-based
ramp. Duty is not measured/regulated speed; low PWM can fail to move a motor.

Preset distance deceleration: 0.0–180.0 cm in 0.1-cm steps; zero disables.
Span is min(ceil(distance_mm*scale_centi/1000), initial remaining counts).
Approach duty = floor + ceil((cruise-floor)*remaining/span), floor=min(MIN PWM,
cruise). MIN PWM 0–100%, step 1, default 0. Target crossing always stops. Short
moves decelerate over their whole travel. During overlap, actual duty is the
smaller of the time-ramp duty and position-approach duty. No forced boost.

Preset targets require a valid reference/scale/ADC, suitable nonzero duty and
valid target; already reached targets do not energize. Small overtravel may
return inward. Any raw touch cancels a preset through release. Home stays visible
with MOVING TO Mx / TOUCH TO STOP; manual holds show live cached height without
that hint. No periodic full-area erase/flicker for unchanged height text.

Target/soft bounds and encoder validity are checked each tick. Wrong-way retreat
from best count >=0.1 cm (minimum 4 counts) faults. No new best count for 1 s faults,
except that the deliberate startup ramp refreshes the progress timer; the 1-s
no-progress interval therefore begins after ramp-up finishes. Maximum preset
runtime is 1–3600 s, default 120, measured from command start including reversal/
setup/ramp. Manual/teaching holds are excluded from preset runtime/progress guards.

Current Point 3 per direction is the existing steady threshold, 0.1–5 A in 0.1-A
steps, active throughout motion. Points 1/2 remain PLANNED; envelope timing and
interpolation are deferred until the user measures actual current. Samples every
20 ms: >limit for 40 ms or >=2x on first valid sample stops/latches. Clipping or
100 ms without valid current during nonzero PWM faults; no extended inrush bypass.
Zero-duty ramp time is not driven-current time. Command lease/current protection
remain active while teaching. A changed encoder epoch during teaching faults.

Nominal current(mA)=round(raw*3300*1540/(4095*820)); K = 1540, VDDA3.3V and R11=820ohm
require independent validation. K varies especially at low current; ST sense
specifications cover 7–18 V but board rail is labelled S19V5. PWM winding current
is not supply-input current. Plausible stuck-zero sensing is not detected. Default
0.1 A is retained and can stop startup; do not silently raise it.

Home Reset requires a continuous valid 3-s hold. Successful acknowledgement hides
Reset immediately, then consumes contact until release; no movement resumes.
Fresh unclipped ADC and healthy encoder required. Clock/emergency or persistent
sensor faults refuse reset. It does not zero counts or repair an invalid reference.
Lease timeout also recovers on actual release. Flash failures remain separate.

## Two-point height calibration

User-approved decisions: linear zero-based ramp; keep valid existing limits and
presets, require corrections before calibration Save; bypass software height
limits only during explicitly held teaching while retaining current/lease/release
protections. There is no automatic seeking into an end stop.

Save motion settings first. Calibration / Height opens an explicit Cancel/Next
intro. Next invalidates the old persisted height before any jog, enters teaching
and disables screensaver. At LOW: held Lower/Raise, then HEIGHT enters the measured
whole-cm height. At HIGH: repeat, enter measured high height, then Next reviews.
Every HEIGHT capture requires 300 ms stationary counts (1500-ms bounded wait),
unchanged count/epoch during numeric entry and at Next. Moving afterwards clears
the entered endpoint. Counts continue accumulating between endpoints.

Require high>low within 0–180, healthy same encoder epoch, increasing signed counts
and delta<=2e9; reject negative polarity and return to teaching rather than silently
flipping it. User may cancel and change independent Encoder direction. Scale is
round((C_high-C_low)*100/(H_high-H_low)), stored in hundredths counts/cm, within
existing scale range. No extra x4 factor. Review ADJUST exposes Min/Max and M1–M3;
no silent clamping. Invalid limits/presets block Save.

Save preserves taught physical bounds and learned scale separately from active
manual scale. Config is first committed with invalid height, then a stopped
count/epoch-anchored high reference is installed and checkpointed. Retain edges
between endpoint capture and reference installation; power failure between the
two commits cannot restore a stale height. Cancel/fault/invalid/save failure does
not intentionally replace a previous learned calibration; height stays unknown
after a cancelled teaching run because the desk may have moved. Single-page
journal rollover still has its existing power-failure limitation.

Results shows taught Low/High and learned scale, with active calibration/manual
status. Calibration overrides displays ENCODER plus separate MAN/CAL and ratio
lines. Manual edit keeps learned scale but sets MAN; Restore cal restores learned
scale in the draft. Save of a changed scale clears height; set a measured current
height afterwards. No calibrated travel is invented for old firmware records.

## Height persistence and NVM

An incremental encoder needs a measured absolute reference. Current height opens
a whole-cm measured reference within height limits; configured scale required.
A dirty marker commits while stopped before normal movement. After stopping and
300 ms unchanged height, checkpoint once in 0.01 cm; clean boot restores it.
Interrupted movement leaves CHECK HEIGHT for confirmation. Failed marker writes
inhibit starts. No flash while outputs active; fresh held touch required after
flash. Movement/back-driving while unpowered cannot be tracked.

Config v15: DeviceSettings 64 bytes; original v14 prefix 52 unchanged. Ramp_up_ds at 52,
physical low/high at 54/56, cal_valid/scale_manual at 58/59, learned scale at 60.
Consumes former 12 padding bytes; record remains128 bytes, CRC112, commit last,
15 slots in same 2-KB page. v1–14 migrate ramp off/no learned calibration; earlier
migrations preserve palettes, directions, height/decel/minPWM/runtime appropriately.
Never interpret old padding as a new setting. Normal boot does not write.
Rollover erase is not power-fail atomic. Future extensions need a storage design;
there is no remaining padding before CRC. Downgrading firmware can ignore newer
records; do not assume rollback preserves all newer settings/checkpoints.

## Reported issue for the next firmware revision

2026-11-28: user reports numeric values flicker during height calibration while
labels/text remain stable. Exact flashed SHA not supplied. UI-06 tracks the fix;
inspect value-area clearing/redrawing and cache unchanged values while retaining
fresh-touch/motion protections. Root cause and fix are not verified. This is a
hardware observation of one issue, not general calibration/ramp validation.
Documentation recorded now; firmware correction deferred to the next revision.

Calibration review follow-up: show entered Low/High heights alongside learned
counts/cm before Save (UI-07, next revision). User believes Low=73 cm and M1=75 cm
yet saw M1 OUTSIDE LIMITS. This warning compares M1 to configured Min/Max; teaching
does not automatically replace those limits. Entered/saved values and flashed SHA
are unconfirmed. Display validation context without conflating physical travel
with configured height limits; no confirmed validation defect or fix yet.

Further next-revision requests: extend distance deceleration/minimum approach
PWM to configured height-limit approaches during held Lower/Raise as well as
presets (FW-07). Bound/release/fault stops override the floor; move-away commands
are unaffected by the limit behind them. Valid position is required; startup and
preset approach combine conservatively, teaching retains its explicit bypass.
Move Current height to Calibration overrides (UI-08; suggested Set current height)
without changing reference/NVM behavior. Swap current-envelope tiles to Lower
left / Raise right (UI-09), retaining each direction's settings/protection. These
are recorded requirements, not implemented or tested firmware changes.

## Important evidence and limitations

User previously validated touch/settings/calibration, signal outputs/encoder,
fitted-driver Lower/Raise, and (after 2bfc1cf) M2/M3 and height persistence. Earlier
flicker was confirmed repeated drawing; exact old M2/M3 generic rejection cause
was not isolated. Later layout/reset-release observations are not validation of
new protection, current accuracy or this calibration/ramp implementation.

Violet near-full-red sometimes looked blue; pure F81F appeared magenta. RGBSET
startup LUT programming was added; its hardware effect remains inconclusive.
Preserve the user's tuned palette unless asked to change it.

Current delivery has 22 passing host suites plus STM32-header syntax with host
intrinsic stubs. They exercise actual controllers/UI/storage with mocks. No ARM
compiler/target build/link or new hardware validation here. Actual62-KB image fit,
current accuracy, motion smoothness and stopping distance need CubeIDE/bench checks.
No ELF/BIN is supplied. Host linker guards prove the region constraint, not actual
firmware size. Encoder extension requires <32768 net counts/sample; external motion
while flash/debug stalls can lose counts, and electrical missed edges are not
universally detected.

Physical limit-switch inhibit, TVS/relay/diode hardware changes, timed/no-encoder
mode, automatic homing, active braking/holding, stopping-distance compensation,
full current envelopes and motor-generated sounds remain planned. Software height
and current thresholds are not safety-certified collision protection. Keep actual
hardware evidence separate from implementation and offline tests.
