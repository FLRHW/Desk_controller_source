# Current session state

Date: 2026-11-25. Repository: FLRHW/Touch. Active branch: `driver`.
Implementation commit: ccc36e2f3b3052265177d2038f188feef2862701.
Base: 966abcb4aab79f039c2a46e2a32fc0ed16321cc0 (current shutdown/preset update).
Published tip is the documentation-only child of the implementation above;
`git log -1` identifies that final documentation commit. Source matches this
implementation; earlier motor/preset implementation was 93de110f.

## User hardware report and diagnosis

On 966abcb the user reported flickering SET HEIGHT and referenced height values,
and M2/M3 rejected with PRESET NOT STARTED / CHECK SETTINGS/ADC, including after
editing M2. The 200-ms unconditional height blank/repaint is confirmed in source.
The exact hardware start-rejection cause is not established: current height,
bounds, speeds and M1 behavior were requested but not yet supplied. Source also
had a blanket rejection of any current position outside min/max; coasting beyond
a bound could strand the next inward move. That path is fixed and tested.

Earlier evidence: fitted driver operates from manual Lower/Raise; touch,
calibration/settings and encoder counting were reported functional. This does
not validate current accuracy/protection, preset accuracy or the changes below.
No new hardware results for this update yet.

## Implemented fixes

- Main height rendering caches formatted text, scale and colours. Unchanged
  SET HEIGHT/CHECK HEIGHT/numbers cause no LCD writes. Equal-width new values
  overwrite glyph backgrounds without first clearing the entire region. Preset
  progress similarly avoids a full-region blank for every changed value.
- Measured height is saved immediately to NVM; moved height is checkpointed once
  outputs are stopped and the encoder-derived height is unchanged for 300 ms.
  Normal boot restores the clean 0.01-cm checkpoint without asking every time.
  After upgrading from older records, enter height once because it was not saved
  by that firmware. Existing calibration/settings/colours/directions survive.
- Before referenced movement, save a dirty marker with outputs stopped. A failed
  marker inhibits motion. A later clean checkpoint clears it. Interrupted moves
  show CHECK HEIGHT at next boot and prefill the last saved value for measured
  confirmation; they never silently restore an uncertain exact position. Motion
  while unpowered/back-driven is not observable by this incremental encoder.
- Flash writes are stopped-only, not periodic during motion; manual touch is
  freshly sampled after marker writes, and service freshness is renewed after
  slow flash operations. Failed writes are throttled. Repeated idle polling,
  an already-reached preset or a manual hold against a soft bound does not
  repeatedly write dirty/clean records.
- Settings opened before checkpoint completion merge current position metadata
  before Save rather than restoring a stale draft. Encoder ZERO, scale changes
  or encoder-sign changes invalidate the saved reference; cosmetic changes keep it.
- Start errors now identify the actual condition: missing reference/scale, ADC
  not ready, zero raise/lower speed, invalid target, busy motor or latched fault.
  A position slightly outside a software bound can move inward to a valid target;
  outward movement remains inhibited. An already-reached target needs no ADC/PWM.
- Persistence version 11, 44-byte settings. Legacy 36-byte prefix retained;
  height/valid/dirty/reserved fields occupy formerly unused padding. Records stay
  128 bytes, CRC offset 112, commit marker last, same reserved flash page/15 slots.
  Versions 1–10 migrate to unknown height; arbitrary legacy padding is never read
  as a saved position. No pin/clock/Touch.ioc changes in this update.

## Offline verification

All 15 host suites pass (-Os). New test_height_persistence.py exercises actual
HMI, storage and motor code: stationary redraw counts, clean reboot restore,
manual/preset checkpoints, interrupted moves, failed marker preventing PWM,
flash-off guard, fresh release/hold across slow flash, soft-bound wear prevention,
stale settings-draft merge, saved-scale invalidation and interrupted checkpoint
appends at every flash word. Motion tests cover inward recovery beyond both
bounds and exact ADC/zero-speed errors. Settings tests include version-10 padding
migration and invalid height metadata. Existing motor/current/encoder/ADC,
calibration, menu/palette/themes, display timing/pixels and screensavers pass.

STM32/CMSIS/LL-header syntax checks and git diff --check pass. No ARM compiler
is installed in this environment: target compile/link, 62-KB image fit and MCU
execution timing remain for local verification. These fixes are offline-tested,
not hardware-validated. Target protection/accuracy claims remain unverified.

## Remaining limitations

- Position journal shares a single reserved page with calibration/settings.
  Appends are commit-last/CRC checked, but page-erase rollover is not power-fail
  atomic. More stopped-height updates mean more journal use; stationary polling
  does not consume records. External motion during flash/debug stalls can lose
  counts; a 300-ms quiet period assumes the mechanism has finished coasting.
- Current thresholds use nominal VDDA 3.3 V/R11 820 ohm/K=1540. Compare actual
  motor current independently; low-current ratio and actual supply affect it.
  Default 0.1 A may trip startup. A plausible stuck-zero sense signal is not
  detected. Protection faults require reset after investigation; only command
  timeout clears on release/new press.
- No active holding/braking, approach deceleration, stopping-distance compensation,
  automatic homing, physical switch inhibition or calibrated anti-collision.
  Counts/scale/reference errors and mechanical coast affect preset accuracy.
  Preset guards remain 1-s no-progress, 0.1-cm/minimum-four-count wrong retreat,
  120-s total run and 50-ms foreground lease. These need bench validation/tuning.
- Intermediate display colour perception remains unresolved historically; the
  earlier RGBSET LUT addition was not conclusively validated. User's committed
  F816/C81B palette values are preserved.

## Next bench steps

1. Pull `driver`, refresh CubeIDE, Clean/Build, verify the 62-KB firmware boundary
   and program. Enter measured height once on this upgrade; wait at least 300 ms
   after stopped motion before a normal power cycle. Confirm no stationary flicker
   and restored height without SET HEIGHT after the next normal boot.
2. Try nearby M1/M2/M3 targets with controlled travel. If rejected, record the
   exact new error and current height/min/max/speeds. Confirm inward recovery
   after small overtravel and touch-to-stop; measure coast/stopping distance.
3. Confirm manual and preset final heights persist. Check scale/sign/encoder ZERO
   invalidate the reference. Test interrupted-move handling in a controlled setup:
   the next boot should request CHECK HEIGHT, not an assumed exact old position.
4. Verify current readout and separate cutoff thresholds against independent
   motor-current measurement. Record actual results in both handover documents.
   Saved limits/speeds apply only after parent menu Save. Never infer home from
   a current/progress fault; physical limits/homing remain future development.
