# Current session state

Date: 2026-11-25. Repository: FLRHW/Touch. Active branch: `driver`.
Implementation commit: 93de110f84059e3d5b1553df67a6e7e438fc6975.
Base: 2aa8f662854956e30e212106e3c4670ce8d4262d (user's pushed palette tuning).
The branch tip is the documentation-only child of this implementation commit;
`git log -1` identifies that final documentation commit. No source changes follow
this implementation in the published session update.

## Implemented

- Exact requested menu order: M1, M2, M3, Screensaver, Min height, Max height,
  Lower current, Raise current, Lower speed, Raise speed, Screen calibration,
  UI colours, Directions, ENC scale, Motor test. Eight pages, two large rows each.
- Existing independent motor/encoder flips and current diagnostic retained.
  User's F816 magenta and C81B violet retained exactly from 2aa8f662.
- Current shutdown enabled for main manual holds, Motor Test and presets using
  logical-direction saved limits. Fresh sampling every 20 ms; >limit for 40 ms
  or >=2x limit at first valid sample latches OVERCURRENT. Clipping or 100 ms
  without valid active-drive sensing latches CURRENT SENSE. Existing 10-ms CS
  startup settling remains. No long inrush blanking/current regulation added.
- Absolute height reference: tap SET HEIGHT while stopped, enter measured whole
  cm within limits after configuring ENC scale. RAM-only reference; no flash
  position writes. Main height displays encoder-derived cm to 0.1; preset screen
  shows 0.01. Encoder ZERO/sign/scale changes and reboot require re-referencing.
- M1/M2/M3 tap/release moves to saved targets with saved duty/current limits.
  Missing reference, scale, required speed, ADC or valid bounds/fault state
  prevents starting. First target-count crossing stops outputs. Any raw touch
  cancels and is consumed through release; dragging off a memory tap cancels it.
- Referenced manual/automatic moves stop at soft min/max; losing a referenced
  encoder faults. Presets add wrong-way retreat (0.1 cm/minimum four counts),
  no best-count progress for 1 s and 120-s run-time guards. Target/soft-bound/
  progress/run-time checks run in SysTick; preset renewals only in foreground.
  Existing 50-ms lease, direction dead time and fresh manual touch rules remain.
- All protection faults require reset after investigation. Only lease timeout
  clears on a true release/new press. Saving settings does not clear a fault.
- Persistence remains version 10 / 36-byte settings / 128-byte journal slots;
  calibration and all saved settings migrate as before. No hardware-pin/clock
  changes in this update; Touch.ioc unchanged from ADC-current implementation.

## Offline-tested

All 14 host suites pass with -Os. Added test_motion.py and test_presets_hmi.py:
actual M1/M2/M3 UI and keypad, reference requirement/loss, target crossings even
without foreground service, current thresholds in both directions and motor
flips, debounce/latching, clipped/failed sensing, UI stall lease, progress/wrong
sign/120-s run time, epoch invalidation, soft bounds and millisecond wrap.
UI tests also cover raw-invalid-coordinate touch stop, held-stop consumption,
drag cancellation and no reference/preset flash writes. Existing display pixel/
SPI timing, touch/calibration, settings migration/journal/keypad/palette/themes,
manual motor, ADC LL configuration and screensaver tests pass. Palette tests now
use the user's actual committed F816/C81B values.

STM32/CMSIS/LL-header syntax checks pass with no warnings for changed firmware
and ADC/calibration integration. git diff --check passes. No ARM target compiler
is installed here: target compile/link, actual 62-KB flash usage, execution timing
on the MCU and all new hardware behavior still require local verification.

## Hardware evidence

User confirmed fitted-driver Lower/Raise operation before these changes. Earlier
touch/calibration/settings and encoder counting were reported functional.
Independent direction flips, the ADC current readout/current shutdown and these
referenced presets have not yet been hardware-validated. The local palette was
successfully committed/pushed by the user (2aa8f662). Prior RGBSET LUT addition
has not been conclusively validated as solving intermediate-colour perception.

## Known problems / limits

- Nominal current sensing is not calibrated. Low-current K variation, VDDA/R11
  tolerance and actual supply matter; ST's sense table covers 7–18 V but the rail
  is labelled S19V5. A plausible stuck-zero sensor is not diagnosed. Default
  0.1 A is retained and may trip immediately; configure from measured motor data.
- No active holding/braking, slow approach, stopping-distance compensation or
  reverse correction. Mechanical coasting and count resolution affect final
  height; reserve stopping margin inside physical travel. A coarse/slow encoder
  may hit the conservative 1-s progress guard (timings in motor_control.h).
- Absolute position is intentionally unknown after power loss. Wrong measured
  reference/scale/sign or missed pulses can make software limits wrong. Physical
  end switches, automatic homing and calibrated anti-collision are not implemented.
  The MCU command lease is not an independent hardware watchdog.
- Single-page flash journal rollover remains non-atomic across power loss.
  External movement during flash/debug stalls can still lose encoder fidelity.

## Next steps

1. Pull `driver`, refresh CubeIDE, Clean/Build. Verify target build/link and flash
   boundary before programming. Source palette edits are now committed; do not
   reapply old palette stashes. Preserve generated Debug outputs separately if
   they block a pull; do not add them to feature commits.
2. Compare Motor Test current with an independent motor-current measurement in
   both directions. Select appropriate saved limits/speeds, verify cutoff/latch
   at a suitably low load, release behavior and reset-required fault messages.
   Current limits use committed settings: leave settings with Save before testing.
3. Configure measured decoded counts/cm and independent directions. While stopped,
   tap SET HEIGHT and enter measured height. Confirm upward movement increases
   the displayed height and that reference is lost after reboot/encoder ZERO.
4. With controlled unobstructed travel, set nearby M targets and try each. Check
   target crossing, actual coast distance, soft limits, raw touch-to-stop, stalled
   encoder, wrong-direction counts and loss of current sensing. Record actual
   thresholds/stopping distances and outcomes in both handover documents.
5. Tune only from bench evidence. Next designs: measured approach/stopping control,
   physical end-switch inhibition/homing, calibrated current gain and obstruction
   supervision. Do not infer home from a current or progress fault.
