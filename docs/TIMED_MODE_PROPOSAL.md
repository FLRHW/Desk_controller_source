# Timed mode — behaviour proposal

Date: 2026-12-01. Branch: driver. **Draft only: timed mode is not implemented.**
This is the current proposal for review, not authorization to enable it. Existing
Encoder/Timed tile remains a preview until a separate implementation go-ahead.

## Confirmed user decisions

- Calibration is guided: the user holds Raise/Lower; no automatic full traversal.
- Reuse the last saved estimated height at startup.
- If power was interrupted during motion, offer the stale saved estimate with a
  warning; do not force an end-switch reference as the only recovery option.
- Initially use fixed calibrated directional travel speeds.
- Keep ramp-up and distance deceleration active. This supersedes the suggested
  simpler constant-PWM/no-ramp first version.
- Before timed calibration, prompt the user to define Raise/Lower cruise speeds,
  ramp-up time and deceleration settings (distance and minimum PWM).
- Any applied change to that calibrated profile requires recalibration. Remind
  the user and block M1–M3 until the new calibration completes successfully.
- Limit-switch firmware exists, but the user reports the switches remain untested.

The detailed procedure/model below is proposed, not yet explicitly approved.

## Ordinary operation

Timed mode has a separate height estimator and calibration from encoder mode.
Home, M1–M3, manual holds, cancellation, current envelopes, height limits and fault
Reset retain their existing user-facing roles. Home must indicate estimated
height (for example `EST` alongside the value). A successful preset arrival means
estimated target reached, not encoder-measured position confirmed.

Raise/Lower cruise duties, ramp-up time, deceleration distance and minimum PWM
form one calibrated motion profile. The calibration wizard prompts for all of
these **before** measurement. Its review/Save records the exact applied profile
alongside the timing model. Ramp-up and deceleration remain active in timed use.

Saving/applying a change to any of these settings invalidates the timed
calibration and displays `TIMED CALIBRATION REQUIRED`. M1–M3 cannot start until
successful recalibration for the new profile; a reminder alone is insufficient.
Manual held Raise/Lower and the guided calibration controls remain available,
subject to existing protections. This restriction concerns timed mode, not a
change to encoder-mode preset eligibility.

Discarding a settings draft does not invalidate the applied calibration. Once a
profile change has been applied, cancelling/aborting/failing calibration must not
clear the restriction. Persist the recalibration-required state across reboot;
accepting a stale saved height does not bypass it. Merely restoring old numbers
must not silently clear the restriction: successful calibration clears it.

Only the named motion-profile settings are covered by this rule; unrelated UI
settings do not require recalibration. Profile-specific calibration does not by
itself establish a linear PWM-to-speed relationship; the estimator below still
needs review and bench comparison for partial moves and repeated starts.

Touch release and preset touch-to-stop retain the50ms taper; integrate that tail
into estimated height until actual PWM OFF. Setup/reversal delays and audio do
not advance height. A command request alone must never advance the estimate.

Physical calibrated low/high positions remain distinct from configured Min/Max.
Normal manual/preset travel stops at estimated configured bounds and decelerates
on approach. A physical switch stops outward drive and anchors the estimate to
that measured physical endpoint, even if it is outside configured Min/Max.
Retreat remains available subject to the existing switch-release/command rules.
The prohibited-action sound is also applicable to a timed estimate at a configured
bound, subject to the ordinary sound eligibility gates.

## Guided calibration proposal

Require both end switches to be fitted, correctly mapped and bench-tested first.
A contradictory/broken calibration sequence fails; it must not silently create
valid timing data. Do not enable automatic presets without a valid timed model.

1. **Motion profile:** prompt for Raise speed, Lower speed, ramp-up time,
   deceleration distance and minimum PWM. Review/apply this profile before any
   measured calibration leg. Applying a change invalidates older timed preset
   eligibility until the following calibration is successfully saved.
2. **Low position:** hold Lower (Raise remains available for positioning) until
   the lower switch is reached. After stopping, enter the measured low height.
3. **Measure raising:** from the confirmed low switch, hold Raise to the upper
   switch. Record actual drive time and PWM profile, excluding setup/reversal.
   Enter the measured high height after stopping; require high > low.
4. **Measure lowering:** from the confirmed high switch, hold Lower back to the
   low switch. Record a separate downward profile/time; confirm the endpoint.
5. **Review:** show low/high heights, span, the complete selected motion profile,
   measured travel times and derived directional rates. Preserve valid user
   limits/presets, require correction if outside the measured physical span.
6. **Save:** persist the timed calibration, its profile and known low endpoint
   estimate. Only successful completion clears the recalibration-required state.
   Cancel/fault preserves previous learned data but must not restore preset
   eligibility for a changed profile or assume the desk has not moved.

The initial measurement passes need an explicit teaching mode: existing software
height bounds are bypassed so physical endpoints can be reached. Current limits,
physical switches, held controls, emergency/sampling protection and maximum
calibration-travel watchdog remain live.

An initial distance estimate is needed to execute distance-based deceleration
on the first-ever calibration. That bootstrap is still an **open design detail**;
do not silently skip the user's selected deceleration and mark calibration valid.
One possible solution is a preliminary characterization pass followed by the
actual calibration/verification with the complete selected profile. This extra
pass is proposed for review, not an agreed procedure or implemented feature.

For the first model, propose one uninterrupted hold per measured full-span leg.
Releasing or reversing stops safely and aborts that measurement; reposition to
its start switch and repeat. Initial endpoint positioning may be paused freely.
This avoids quietly treating repeated starts as one equivalent full-speed run.
A future model could accept paused measurements if hardware results justify it.

## Proposed estimator — to be checked on hardware

A single milliseconds-per-cm coefficient is inadequate when ramps/deceleration
change duty. A small initial model could integrate duty-weighted drive time:

    equivalent_time += actual_PWM_duty / calibrated_cruise_duty * dt
    estimated_delta_height = direction * calibrated_span
                           * equivalent_time / measured_full_span_equivalent_time

Use separate raising/lowering coefficients. The calibration accumulates the same
quantity while traversing the measured physical span. Proposed arithmetic is fixed
point with carried fractions and bounded64-bit intermediates; no floating-point
library or per-sample flash writes. Integrate at the controller tick from the
applied ordinary-motion PWM, including startup and stopping ramps; audio owns a
separate state and contributes zero to height.

This assumes approximate proportionality between duty and travel speed. It is
not established for this motor, particularly near minimum duty, breakaway,
changing loads and supply changes. A nonzero PWM command does not prove movement.
Bench comparisons at several intermediate heights and both directions must
validate whether this simple model is useful. If it is inadequate, add measured
speed points or a nonlinear/startup model; do not disguise error with finer
printed decimal places. The present proposal does not claim closed-loop accuracy.

## Startup, interruption and reference

| Condition | Proposed behaviour |
| --- | --- |
| Valid timed calibration + clean saved estimate | Restore estimate and show EST; normal operation available. |
| Interrupted movement + prior saved estimate | Display saved height and explicit uncertainty warning. Offer `Use saved estimate` and `Reference at switch`; neither starts motion by itself. |
| User accepts stale estimate | Retain a visible uncertainty indication until a physical endpoint reference or explicit measured-height entry; permit commanded operation using that estimate. |
| No saved position | Offer guided switch referencing or measured current-height entry; no automatic preset until a position is established. |
| A physical endpoint is reached | Stop outward drive and reset accumulated positional drift to the calibrated endpoint. |
| No valid timed calibration | Guided calibration available; timed presets unavailable. |

Dirty-mark NVM before ordinary excitation. Save a stopped estimate after motion,
including taper, using the existing stopped-only checkpoint policy. Persist the
position source/mode and timed calibration provenance so an encoder checkpoint
cannot silently become a timed checkpoint. Do not auto-start homing at boot.
Choosing `Reference at switch` opens held controls, not automatic movement.

## Mode changes, diagnostics and protections

- Encoder mode remains the default on upgrade and its calibration stays separate.
  Timed selection becomes a real saved mode only in the later implementation.
- No automatic fallback to Timed on encoder failure. Explicit selection and valid
  calibration/reference are required. Preserve learned data for both modes.
- Timed mode must not require encoder edges/ready epoch for ordinary motion or
  accepted sounds. Replace encoder-only progress/position checks with explicit
  mode-aware gates; never fake encoder readings or disable electrical protections.
- Without feedback, software cannot infer no-progress or wrong direction from a
  clock. Existing current envelopes, acquisition/clipping checks, command/service
  leases, mapped switches and run-time protection remain; these do not prove
  actual desk movement. Diagnostics should label time-estimated height clearly.
- Preserve preset run-time budgeting/margin/ramp/setup allowances, calculated from
  timed distance/state. Define an independent bounded watchdog for calibration
  seeking, which cannot rely on an already valid height model.
- Simultaneous contradictory endpoints, missing expected endpoint during teaching,
  bad timing/profile data and invalid configuration reject calibration or stop
  motion as appropriate. Switch polarity/role toggles remain available.
- `Set current height` adjusts the estimate, not travel speed coefficients. Results
  must show timed data instead of misleading counts/cm. Encoder-only override
  controls should be explicitly unavailable in timed mode. Exact tile wording and
  mode-aware Restore cal treatment are to be reviewed.

## Open details for the next review

1. Accept/revise the PWM-weighted approximation and initial distance-model bootstrap,
   while ensuring final calibration uses the selected full profile.
2. Review profile-setup screens and recalibration reminder wording; mandatory
   M1–M3 lockout after applied profile changes is now agreed.
3. Define the uncertainty badge, stale-estimate warning and results layout.
4. Set seeking/calibration watchdog ranges and any recalibration reminder policy.
5. Agree acceptable intermediate-height error from the first bench trials.

Implement in stages: mode/state and storage migration; held timed calibration;
manual estimator and reference recovery; presets/deceleration; final UI/diagnostics.
Actual ARM size after every stage is required: current firmware has only a few
KB of flash headroom. Fit is unproven; do not remove USB or other agreed features
as an assumed way to fit. Existing settings/calibration readers must be retained.
