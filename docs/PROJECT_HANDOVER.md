# Desk controller firmware handover

Repository: FLRHW/Touch. Active branch: `driver`; draft PR #3 targets
`port/desk-controller`. Hardware schematics: FLRHW/Desk_controller, rev 1.1.0.
Read this and SESSION_STATE.md before continuing. Keep both synchronized with
committed source after significant changes, design decisions and hardware tests;
conversation history is not the sole project record.

## Architecture and requirements

- STM32G431K8T, 64 KB flash, 150 MHz from 20 MHz HSE. Code/data images must fit
  62 KB; the last 2 KB at 0x0800F800 stores touch calibration/configuration.
- ILI9341 SPI1 mode 0, 8-bit MSB-first, 9.375 MHz; XPT2046 touch temporarily uses
  1.172 MHz on the shared bus. Drain DMA/FIFO/shift-register tails before control
  line or bus ownership changes. No full framebuffer.
- LL motor/encoder/ADC backends, existing HAL tick/flash infrastructure. TIM2 CH1
  on PA15 is 15-kHz motor PWM; PB5/PB4 are VNH7070 INa/INb; PA1 SEL0 follows the
  physically active high-side sense leg. PB6/PB7 TIM4 capture x4 quadrature.
  SysTick samples/extends encoder counts and runs motor supervision every 1 ms.
- First boot calibrates touch, with persistent affine mapping and menu recovery.
  Large hit areas, bounded numeric keypad, aligned values/units, independent
  box/text/highlight/value colours, Light/Dark and four screensavers are present.
  Palette RGB565 values directly match a 3-row/4-column grid. The user's tuned
  magenta F816/violet C81B were pushed in 2aa8f662 and are retained.
- Menu: M1, M2, M3, Screensaver, Min height, Max height, Lower current, Raise
  current, Lower speed, Raise speed, Screen calibration, UI colours, Directions,
  ENC scale, Motor test. Two large entries per page (eight pages).
- Currents: independent logical raise/lower 0.1–5.0 A in 0.1-A steps. Heights and
  targets: whole cm, 0–180, max > min, each preset within min/max. Duty 0–100% is
  not regulated speed. Scale 0.10–1,000,000.00 decoded counts/cm, step 0.01,
  explicitly marked configured; do not multiply an already x4 scale by four.

## Manual motor and independent directions

Boot stopped. Three stable fresh readings authorize a manual hold. Release,
drag-off, invalid samples and entering other screens stop PWM and both inputs.
SysTick expires a 50-ms command lease, latching release-to-retry; a direction
change waits 250 ms off, then two setup ticks before PWM. Core fault/error
handlers stop outputs. Foreground LCD work never blindly renews cached touches.

Motor and encoder reversal are independent persistent flags. Physical motor
inversion preserves logical duties/status/current limits and reverses sense-leg
selection appropriately. Changing it stops and preserves the reversal guard.
Encoder inversion accounts for pending old-sign edges and preserves accumulated
counts before reversing future deltas. Local Back/parent Cancel discard drafts;
parent Save applies/persists. Both default Normal on older configurations.

## Height reference, soft bounds and presets

Incremental counts cannot establish absolute height at power-up. Tap SET HEIGHT
on the main screen while stopped and enter a measured whole-cm height within
limits; configured scale is required. This writes RAM only. Main height shows
encoder-derived cm to one decimal; preset progress shows two decimals.

Reference count/height/encoder epoch define an absolute coordinate. Encoder ZERO,
encoder-sign change, scale change/unconfiguration or reboot invalidate it.
Cosmetic changes preserve it. Bounds changes recompute thresholds. Referenced
manual moves obey min/max; unreferenced manual holds remain available for setup.
Losing a referenced encoder during movement faults instead of silently dropping
soft limits. ZERO is separate from referencing and is guarded while stopped.

M1/M2/M3 stable taps start automatic moves on release. Missing reference, invalid
scale/target/position, unavailable ADC, zero required duty or motor fault prevents
starting. Motion uses the logical saved duty and stops on the first target-count
crossing; reaching the target requires no direction correction. Any raw touch
stops a preset, even with invalid coordinates, and is consumed through release.
Dragging away from a memory tap cancels it. Screensavers do not interrupt motion.

Preset renewal runs only in Motor_Service foreground calls. SysTick independently
checks target/soft bounds, the 50-ms service/command lease, encoder validity,
no new best count for 1000 ms, wrong-direction retreat from best count by at least
0.1 cm (minimum four counts), and 120000-ms total run time. These faults stop and
latch; they never infer an end-stop height or automatically reverse. The progress
timeout may reject unusually slow/coarse encoder systems and needs bench tuning.

Stopping de-energizes outputs; there is no active holding, slow approach,
stopping-distance compensation or reverse correction. Actual accuracy includes
encoder quantization and mechanical coasting. Reserve measured stopping margin
inside physical travel; a wrong reference/scale/sign or missed edge can invalidate
software height. Physical end switches, automatic homing and calibrated collision
supervision remain future work. Software is not safety-certified protection.

## Current acquisition and shutdown

Motor Test shows COUNT, CURRENT (amps), REL cm, A/B/X4, logical motor/encoder
status, large held Raise/Lower and guarded Zero/Scale/Back. Settings drafts do not
change active speeds/current limits until parent Save. Current on PA0 ADC1_IN1
comes from U3 CS through R10 2.2-kohm series, with R11 820-ohm burden and filtering.
These values were checked against Servomotor_interface.kicad_sch.

MotorIO_CurrentInit owns ADC1/ADC12, single-ended calibrated 12-bit, async 15 MHz,
247.5-cycle continuous conversion. Average 32 fresh samples (~0.55 ms); EOC burst,
calibration and enable waits are bounded. Acquisition never masks interrupts.
Allow 10 ms after direction setup; discard readings across changed drive state.
Nominal conversion uses VDDA 3300 mV and VNH7070AS K=1540. OFF/NO DATA/CS LIMIT
represent inactive/unavailable/clipped readings, not fabricated numbers.

Motor_Service samples every 20 ms in both manual views and presets. Current
above the logical saved threshold continuously across valid samples for 40 ms
latches OVERCURRENT; >=2x threshold trips at the first valid sample. Clipping
trips CURRENT SENSE immediately. SysTick stops if active drive has no fresh valid
current for 100 ms, even if foreground keeps renewing commands. No long inrush
blanking, constant-current regulation or auto-retry is implemented. Protection
faults require reset after investigation; only lease timeout recovers on release.
Timing constants are exposed in motor_control.h.

The same nominal estimate feeds display and thresholds; it needs independent
measurement before loaded use. K varies substantially at low current; ST's sense
table covers 7–18 V, while the board rail is labelled S19V5. ADC clipping is not
classified as a specific driver fault. A sensor stuck at plausible zero is not
detected. Default 0.1 A is retained and may trip on startup; deliberately configure
appropriate measured limits rather than silently raising them. PWM motor winding
current differs from supply input current. See MOTOR_BRINGUP.md and ST datasheet.

## Persistence and known limitations

Version 10, 36-byte settings, two independent direction flags appended after the
legacy 32-byte prefix. Record size 128, CRC offset 112, commit marker last. Older
versions 1–9 default flips Normal and preserve settings/calibration through prior
colour-index/count-scale migrations. No new persistent format for preset motion:
references are intentionally lost on reboot; no periodic position flash writes.

Journal has 15 slots in a single reserved page. Rollover erase is not power-fail
atomic. Normal boot reads without writing. Saves happen with MCU motor outputs
stopped; external motion during flash/debug stalls can still lose counts.
Signed 16-bit extension requires fewer than 32768 net counts between samples;
half-wrap/overflow faults do not detect all missed-edge/electrical failures.

## Evidence and continuation

User confirmed touch/calibration/settings, manual signal outputs and encoder
operation. On 2026-11-25 the fitted driver was reported to run from Lower/Raise;
this predates current shutdown, referenced presets and the new direction/current
readout changes. These new functions are implemented and offline-tested, not yet
hardware-validated. No calibrated accuracy or loaded protection claim is made.

Historical display issue: near-full-red violet sometimes appeared blue. Pure
F81F looked magenta. RGBSET startup LUT programming was added before this work;
its effect is still not conclusively confirmed. User's custom palette is kept.

Host tests exercise actual state machines, timing, UI, flash migrations, ADC LL
setup and pixel streams with instrumented I/O. They do not replace an ARM target
build/size check, scope captures, current comparison or stopping-distance tests.
See SESSION_STATE.md for committed implementation, checks and next bench steps.
