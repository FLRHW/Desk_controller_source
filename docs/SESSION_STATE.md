# Current session state

Date: 2026-11-28. Repository FLRHW/Touch, branch `driver`.
Implementation source commit: `bf83ca1be412fc83c376c09f2c0b7c80a69a7840`.
A following documentation commit records this source; `git log -1` gives branch
tip. Parent was 600bed4b (documentation), source ac5099b9. Draft PR #3 targets
`port/desk-controller`; do not merge without the user's instruction.

## Latest hardware observation — next revision

On 2026-11-28 the user reports flickering values during height calibration;
labels/text remain stable. Exact flashed SHA was not supplied. Track as UI-06 in
BACKLOG.md: fix value rendering in the next firmware revision. Inspect repeated
value-area clearing/redrawing and cache unchanged values; root cause is not yet
verified. This observation does not establish calibration accuracy or complete
hardware validation. This update changes documentation only; no firmware fix or
new tests/build/CI were run.

Additional next-revision request: calibration review must display the entered Low
and High heights alongside counts/cm (UI-07), so incorrect entry is visible before
Save. User believes Low was73 cm and M1 was75 cm, but saw M1 OUTSIDE LIMITS;
exact entered/saved values and flashed SHA are unconfirmed. Source checks presets
against configured Min/Max, which remain separate from taught physical travel.
Expose the applicable configured bounds/preset value when diagnosing this warning.
No validation bug is confirmed; firmware changes remain deferred with UI-06.

Additional pending refinements (firmware unchanged):

- FW-07: existing deceleration distance/approach minimum PWM should also apply
  near configured Min/Max height, including held Lower/Raise. Stop at the bound;
  immediate release/fault stops retained. Apply only toward the approached limit,
  with a valid position, and combine with startup/preset approach using the lower
  duty. Teaching's explicit software-bound bypass remains separate.
- UI-08: move Current height from Calibration to Motion control / Calibration
  overrides; suggested wording Set current height. Retain the referencing action,
  immediate NVM save and all learned calibration/limits/preset settings.
- UI-09: swap directional envelope tiles to Lower left / Raise right, preserving
  directional current fields and shutdown behavior.

Documentation-only update; no firmware tests/build/CI run for these notes.

## Authorized scope and implemented changes

User authorized pending refinements, ramp-up and two-point height calibration.
Behavior choices explicitly confirmed: ramp from zero; keep valid height limits/
presets and require correction of invalid ones before calibration Save; teaching
held jog bypasses software bounds with current/lease/release protections retained.

- Overrides: vertically centred ENCODER, MAN/CAL on one line and ratio on the
  next; Restore cal/PLANNED centred. CAL now denotes a genuine learned result.
- Diagnostics: one four-tile page, no Next/1/1. Motor test top-left, Encoder test
  top-right, Limit switch/PLANNED bottom-left, Fault / Reset bottom-right. Short
  LIMIT SWITCH label leaves room for the centred PLANNED second line.
- Motor/Encoder test: left-justified COUNT/CURRENT/HEIGHT/PWM, values atx = 110;
  held Lower left/Raise right and Back, using saved settings. Same existing
  current/lease/reversal protections. Extreme count strings show COUNT OVERFLOW.
- Motion / Speed profile / Ramp up time is real:0–5 s, step 0.1, zero disables,
  default/migration off. Linear whole-percent PWM from zero after direction setup,
  every manual/preset/diagnostic/teaching/reversal start. Immediate stops retained.
- During presets, applied duty=min(time ramp, position decel). Existing Minimum
  PWM remains approach-only and never forces a startup boost. Preset no-progress
  timer refreshes during deliberate ramp, then permits1 s without progress.
  Current sensing/cutoff and command/service lease remain effective throughout;
  zero-duty ramp interval does not require a driven-current sample. Configurable
  preset total runtime still includes setup/reversal/ramp and excludes manual holds.
- Calibration / Height now teaches Low then High with held Lower/Raise and measured
  whole-cm entry (0–180), stationary endpoint snapshots, sign/epoch/scale validation
  and review. Missing scale is allowed for teaching; healthy ADC/encoder required.
- Review ADJUST exposes Min/Max/M1–M3. Existing valid values preserved; invalid
  ones must be explicitly corrected, not silently clamped. Save records physical
  travel independently of user height limits and computes learned counts/cm.
- Calibration / Results now shows physical Low/High, learned scale and active
  CAL/manual state. Manual encoder edit preserves learned scale and marks MAN.
  Restore cal restores learned scale in the shared draft; Save of changed scale
  clears height, so enter the measured current height again.
- Calibration invalidates old NVM height before first jog; cancelled/faulted/
  invalid runs preserve the previous learned calibration but need a new height
  reference. Successful Save first commits calibration with unknown height, then
  installs a reference anchored to the captured high count/epoch and checkpoints
  the actual stopped height. Power interruption between those writes stays unknown.
- Storage v15 grows settings 52->64 bytes by consuming the 12 old padding bytes;
  original 52-byte prefix, record 128/CRC 112/15 slots/2 KB page unchanged. v1–14 load
  with ramp off/no learned calibration; existing settings/palette/touch preserved.
  There is no padding left for further fields; plan storage extensions explicitly.
- No .ioc, pins, clocks, PWM frequency or source/build-unit list changes. No
  palette edits: user's F816/C81B remain. Earlier UI alignment, live home height,
  home-preserving presets, immediate Reset disappearance and max runtime retained.

## Verification evidence

All 22 Python/GCC host suites passed. New test_ramp_up.py and test_height_teach.py
exercise real motor ticks/settings/HMI/journal. Regression expectations updated
for actual new geometry/actions; old planned Ramp/Height paths are no longer used.

Covered: disabled/partial/full/restart/reverse ramp, min-PWM separation, preset
approach overlap/target stop,5-s ramp grace and subsequent stall, current/lease/
freshness during ramp, tick wraparound; taught ratio/ranges/polarity, soft-bound
bypass while teaching, current/lease cutoff, reference anchoring after extra edges,
actual Low/High touch/keypad jog sequence, blocking/correcting invalid limits,
Results/CAL badge, save/reboot/cancel/interrupted append/current fault, Encoder test
held jogging. Independently constructed v14 records with nonzero old padding
migrate correctly; ramp/calibration/manual/restore round-trip through v15.
All pre-existing display/touch/ADC/encoder/current/height/preset/reset/saver suites
passed. STM32/CMSIS/LL-header syntax passes using host-only atomic intrinsic stubs.

No ARM target compiler/link here; actual 62-KB firmware fit is unverified. No new
ELF/BIN or CI run. Host linker tests enforce the reserved-page constraint on test
images, not this firmware's actual linked size. User must Clean/Build in CubeIDE.
No new hardware validation; earlier reported basic movements/height persistence
and UI observations are historical, not evidence of current cutoff/calibration/
ramp accuracy. Do not label these new features hardware-tested.

## Known limitations / planned work

- PWM percentage is not regulated speed; ramp from zero may initially produce no
  movement. Startup minimum torque is not the deceleration floor. Bench tune.
- 1-s progress timeout after ramp can still reject very slow/coarse encoder motion.
- Nominal current scale 1540/820ohm/3.3V needs independent comparison. Default0.1A
  may trip startup. Plausible stuck-zero sensor is not detected. Point 3 alone is
  active; Points 1/2, time semantics and interpolation remain deferred until the
  user's measured motor-current shape is available. Do not settle them now.
- Calibration requires increasing signed count with height, whole-cm measured
  endpoints and stationary capture. Wrong sign requires cancelling and changing
  independent direction. It never automatically seeks or detects an end stop.
- Height is unknown after a cancelled teaching run. Movement while unpowered,
  lost encoder edges or flash/debug stalls can invalidate height accuracy.
- Single-page journal rollover is not power-fail atomic. Appends are CRC/commit
  protected; no unlimited storage space or firmware rollback guarantee.
- Timed mode/calibration, physical switch support, motor sounds and additional
  current-limit-specific UI policy remain PLANNED. Hardware TVS/relays/diodes
  also remain pending. See BACKLOG.md; no hardware repository changes made.
- HTML menu preview is older; firmware and these documents are authoritative.

## Next bench steps

1. Pull `driver`, refresh CubeIDE, Clean/Build and check linked image fits 62 KB.
   Preserve any local source palette edits; Debug artifacts are generated outputs.
2. Verify override centring/two-line MAN/CAL, four diagnostics tiles and PLANNED;
   Motor/Encoder test readouts align left; both held controls stop on release/drag.
3. Save Ramp up time initially short, probe PA15 PWM for zero-to-selected-duty
   progression; test both manual directions, release/restart/reversal and nearby
   presets. Try zero to restore old behavior. Check saved value after reboot.
4. Save motion/current/direction settings before teaching. Calibration / Height:
   Next, carefully jog to low endpoint, release, HEIGHT measured cm/OK, Next; jog
   high, HEIGHT measured cm/OK, Next. There is no software-bound stop during held
   teaching or automatic end-stop detection; current/lease remain. Use available
   physical protection and stopping margin, not a deliberate stall as reference.
5. On review, ADJUST invalid height limits/presets, Save; inspect Results and CAL
   source. Verify actual measured height/travel, both directions, nearby presets
   and reboot restore. Cancel one run and confirm prior calibration stays but
   height asks for a reference. Check manual override/Restore+Save invalidation.
6. Independently validate current in both directions, Point 3 cutoff, reset hold
   and release/fresh-command gates. Record actual results and exact flashed SHA
   here and in PROJECT_HANDOVER.md before claiming hardware validation.
