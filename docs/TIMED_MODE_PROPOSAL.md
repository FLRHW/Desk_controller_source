# Timed mode — implementation and commissioning guide

Date: 2026-12-01. Branch: `driver`. Source: `133711c8ce92faa4f8e4e46b710e2d7bca758522`.
Implemented/offline-tested/ARM-linked; new UI hardware validation pending.
A guided NO-switch calibration has been reported successful; see SESSION_STATE.md
for the exact profile, endpoints and limits of that evidence.
The earlier draft is preserved in Git history. The latest handover/state sections
are authoritative for architecture, safety scope and test evidence.

## Select mode

Settings -> Motion control -> Mode toggles Encoder/Timed. Save applies it; Cancel
discards it. An upgrade keeps Encoder mode. Selecting a different mode requires a
new position reference; learned encoder and timed calibrations remain separate.
Home labels a time-based height ESTIMATED (or EST UNCERTAIN after accepted stale
recovery). This is a clock/PWM estimate and cannot detect actual motor movement.

## Calibrate

Verify both physical switches in Diagnostics first. The fitted NO switches have
stopped the reported guided calibration; repeat these checks for any changed
wiring/contact/mapping. Calibration is user-held, never automatic.

1. Open Calibration -> Height in Timed mode.
2. Set/confirm Lower speed, Raise speed, ramp-up time, deceleration distance and
   minimum PWM; proceed to save the profile. Nonzero cruise duties are required.
   If distance deceleration is enabled, timed calibration requires nonzero minimum
   PWM so it can reach a physical switch after its estimated approach.
3. Hold Lower to its physical switch; enter LOW HEIGHT. Raise is also available
   during this initial positioning step. Initial seeking can be paused.
4. Hold Raise all the way to the upper switch; enter HIGH HEIGHT. Then hold Lower
   all the way back to the lower switch. These preliminary passes establish the
   duty-weighted travel model, using ramp-up before distance decel is available.
5. If prompted to adjust operating limits/presets, correct each value using the
   learned physical bounds. Next cycles the three adjustment pages; CONTINUE
   validates the complete draft. Adjustments are saved with the verified calibration.
6. Perform the following VERIFY PROFILE Raise and Lower passes with the selected
   ramp and distance deceleration active. Real switches terminate every leg.
7. REVIEW CALIBRATION shows physical low/high, UP eq / DN eq milliseconds
   (equivalent time at each saved cruise duty), and Ready to save. Tap SAVE to
   commit the verified profile, adjusted limits/presets and lower-end position.
   CANCEL discards this calibration draft. Ordinary Results remains read-only.

Release, reverse, invalid contact or fault during a measured leg aborts it. A
cancelled/failed sequence cannot make the new profile valid. Missing endpoints
are bounded by the per-leg watchdog. A switch conflict is a resettable fault
once the conflict clears. Existing current, ADC and command/service protections
remain active during teaching; ordinary software bounds are deliberately bypassed
only in explicit teaching. Physical endpoints are separate from configured Min/Max;
invalid limits/presets must be corrected explicitly using the adjustment screen.

## Change settings

Saving a change to either cruise speed, ramp-up, decel distance or minimum PWM
persists RECALIBRATE status and blocks M1–M3 until successful calibration. Manual
held controls remain available. Changing numbers back does not clear this latch;
discarded drafts and unrelated UI changes do not invalidate calibration. Saved
motor/switch direction/polarity changes also require recalibration.

## Restart and reference

A clean saved estimate restores automatically. If motion was interrupted, the
screen shows the stale saved height and offers USE SAVED or REFERENCE. USE SAVED
requires explicit consent and keeps EST UNCERTAIN visible. REFERENCE does not
start movement; use held controls to reach a physical switch. An unambiguous
endpoint anchors height to its calibrated physical height and clears uncertainty.
Set current height can also establish measured position once timing data exists;
it does not recalibrate speed. Accepting stale height cannot bypass RECALIBRATE.

Normal holds and preset touch-to-stop retain50ms PWM taper; its drive contributes
to estimated height. Sound, idle and setup/reversal time do not. Proportional
preset runtime, mapped switch/retreat rules and current protections remain.

## Model and practical limits

The controller integrates applied duty-percent*ms and scales it by the measured
physical span divided by each direction's full-span duty integral. Fractional
centimetres accumulate in fixed point. Separate directional measurements permit
different raising/lowering rates. Profile verification does not establish a full
nonlinear motor speed curve: low duty/breakaway, changing load/supply and coast can
cause position error. Check several intermediate heights and both directions on
hardware; end switches periodically correct accumulated drift. Timed mode cannot
infer a jam or wrong direction from encoder edges that are absent. It never starts
as an automatic fallback after an encoder fault.

## Build and first tests

Pull, close/reopen the CubeIDE project, then Clean and Build all before flashing.
The project now uses `-flto` at compile and link; old objects must be rebuilt.
Actual ARM build:60824 FLASH bytes (2664 free),22440 linker RAM (10328 free).
All51 offline suites pass, including a full simulated calibration, no-encoder
presets, profile invalidation, stale recovery and real stop-taper backend tests.
USB and encoder operation are retained; timed mode/LTO have not been hardware-tested.

After calibration, check short and long M moves, manual stops, deceleration,
profile-change lockout, restart choices and reference correction. Record measured
intermediate-position error in SESSION_STATE.md before claiming accuracy. New
settings v21 reads older records; do not assume older firmware can read v21.

Sound limit is independent of motion profiles (0.1–3.0 A/default3 A) and changing
it does not require timed recalibration. Sound faults now show their own source
and current snapshot under Fault / Reset.
