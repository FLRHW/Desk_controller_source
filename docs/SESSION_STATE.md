# Current session state

Date: 2026-11-25. Repository: FLRHW/Touch. Active branch: `driver`.
Implementation commit: 625f46fcad6dc1a8c3a1c1c37b474485d7078061.
Base: 2bfc1cfb25139e8baad1f403af51c813a2c91975 (height NVM/flicker/preset fixes).
Published tip is the documentation-only child of this implementation;
`git log -1` identifies that final documentation commit. No source changes
follow the implementation in this session's published update.

## Hardware evidence

The user now confirms M2/M3 moves and height persistence work after 2bfc1cf.
Earlier manual Lower/Raise with the fitted driver, touch/calibration/settings
and encoder counting were reported functional. This establishes basic preset/
restore behavior, not precise final height, all interrupted-write/move cases or
current cutoff accuracy. The exact earlier generic M2/M3 rejection cause was
not isolated; inward-limit recovery and specific start diagnostics are retained.

The newly added deceleration has no hardware results yet. Height flicker fixes
are source/regression verified; the latest user did not explicitly confirm them.

## Implemented this session

- Added DECEL DISTANCE immediately after RAISE SPEED: page 6, first row. Range
  0.0–180.0 cm, step 0.1; 0.0 disables. Numeric keypad bounds/unit cm, local Back,
  parent Cancel and parent Save follow other settings. Default/migration is off,
  preserving previously tested behavior until explicitly enabled.
- Sixteen entries, still eight two-row pages: M1, M2, M3, Screensaver, Min height,
  Max height, Lower current, Raise current, Lower speed, Raise speed, Decel
  distance, Screen calibration, UI colours, Directions, ENC scale, Motor test.
  Directions is page 7 second row; ENC scale/Motor Test page 8 first/second rows.
- M1/M2/M3 capture their logical direction's programmed cruise duty at start.
  The ramp span is min(configured distance rounded up to encoder counts, total
  initial move distance). Remain at cruise outside the span; inside use
  ceil(cruise_duty * remaining_counts / span_counts) on every motor tick (1 ms).
  Short moves therefore decelerate throughout their whole travel, starting at
  programmed duty. Zero distance preserves constant duty. Manual holds and
  Motor Test are unchanged. Motor/encoder reversal stays independent.
- Example: 20 -> 50 cm, D=5 cm, programmed 50% PWM. Output stays 50% through
  45 cm; at 46/47/48/49 cm it is 40/30/20/10%, then off at target crossing.
  Lowering uses the same remaining-distance profile with the lower cruise duty.
- Whole-percent rounding retains >=1% before the final edge, with no hidden
  higher creep/torque floor or automatic boost. All target/soft-limit, touch,
  encoder-validity/wrong-way, no-progress, current, lease and run-time guards
  remain. Ramp math uses 64 bits; no flash, waits or drawing run in the tick.
- Persistence version 12, 48-byte settings: prior 44-byte prefix, saved height,
  flags, calibration, colours and independent directions are preserved. New
  uint16 distance in mm + reserved zero occupies old padding. Versions 1–11
  default deceleration to off; version-11 saved height remains valid. Record
  size 128, CRC offset 112, same flash page/15 slots. Deceleration edits do not
  invalidate height. No GPIO/clock/Touch.ioc changes.

## Offline verification

All 16 host suites pass with -Os. New test_deceleration.py exercises actual
motor/encoder logic at the requested 20-to-50/5-cm points, lowering, short moves,
zero/off, coarse resolution, independent physical flips, unchanged manual duty,
64-bit products beyond 32-bit range and stall/lease/clipped-current guards inside
the ramp. It also navigates the actual menu/keypad and tests units, range/input
filtering, Save/reboot, both cancellation levels and height preservation.

Settings migration tests include version-11 nonzero padding defaulting the new
field off while retaining saved height/directions. Existing settings/palette/
calibration/NVM interruption, height persistence/flicker, manual motor, current/
ADC LL, encoder, display pixel/timing and screensaver suites pass. Menu navigation
fixtures were updated to the new row positions. STM32/CMSIS/LL-header syntax and
git diff --check pass. No ARM compiler is installed here: target build/link and
62-KB image fit remain for local verification.

## Known limits / next bench steps

1. Pull `driver`, refresh CubeIDE, Clean/Build and verify image size before
   programming. Confirm existing saved height/settings remain and D=0 retains
   prior behavior. Set DECEL DISTANCE to 5.0 (OK, then parent Save) to try the
   user's example with an appropriate current limit and controlled travel.
2. Probe PA15 PWM or compare motion at known remaining distances. Verify cruise
   until 5 cm remain, decreasing duty in the zone, target stop and both directions.
   Try a shorter-than-D move and D=0; touch-to-stop must remain immediate.
3. This is a position-linear PWM ramp, not feedback-controlled linear velocity.
   Load/friction/encoder resolution/inertia determine physical speed and final
   accuracy. Low duty may lack torque, causing the 1-s no-progress fault before
   the final height. Do not bypass that guard; record bench results and decide
   whether a configurable approach floor or velocity loop is needed.
4. Current conversion still assumes VDDA 3.3 V/R11 820 ohm/K=1540; independent
   current/threshold calibration remains pending. Default 0.1 A can trip startup;
   a plausible stuck-zero sensor is not detected. Protection faults latch until
   reset after investigation; command timeout alone clears on release/new press.
5. Clean stopped positions save after 300 ms quiet and restore on normal boot.
   Interrupted motion requires CHECK HEIGHT confirmation; unpowered/back-driven
   motion cannot be tracked. Flash writes remain stopped-only. Single-page
   journal rollover is not power-fail atomic; append safety does not remove this.
6. No active holding/braking, stopping-distance compensation, automatic homing,
   physical switch inhibition or calibrated anti-collision. Preset guards and
   current accuracy need hardware evidence; basic M2/M3 success is not validation
   of these safeguards. Update both handover documents with new bench findings.
