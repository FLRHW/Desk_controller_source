# Motor control: manual holds, referenced presets and current shutdown

Branch `driver` starts from `port/desk-controller` commit
`cc12a0b0bc6f38549d39aaaf9171c6d559daff7d`, retaining the UI, calibration,
settings and screensavers. The user reports the fitted driver operates correctly
from main Lower/Raise controls, and now confirms M2/M3 movement and height
persistence after 2bfc1cf. Current sensing/cutoff accuracy and the new deceleration
ramp still need bench validation. PWM duty is not closed-loop speed regulation.

## Latest delivery: independent sound limit and sound-fault snapshot (2026-12-01)

Implementation source `f290e56a772109ef0ccb978065ceaa2090e1027e`; following documentation commit records it.
**Implemented/offline-tested/actual ARM-linked; new policy/diagnostics hardware
validation pending.** All51 regression suites pass. Arm GNU13.2.1 -Os/LTO/nano:
FLASH60824/63488 bytes (2664 free), linker RAM22440/32768 (10328 free),
text60320/data504/bss21936. Delta from timed delivery:+660 FLASH, no RAM increase.
No board programmed or CI run. Encoder/timed motion, waveform parameters, USB,
current acquisition classification and existing hard-stop priorities retained.

### Hardware report and reproducible cause

At configured Min, pressing Lower produced OVERCURRENT: RESET, with no Stage /
Elapsed /I-LIM rows under Fault / Reset. User heard the prohibited melody and
reported a1.2-A Point3 setting.3–4 melodies meant3–4 distinct presses, not an
uncommanded replay; the final melody was interrupted. Exact instantaneous current
was not measured. The preceding sound path used min(Raise P3,Lower P3,3 A), so a
1.2-A steady limit could terminate a perfectly audible melody. Ordinary motion
trips captured snapshots; sound_trip did not, explaining the empty detail area.
The tests reproduce this path with a1.80-A active-sample mean and a1.2-A ceiling.
This is source/offline causal evidence, not independent hardware current proof.

User selected a single separate melody limit instead of reusing motion envelopes.
It is now adjustable under Motion control -> Current envelope -> Sound limit:
0.1–3.0 A in0.1-A steps, default3.0 A. UI -> Sounds remains the ON/OFF toggle with
no diagnostic child page. Audio ignores the Raise/Lower motion envelope currents,
times, Unlimited setting and startup clipping exception. Changing Sound limit
neither changes motion limits nor invalidates timed calibration. The3-A maximum
retains the earlier experimental cutoff range; this is a shutdown ceiling, not
volume or regulated current. The accepted melody frequencies/durations/duties
and30ms gaps were not changed.

Audio still trips immediately when its progressive active-sample mean reaches
2*sound limit, or after40ms continuously over the sound limit. Active ADC clipping
remains immediate; acquisition-start drive tags/off-state handling are unchanged.
Sound still cannot excite against a latched fault and does not borrow ordinary
motion's1/50ms shutdown taper. The new default solves the reproduced1.8-A/1.2-A
shared-threshold case, but does not promise that every hardware transient is <3 A.

### Fault / Reset details

Sound faults now retain source melody and1-based note, that note's elapsed ms,
the triggering measured current (when available) and actual sound limit. Example:
Source: SND INVALID N1; Elapsed:41 ms; I/LIM:1.80 /1.20 A. This identifies audio
rather than falsely labeling an envelope point. The average is the existing
progressive active-sample mean up to32 samples, not ordinary motion's4-sample
window. ADC CLIP and NO DATA replace fabricated currents for clipping/acquisition/
timing faults. Gap/tail conversions attribute the preceding/final note correctly.

Reset retains this snapshot; the next new/changed fault replaces/clears it and
reboot clears it. A later shutdown conversion cannot overwrite the first fault.
Normal motion still shows Raise/Lower P1/P2/P3 and its4-sample triggering mean.
The sound event/note/current-valid fields reuse the old snapshot padding; size
stays28 bytes. The removed cumulative sound diagnostic counters remain absent
from production; only the fault snapshot is retained.

### NVM and verification

Settings v21 reuses former reserved byte42 as sound_current_da (1..30), leaves
byte43 reserved. v1..20 upgrade to30/default3 A, preserving all other settings,
encoder/touch/timed calibration and saved position. DeviceSettings104 bytes and
records168 bytes/CRC152/commit160/11 slots are unchanged. Older firmware cannot
read v21 records; single-page rollover power-failure limitation remains.

New test_sound_fault_detail and test_sound_fault_hmi cover the user's Lower-at-Min
sequence, multiple distinct presses, no translation, independent default3 A with
motion P3=1.2 A, explicitly selected1.2-A audio cutoff, source/note/mean/threshold,
Reset retention, clipping/no-data/tails and actual numeric Sound limit editing /
persistence. Independent v20 migration preserves timed calibration and new sound
setting edits do not invalidate its profile. All prior49 suites remain passing.

Bench next: upgrade (new Sound limit defaults3.0 A), try the prohibited action
at each software bound and verify one cue per distinct press. If a sound fault
occurs, record Source/note, Elapsed and I/LIM. Check ordinary motion faults still
show envelope stages. Timed mode/physical switch and intermediate-height validation
remain outstanding; user has not supplied new results for those features.

## Previous delivery: calibrated timed mode (2026-12-01)

Implementation source `afd0728cffee71f31e5246b1b56865544b75c58d`; a following documentation commit records it.
**Implemented,49 host regression suites pass and actual ARM build/link passes;
new timed functionality and LTO build are hardware-pending.** No board was
programmed and no CI run. Earlier user confirms8-A setting availability, Reset
highlight and that envelopes seem to work. Limit switches remain explicitly
untested; none of that validates timed travel accuracy or the new calibration.

### User workflow and requirements now implemented

Motion control -> Mode toggles a real saved Encoder/Timed draft, not a preview.
Encoder remains the upgrade default. Save applies; root Cancel discards. Mode
changes invalidate the position reference rather than mixing encoder and timed
coordinates. Guided Calibration -> Height is now mode-aware. In timed mode:

1. Define/confirm Lower speed, Raise speed, ramp-up time, deceleration distance
   and minimum PWM in successive editors; Save profile before any calibration jog.
   Cruise duties must be nonzero; timed calibration with distance deceleration
   requires nonzero minimum PWM so it can continue to the real destination switch.
2. Hold controls to find the lower physical switch; enter its measured height.
3. Hold Raise to the upper switch, enter its measured height, then hold Lower
   back to the lower switch. These two preliminary PWM-integral measurements
   establish a distance model; initial passes use ramp-up but no distance decel.
4. Repeat full-span Raise/Lower held passes with the chosen ramp/decel profile
   active. The real switches terminate these passes. Release/reversal/invalid
   contact after measurement starts aborts the leg; it cannot install a partial
   calibration. Initial lower-position seeking may be paused/repositioned.
5. Review low/high, directional equivalent cruise times and calibration status;
   Back leaves Results for the SAVE VERIFIED PROFILE? confirmation. Successful
   Save stores the model/profile and the known lower-end position. Configured
   limits/presets outside physical travel require explicit adjustment first.

Any applied change to either cruise duty, ramp, decel distance or minimum PWM
persists status2 (recalibration required). M1–M3 are blocked and the UI reminds
the user; changing values back does not clear it. Successful calibration clears
it. Cancelled drafts have no effect on the active model. Saved motor/switch
mapping/polarity changes also require timed recalibration. Manual held controls
and calibration remain available under electrical/switch/lease protection.

### Estimator and protection architecture

Timed data is independent of encoder calibration. position_sample supplies
virtual decoded coordinates of100 counts/cm (one count=0.01 cm) to the existing
bound/preset/decel logic; encoder mode still uses its actual saved decoded scale.
Do not multiply either path by x4 again. The internal timed height is signed
Q16 centi-cm, with64-bit fractional arithmetic. Each controller tick integrates
applied ordinary PWM duty-percent*ms, including50ms stopping tails, and scales it
by measured physical span/directional calibration integral. Fractions carry
within a direction; reversal resets the remainder because denominators differ.
Setup/reversal waits, idle and bipolar sound do not advance estimated height.

Timed mode does not require encoder ready/epoch/edges for motion, sound or Reset.
This is an explicit mode branch, not fabricated hardware encoder measurements.
Encoder progress/wrong-direction inference is unavailable in timed mode; the
clock cannot prove actual movement. Current envelopes/active clipping/ADC timing,
command/service freshness, mapped physical switches, proportional preset runtime
and all existing stop priorities remain. Teaching gets a bounded energized-time
watchdog:2*configured max-run seconds +5 seconds per leg, including zero-PWM setup
or stalled approach time. Opposed simultaneous switches latch LIMIT SWITCHES;
Reset refuses until the conflict clears. Physical endpoint assertion corrects
the timed reference; normal user limits stay distinct from physical travel.

This is an open-loop duty-weighted approximation, not a measured velocity curve.
Breakaway/load/supply changes and mechanical coast can produce drift; calibrating
one full profile does not prove partial-move accuracy. Hardware comparison at
intermediate positions is still required. No automatic fallback on encoder fault.

### Position recovery and persistence

Clean timed checkpoints restore automatically and Home displays ESTIMATED.
Interrupted movement with an available saved position displays that height under
POSITION UNCERTAIN: USE SAVED explicitly accepts the stale estimate; REFERENCE
leaves position unconfirmed and returns to held controls for switch seeking.
Acceptance persists EST UNCERTAIN until a physical endpoint or measured current
height re-establishes position. Accepting an estimate never clears profile
recalibration lockout. Without a timing model, Set current height requests height
calibration instead of presenting a static value as a working time estimator.

NVM v20 appends a24-byte TimedSettings extension at DeviceSettings offset80:
two32-bit duty-ms areas; physical low/high; calibrated ramp/decel; stored directional
cruise/minimum PWM; status0 absent/1 valid/2 recalibrate; mode0 Encoder/1 Timed;
uncertain flag and reserved16 bits. DeviceSettings104 bytes; records168 bytes,
CRC at152, commit at160,11 slots in the same reserved2KB page. Independent
v1..17/128-byte and v18..19/144-byte readers preserve old settings, palette,
encoder/touch calibration and position; old firmware upgrades to Encoder with no
timed calibration. Downgrade cannot read v20 records. Stopped-only flash and dirty
height marking remain; single-page erase rollover is still not power-fail atomic.
Cancelled timed teaching does not resurrect its pre-jog saved position.

### Build, memory and validation

Timed mode initially exceeded FLASH, so compiler AND linker now use-flto in
CubeIDE Debug/Release, generated Debug C fragments/makefile and the reproducible
ARM builder. USB is retained; IRQ vector targets (ADC1_2,TIM2,TIM6_DAC,SysTick,
USB_LP) and USB CDC callback/class symbols are present in the linked image.
Close/reopen the CubeIDE project after pulling the.cproject update, then Clean /
Build all; do not reuse old build products with the new flags. No new C build unit.

Actual Arm GNU13.2.1 -Os/LTO/nano/hard-float link uses60164/63488 FLASH bytes
(3324 free),22440/32768 linker RAM (10328 free), text59660/data504/bss21936.
The LTO link emits actual.ltrans.su reports; largest individual compiler-reported
frame736B in hmi_main, not a proof of total stack depth. Headroom remains finite;
other toolchains may produce different sizes. Raw ELF/map/report are in the
isolated build-timed-final directory, not committed Debug outputs.

All49 suites pass: original41 regression suites plus timed controller, full HMI
wizard against a simulated linear motor/physical switches, applied-profile
Cancel/Save lockout, explicit stale boot/re-reference, no-encoder sound and tagged
ADC faults, real TIM2/TIM6 stop-tail integration, independent v19->v20 persistence /
partial append / rollover, and CubeIDE/generated/reproducible LTO consistency.
These are offline evidence; simulated linear-motor agreement is not hardware
validation of this motor's speed model. Actual cutoff/reference timing, switch
polarity, full-profile traversal and intermediate height error need bench tests.

Next bench: first verify both limit inputs and mapping/NO-NC behaviour in
Diagnostics; then select/save Timed and run held calibration with a reasonable
profile. Check both directions, partial presets, touch cancellation, changes to
each profile field, clean/dirty restart choices, endpoint correction and existing
current/fault protections. [TIMED_MODE_PROPOSAL.md](TIMED_MODE_PROPOSAL.md) is now
the implementation/user guide; older proposal-only statements are superseded.

## Previous delivery: envelope fault evidence, reset feedback and8 A ceiling (2026-11-30)

Implementation source `46025bff98064a86f520310bc193ded1c92618fa`; following documentation commit records it.
All41 host suites pass. Actual ARM13.2.1 -Os/hard-float/nano image uses60612/63488
FLASH bytes (2876 free) and21928/32768 linker RAM (10840 free), text60180/data432/
bss21496. Delta versus Sounds-toggle delivery:+676 FLASH,+24 linker RAM.
**Implemented/offline-tested/ARM-linked; hardware pending.** No board programmed
or CI run. Existing hardware observations do not validate these new features.

- All six current editors (Raise/Lower Points1,2 and steady Point3) now allow
  finite0.1..8.0 A in0.1-A steps, including parser, appended-digit rejection,
  validation and hints. Point1's0=Unlimited and timing/clipping policies remain.
  Default/saved values are unchanged; sound's independent3-A cap remains unchanged.
  No NVM version/layout change (v19 settings80/record144 bytes);8-A values round-trip.
- Diagnostics -> Fault / Reset highlights the Reset border using configured
  Highlights colour while validly held. Release/drag-off/invalid coordinates clear
  feedback and restart the hold; after3 continuous seconds success removes the
  button before release. Blocked-reset feedback and all reset health gates stay.
- Normal-motion current trips capture direction, Point1/2/3, elapsed milliseconds
  from actual nonzero excitation start, the triggering4-sample mean and selected
  current ceiling. This is a trip snapshot, not a waveform/peak-current recorder.
  An individual active ADC clip captures stage/time/limit but displays ADC CLIP,
  never a fabricated current. A finite-limit current trip whose4-sample window
  includes permitted clipped samples also displays ADC CLIP rather than a numeric
  estimate. Acquisition/malformed-data faults do not invent envelope evidence.
- Snapshot is RAM-only: retained through stop/release, Reset, settings changes
  and a new movement until the next new/changed fault replaces or clears it;
  reboot clears it. Readout is locked against ADC/SysTick updates. Ordinary
  current trips still use1ms taper; current-sense clipping stays immediate.
  Existing50ms user/runtime stops, current/limit/encoder/audio/USB protections
  and waveform behavior remain unchanged.

Fault page now uses the actual23-pixel font with26-pixel row pitch. Stage shows
RAISE/LOWER P1/P2/P3; Elapsed shows ms; I/LIM shows measured/ceiling in A (e.g.
4.20 /3.50 A), or ADC CLIP /ceiling. After Reset, NO MOTOR FAULT and Last: retain
that evidence. Reset is a312x56-pixel target below the evidence; Back stays at
its bottom edge. Worst-case ADC CLIP / UNLIMITED fits the screen width.

New test_fault_detail.py covers both directions/all points, exact threshold
boundaries/elapsed time, actual mean versus latest sample, clipping and Unlimited,
Reset retention/new-fault and emergency replacement, tick wrap and8-A decisions.
Actual HMI tests cover retained numeric and clipped evidence, pressed-colour
borders/early-release redraw and immediate reset disappearance; real nested
editors/flash round-trip cover all six8-A fields. All previous motion/current,
ADC, sound, stop, settings/calibration and UI regression suites remain passing.

Next bench checks: inspect stage/ms/I-LIM after an ordinary overcurrent and ADC
clip; Reset and reopen to confirm Last evidence; try short/drag-off/3-second
holds; verify8.0-A edits persist. Verify physical50ms stops separately (still
pending). Do not infer current calibration accuracy from a calculated snapshot.

## Steps implemented

| Development step | Status in this branch |
| --- | --- |
| 1. Hardware interface | MCU pins and VNH7070 pin functions checked; TIM2 CH1 on PA15, 15 kHz active-high PWM |
| 2. Motor state machine | Stopped, starting, raising, lowering, reversing and fault; boot stopped |
| 3. Manual operation | Hold main LIFT/LOWER or combined-test RAISE/LOWER for saved duty; release, drag-off or invalid samples stop output |
| 4. Signal verification | User confirmed PWM/direction and later fitted-driver Lower/Raise operation |
| 5. Encoder acquisition / relative conversion | TIM4 x4 counting, relative travel and persistent measured absolute reference implemented |
| 6. Limits, current protection and movement supervision | Implemented software current shutdown, referenced soft limits and preset progress/wrong-sign/run-time guards; physical limits pending |
| 7. Height reference and preset motion | Implemented tap-to-run M1/M2/M3; tap anywhere stops; clean stopped height restored on boot |

The saved speed percentages set PWM duty independently for raising and lowering;
they are not measured/regulated motor speeds. Current limits are shutdown
thresholds, not current regulation. The main height now follows encoder counts
once referenced. See the setup procedure below before testing preset motion.

Encoder scale is 0.10–1,000,000.00 decoded counts/cm in 0.01 steps. Legacy rev/cm
records become NOT SET; enter/save the measured decoded scale before referencing.
Physical BOT/PA9 and TOP/PA10 now inhibit movement toward their mapped limit. There is no automatic homing,
obstruction classification, automatic reversal or safety-certified collision stop.

## Limit-switch/refinement delivery (2026-11-28; offline-tested only)

Directions is four tiles: Motor/Encoder across top, Limit swap/Switch type below.
NO (default for the fitted switches): closing GND at end stop is active.
NC: opening the normally grounded contact at end stop is active. Both switches
use selected type; Limit swap independently exchanges logical Lower/Upper roles.
OK keeps the local draft; parent Save applies/persists. Check logical ACTIVE/CLEAR
under Diagnostics / Limit switches with motor stationary before movement.

A physical contact stops toward its bound on the first SysTick sample and cancels
any preset; retreat remains possible. Both active blocks both. Stable20ms release
plus a released/new command is needed before that held direction can restart;
bounce does not auto-resume. Active in teaching and without a height reference.
No latched fault/Reset or inferred height reference from switch contact. Physical
coasting remains; software inputs do not add the planned relay/diode hardware.

Configured software height-limit approaches now use existing decel distance and
minimum approach PWM for held commands/diagnostics as well as presets. Requires
known height; moving away unaffected. Duty is smallest of startup, target and
bound curves. Immediate bound/release/fault/physical-switch stops override floor.
Teaching bypasses software bounds/approach only, retaining physical switches.

Calibration values cached without pre-clear; review shows entered Low/High,
counts/cm, configured bounds and M1–M3. Set current height moved to Calibration
overrides / Next (immediate NVM reference). Envelope tiles Lower left/Raise right.
Config v16 reuses old reserved bytes 34/35, leaving 64-byte settings and 128-byte
journal records unchanged; older firmware migrates normal mapping/NO.
26 host suites and a real ARM build/link pass; no new hardware validation.
Measured image 61180/63488B with Arm GNU 13.2.1. CubeIDE must verify its own size.

## New ramp-up and two-point teaching (2026-11-28; offline-tested only)

Motion control / Speed profile / Ramp up time: 0–5 s, step 0.1; zero disables.
Every actual start ramps linearly from zero to selected duty after direction
setup. It also applies to both diagnostics and calibration jogs. Minimum PWM
remains an approach-only floor, not startup torque. Presets use the smaller of
startup-ramp and position-deceleration duties. Current/lease/target protection
remain; no-progress is allowed during ramp, then the existing1-s interval applies.
Total preset runtime still includes all startup time. Probe PA15 to validate.

Save motion settings first, then Calibration / Height / Next. Jog to low with
held Lower/Raise, release and enter measured HEIGHT, Next; repeat at high, Next.
Captured counts require 300 ms stillness and no movement while entering height.
Software height bounds are bypassed only during held teaching; current/lease and
release-to-stop remain. No automatic homing is added; physical switches now remain active during teaching.
On review ADJUST any limits/presets outside taught travel, then Save. Existing
valid values are preserved. Results shows physical endpoints and learned counts/cm;
CAL/MAN and manual Restore are under Calibration overrides. Save changed scale
requires a new measured height reference. Cancel keeps old learned calibration
but clears old height because teaching may have moved the desk.

Calibration endpoints are whole cm 0–180, high>low, increasing signed counts with
height; wrong encoder polarity is rejected, not silently flipped. Scale rounds
counts difference / height difference to0.01 decoded counts/cm (no extra x4).
Calibration and stopped height persist; an interrupted commit cannot claim a
stale exact height. Existing single-page rollover power-failure caveat remains.
Config v16 migration keeps older settings and defaults ramp off/no learned bounds.
Build/link in CubeIDE and check62-KB limit before flashing; no target ELF is built
here. Smoothness/current accuracy/stopping margin still need board measurements.

## Combined test screen

Open Settings -> Motion control -> Next (page 2) -> Diagnostics -> Motor test.
The duplicate Encoder test was removed; Motor test contains both motor and
encoder readouts and supports passive external encoder observation. Lower is on the left and
Raise on the right. Hold-to-run uses the saved speeds and startup ramp;
unsaved drafts do not drive the hardware. Releasing/dragging/invalid touch stops.
Back is the only footer action, and stops outputs. The readout shows current,
counts, absolute referenced height, inputs and commanded/observed status. Legacy
ZERO/SCALE test footer controls are removed. Directions is on Motion page 1;
manual scale is under Calibration overrides on page 2.

Fresh-coordinate polling between display regions, the 50-ms independent lease,
reversal interval and current shutdown remain active. Use Home or Diagnostics / Fault / Reset after a fault
to hold RESET for 3 seconds. Full release and a new movement press are required.

## Current shutdown and preset supervision (implemented, bench validation pending)

Ordinary motion uses independent TIM6-paced250us ADC sampling and4-sample rolling
average current cutoff, independent of foreground/LCD service. Raise/Lower each
have3 constant ceilings and user-defined absolute T1/T2 (0..5000ms); Point3 is the
old steady current setting. Startup exclusions and20ms burst sampling are removed.
No40ms ordinary overload delay: an over-limit four-sample average latches a fault
and starts a fixed1ms four-step PWM taper; other hard stops remain immediate.
Per-sample clipping remains immediate unless Point1 STARTUP CLIP explicitly allows
it. Point1 current0=Unlimited is separate from clipping permission; neither affects
sound or other protections. Exceptions require T1>0 and end at T1. Missing conversion,
overrun/late timer IRQ or2ms without active samples faults.50ms command/service lease
remains. Logical direction selects the envelope even with motor direction flipped.
Read [CURRENT_ENVELOPES.md](docs/CURRENT_ENVELOPES.md) before commissioning.

These are stop-and-latch responses, not constant-current PWM regulation. Protection
faults can be acknowledged on Home or Diagnostics / Fault / Reset by holding RESET for 3 seconds after
investigation. Healthy fresh ADC/encoder checks are required; clock/emergency and
persistent sensor failures refuse reset. Reset leaves PWM off and consumes the
contact through release; only a fresh movement press can run. Command timeout
also recovers on real release/new press. No count/reference is silently zeroed.
Current sensing still uses nominal K=1540, VDDA=3.3 V and fitted620-ohm R11; validate
actual current first. The VNH7070AS sense ratio varies, particularly at low current,
and the sense table covers 7–18 V whereas the board rail is labelled S19V5. A
failed sensor stuck at a plausible zero is not detected by software freshness.
The saved 0.1-A default is preserved and may stop the motor immediately on startup.

### Referencing height and using M1/M2/M3

1. Enter/save measured ENC SCALE, independent directions, suitable raise/lower
   current limits, speeds, min/max heights and M1/M2/M3 target heights.
2. With motion stopped, measure actual height and tap SET HEIGHT on the main
   screen. Enter the measured height in whole cm and OK; BACK cancels. The value
   must be within configured min/max. This reference is immediately saved in NVM;
   after moves, a checkpoint is saved once outputs are off and encoder height has
   not changed for 300 ms. Automatic homing is not implemented.
3. The main readout shows encoder height to 0.1 cm; presets retain the home screen/live height with MOVING TO Mx and TOUCH TO STOP.
   Tapping the readout again corrects a measured reference while stopped.
4. Tap/release M1/M2/M3 to drive from the referenced current position to its saved
   target, using the logical direction's saved duty and current threshold. The
   move stops at the first target-count crossing. A target already reached does
   not drive. A missing reference, unconfigured scale, zero duty in the required
   direction, out-of-limit target, unavailable ADC or fault prevents starting.
   A slightly over-limit current position may return inward to a valid target;
   the old blanket current-position rejection could strand M2/M3 after coasting.
   Start errors now identify the failing check instead of CHECK SETTINGS/ADC.
5. During a move, any raw screen touch stops it and consumes that contact through
   release. No touch coordinates are required for this stop. No preset renewal
   runs in SysTick: a stalled foreground still loses the 50-ms lease.
6. Referenced manual and automatic commands stop at configured soft bounds.
   Losing a valid referenced encoder during motion faults. Presets also stop for
   no new best count for 1 s, wrong-way retreat from best count by at least 0.1 cm
   (minimum four counts), or the configured preset maximum run time (full-span1–3600 s/default 120, now scaled by distance+10%+startup/ramp). The 1-s progress guard may
   reject extremely slow/coarse encoders; tune only from measured behavior.
7. Clean stopped-height checkpoints restore on boot, with no 90-cm assumption.
   Encoder ZERO/sign changes or changed scale invalidate height in RAM/NVM;
   cosmetic settings preserve it. A marker saved before motion remains dirty
   until checkpoint completion: power loss mid-move requires measured confirmation
   (CHECK HEIGHT, prefilled with the last saved height). Movement while unpowered
   is unobservable. Failed marker writes inhibit starting; flash writes never
   happen with motor outputs active. Fresh touch is required after manual marker
   writes. Periodic idle/soft-bound holds do not cause repeated writes.
8. Height text/style is cached. Unchanged SET HEIGHT or numbers are not erased
   and redrawn every 200 ms. Changed equal-width values overwrite glyphs with
   their background, avoiding a full-area blank before every update.

Stopping switches PWM and direction outputs off. Presets now have a configurable
position-linear deceleration ramp; active position holding, stopping-distance
compensation and reverse correction remain unimplemented.
Encoder quantization and mechanical coasting determine actual final accuracy.
Set limits inside physical travel with measured stopping margin. User-entered
height/scale/sign and a missed encoder edge can make software height wrong;
physical end switches are now implemented; calibrated obstruction supervision remains future work.
An overcurrent/stall event does not establish an end-stop reference.

### Configurable distance-based deceleration

Open Motion control / Speed profile / Deceleration / Distance; enter 0.0–180.0 cm in 0.1-cm steps, then
OK and parent Save. Default/migration is 0.0 (off), retaining the hardware-tested
constant-duty behavior until explicitly enabled. This does not invalidate height.

At preset start, capture the logical direction's cruise duty and compute
ramp_counts = min(ceil(distance_mm * counts_per_cm_centi / 1000), initial_remaining_counts).
Zero configured distance disables the ramp. At each 1-ms motor tick, after target
and bound stop checks, duty is cruise outside the zone and
floor + ceil((cruise - floor) * remaining_counts / ramp_counts) inside it, where
floor = min(saved MIN PWM, logical direction cruise duty). Target crossing stops PWM
before the ratio can underflow/reverse. Short moves therefore decelerate across their
entire travel; when ramp-up is enabled, the time ramp also constrains startup. Conversions/products use 64 bits; no flash
writes, ADC waits or LCD work run in this tick path.

For 20 -> 50 cm with 5-cm deceleration, 50% cruise duty and 20% MIN PWM, output
is 50% through 45 cm, 44% at 46 cm, 38% at 47 cm, 32% at 48 cm, 26% at 49 cm
and off at 50 cm. MIN PWM is after DECEL DISTANCE, 0–100% in 1% steps, default
zero (old ramp behavior). A floor at/above cruise keeps that lower cruise duty
constant until target; zero cruise still prevents starting.
The lower direction uses the same remaining-distance calculation with its own
saved cruise duty. Manual holds and both test pages also use the configured startup time ramp.

Rounding retains at least the configured effective floor before the final encoder
edge (at least 1% when floor is zero). Stops/faults always override this floor. This scales PWM, not measured velocity: load, friction and motor torque
can prevent reaching the target at very low duty. The existing no-progress fault
then stops/latches rather than forcing a boost/retry. Choose MIN PWM from the
actual motor/load; an insufficient configured minimum does not defeat the guard. Current protection, lease,
wrong-sign, soft limits, touch stop and run-time guards stay active. Hardware
validation of ramp shape and final approach torque is still pending.

### Bench validation before loaded operation

First build/link with the target ARM toolchain and verify the 62-KB firmware limit.
Compare Motor Test current against an independent motor-current measurement in
both directions. Set low, appropriate thresholds and confirm each latches a stop;
confirm no restart while held. Then configure scale/directions, measure/reference
height and try a short nearby preset with unobstructed travel and immediate power
removal available. After baseline movement, save DECEL DISTANCE and probe PA15
PWM at known remaining distances; verify both directions, target stop and whether
low-duty torque is sufficient. Confirm target stop/coasting, touch stop, changed direction,
clean reboot restoration / interrupted-move confirmation and stopped encoder/disconnected-current responses. Tests
below are offline evidence, not confirmation of these new functions on hardware.

See [VNH7070AS current-sense specifications](https://www.st.com/resource/en/datasheet/vnh7070as.pdf).

## Driver interface

Hardware: Desk_controller rev 1.1.0. The MCU net assignments and U3 pin functions
were checked against the repository schematics. The driver's symbol is VNH7070;
the matching pinout and behavior are specified in ST's
[VNH7070AS datasheet, DocID 028088 Rev 5](https://www.st.com/resource/en/datasheet/vnh7070as.pdf).
See Table 3 for pins, Table 8 for PWM frequency, and Table 11 for the truth table.
The device supports PWM up to 20 kHz; this implementation uses 15 kHz. Its
standby-exit recommendation is direction first, then PWM after 20 microseconds.
The controller waits two SysTick counts after setting direction (at least about
1 ms with a 1 ms tick) before enabling PWM.

[STM32G431 datasheet](https://www.st.com/resource/en/datasheet/stm32g431c8.pdf)
alternate-function tables assign PA15 AF1 to TIM2 CH1. APB1 timer clock is
150 MHz, prescaler 0 and ARR 9999, giving 10000 timer counts per period.
`Touch.ioc` has the same channel, period and initial compare of zero.

| State | PA15 / PWM | PB5 / INa | PB4 / INb | PA1 / SEL0 |
| --- | --- | --- | --- | --- |
| Stopped, boot, ordinary menus, touch calibration, screensaver | Low | Low | Low | Low |
| Preparing raise | Low | High | Low | High |
| Holding LIFT | Configured raise duty | High | Low | High |
| Preparing lower | Low | Low | High | Low |
| Holding LOWER | Configured lower duty | Low | High | Low |
| Reversal waiting interval | Low | Low | Low | Low |
| Fault | Low | Low | Low | Low |

Raise/lower are logical conventions. Actual mechanical direction depends on the
motor wiring and must be confirmed later. SEL0 selects the active high-side's
sense channel, including when MOTOR is reversed. PA0/ADC1 now samples CS for
the diagnostic current readout.
Stopped means the VNH7070 all-off/standby combination, not active braking. PWM is
forced low before either direction input changes. At 0% duty no direction is
asserted; 100% is a continuous high level while the button is held.

## Timing and stopping

A movement command requires three consecutive valid touch readings on the same
movement button. Each subsequent valid reading renews a 50 ms command lease.
Release, movement outside that button or invalid coordinates now request the
fixed50ms PWM taper. UI polling does not wait or restart it; modal/flash transitions
wait cooperatively for physical OFF before proceeding. The next motor-loop
iteration follows a10ms delay plus touch acquisition/border drawing, so physical
release-to-zero includes detection latency plus the taper (unless a hard guard
ends it early). Measure actual latency rather than assuming exactly50ms from the
finger physically leaving. Maximum-runtime expiry also uses50ms; overcurrent1ms,
other hard faults immediate. See the latest delivery below.

SysTick checks command expiry every millisecond independently of foreground
LCD/SPI work. If no valid command arrives for 50 ms, it forces PWM/directions low
and latches a timeout fault. Holding a button cannot restart from that fault:
release contact and press again. The UI shows RELEASE TO RETRY. Other motor
faults show MOTOR FAULT: RESET and require reset. SysTick itself must still run;
this is not a hardware watchdog or protection against every CPU/interrupt failure.

Changing direction requires a nominal 250 ms interval with all outputs low,
followed by the direction setup interval. The timing uses unsigned differences
and is tested across tick wraparound. Releasing while waiting cancels the pending
start. Repeated stop commands do not postpone or bypass the original interval.

Motor access shared between foreground and SysTick uses brief interrupt-masked
sections. PWM generation is hardware TIM2, not software bit-banging. Duty changes
use compare preload and do not restart each period. Stops disable the timer
channel and restore PA15 as a driven-low GPIO, including from 100% duty.

Ordinary menus, flash saves and screensavers start with the motor stopped.
Combined Motor test and explicit height teaching are held-jog exceptions.
Screensavers can start only in the stopped state. Wake contact still cannot
activate motion. Error_Handler, NMI and the Cortex fault handlers request an
emergency stop before entering their existing loops. Reset starts again with
low GPIO latches; hardware pulls determine pin levels before firmware takes over.

## Probe without the driver installed

Use board ground as the scope reference. Probe the MCU side first, then the
corresponding empty U3 pads if the series components are fitted:

| Signal | MCU pin | Empty U3 pad |
| --- | --- | --- |
| PWM | PA15 | 11 (`PWM''`) |
| INa | PB5 | 3 (`INa'`) |
| INb | PB4 | 6 (`INb'`) |
| SEL0 | PA1 | 14 (`SEL0''`) |

Signals pass through the board's input networks, so compare MCU and U3-pad edges.
Expected logic levels at MCU pins are approximately 0/3.3 V.

1. Reset with no touch. Confirm all four signals stay low during initialization,
   calibration (if needed) and normal idle operation. Also reset while holding
   the screen: calibration recovery must not command PWM.
2. Save raise speed 25% and lower speed 75%. Hold each movement button. Confirm
   the direction and SEL0 table above, and direction becoming valid before PWM.
3. PWM period should be approximately 66.67 microseconds (15 kHz). At 25%, high
   time is about 16.67 microseconds; at 50%, 33.33 microseconds; at 75%, 50
   microseconds. Check 0% stays low and 100% stays high only while commanded.
4. Trigger on PWM stopping when the finger releases or slides out of the button.
   Record release-to-low latency. Both direction inputs must subsequently be low.
5. Move directly from LIFT to LOWER while keeping contact. Check the stopped
   interval is approximately 250 ms before the opposite direction is prepared,
   then the setup delay before PWM. Release during that interval: no later pulse
   should appear.
6. Open settings, run calibration, let each screensaver start, and wake over a
   movement button. All should leave motor outputs stopped except an explicit
   RAISE/LOWER hold in MOTOR TEST. A second deliberate
   press after waking can command motion.

To test the independent lease on hardware, temporarily block foreground code
for longer than 50 ms while leaving SysTick enabled (for example a deliberate
HAL_Delay in the main touch loop in a disposable test build). Do not use a
normal debugger halt as a substitute: it can stop SysTick too. The host tests
already exercise a blocked foreground and require a fresh press after timeout.

## Build and tests

The Debug configuration uses size optimization (`-Os`) with debug symbols (`-g3`).
The unoptimized `-O0` firmware exceeds the 62 KB application region; keep the
last 2 KB reserved for persistent calibration/settings. Optimized debugging may
step less predictably or omit some variables. Both the CubeIDE C/C++ settings
and tracked Debug C make fragments select `-Os` so regeneration retains it.

After pulling a build-settings change, close/reopen the project (or restart
CubeIDE), clean/rebuild all files, and program only after the link succeeds.
Check compiler command lines show `-Os`. A clean build is needed to replace old
`-O0` objects; an incremental build can leave a mixture of optimization levels.
Refresh the project, clean/rebuild and program the new ELF. No CubeMX code
regeneration is needed. Motor_Init lives in main's USER CODE block and owns the
TIM2 setup and GPIO gating. If regenerating, preserve the existing flash-page
reservation and verify generated TIM2 CH1 still has zero initial pulse and no
automatic start. The two motor source files are also included in the tracked
Debug make fragment/object list; CubeIDE managed builds can regenerate these.

Run with Python 3 and host GCC:

```sh
python3 tests/test_encoder.py
python3 tests/test_limit_switches.py
python3 tests/test_switch_hmi.py
python3 tests/test_motor_encoder_hmi.py
python3 tests/test_motor_control.py
python3 tests/test_motor_hmi.py
python3 tests/test_board_port.py
python3 tests/test_display_timing.py
python3 tests/test_touch_calibration.py
python3 tests/test_settings.py
python3 tests/test_screensaver.py
```

The motor tests execute the actual controller and hardware backend with
instrumented LL I/O, and the actual HMI/controller with scripted contacts. They
check startup, PWM registers and ordering, duty changes, clock guards, reversal,
0/100% behavior, lease expiry, emergency faults, release acknowledgement, invalid
touches, drag-off, blocked touch acquisition and tick wrap. Existing UI/flash/SPI
checks remain applicable. Host syntax checks use the repository's STM32 headers.
A full ARM build and physical waveform tests have not been run here.


## Current readout and direction settings

See [BOARD_PORT.md](BOARD_PORT.md#direction-setup-and-measured-current-driver-branch)
for the two independent flip flags, save/cancel semantics and ADC scaling.
Motor Test replaces the cnt/s row with current in amps, retaining counts and
relative travel. The same nominal current now feeds software shutdown; it still
needs independent accuracy/threshold validation. Compare readings with a
meter/bench supply before using the estimate as a protection input.

Hardware check for this change: set low suitable duty, confirm actual Raise,
flip MOTOR only if logical Raise moves down, then Save. Confirm both commands
and release stopping. Independently flip ENCODER only if actual upward movement
reduces COUNT/REL cm, then Save and verify both directions. Reboot and recheck.
Observe CURRENT in both directions and compare with an independent measurement;
check OFF after stopping. Do not confuse desk supply current under PWM with
motor winding current: the selected high-side sense measures the latter.

Preset full-travel reference time is saved under Motion control page 2 -> Max run
time, whole seconds1–3600. Per-move travel allowance is distance/configured span
*full time*1.10, plus ramp; clock starts after actual setup/reversal. Expiry
stops/latches, manual holds excluded. Separate1-s progress guard remains.
Successful on-screen Reset removes the button immediately after the 3-s hold;
release and a fresh press are still required before another movement.


## Combined test and menu Reset refinement (2026-11-28)

Motor test is the only motor/encoder readout/control diagnostic. Former Encoder
entry was functionally identical; top-right slot is now empty, preserving the
Limit switches and Fault / Reset locations. All fresh-touch/current/lease/limit
protection and readouts remain. Fault / Reset now offers the same guarded 3-s hold
as Home; successful acknowledgement hides before release, consumes the remaining
contact and never resumes an old command. Failed health checks keep Reset and
show RESET BLOCKED. Home TOUCH TO STOP is 5px higher at y125.
25 host suites/STM32-header syntax pass; ARM build/actual flash fit and hardware
validation pending. Pending height-unit placement is still tracked as UI-13.


## Completed recent refinements and target build (2026-11-28)

All collected recent refinements implemented in the latest source (see handover
for exact SHA): Time travel replaces Blank; time 0 disables saver; concise titles;
one four-tile Overrides page with CAL/MAN only on Encoder (numeric cnt/cm inside
editor); Motor test height value stays x110, cm at x286 with protected tail.
Current-height action is now the Overrides bottom-left tile, not page2.

MAX RUN TIME is full-travel reference time for configured Max-Min span, 1–3600 s,
default 120. Each preset gets actual distance/span*full time*1.10, rounded up to ms,
plus configured ramp time. Clock begins after actual direction setup, so startup/
reversal is added automatically. Already-reached targets never drive; independent
progress/current/lease/limits remain. Manual/teaching runtime scope unchanged.

26 host suites and real Arm GNU 13.2.1 -Os Cortex-M4 compilation/link pass. FLASH
61180/63488B leaves 2308B; linker RAM 21728/32768B leaves 11040B. Time travel flash
increment 192B, const table 32B, individual function stack48B, no per-star RAM.
Report: docs/ARM_BUILD_REPORT.json. Reproduce in complete checkout with:

```sh
python3 scripts/check_firmware_build.py --toolchain-dir /path/to/arm/bin --out /tmp/touch-build
```

CubeIDE 14.3 may generate different size; Clean/Build/check its actual image before
flashing. Hardware validation for these changes remains pending. Set realistic
full-travel time for duty/load/decel and check shorter-preset budgets on bench.


Latest envelope/acquisition build: source `c01e7fc5470ba708df5c58da044a66a104df549d`,35 host suites and real ARM
link pass; hardware validation pending. See docs/SESSION_STATE.md.


## Latest delivery:620-ohm conversion and1ms overcurrent taper (2026-11-30)

Implementation source `e3a0bade62fd9b0105cb824bcc8efa8e6c08f855`; following documentation commit records it.
All37 host regression suites pass; actual ARM13.2.1 -Os/hard-float/nano link:
FLASH59968/63488 bytes (3520 free), linker RAM21960/32768 (10808 free),
text59536/data432/bss21528. Delta versus59512/21944 envelope image:+456 FLASH,
+16 RAM. Linker RAM includes heap/stack reservation; peak stack/IRQ latency still
requires measurement. No hardware programmed or CI run. **Implemented/offline-
tested/ARM-linked; new conversion and taper remain hardware-validation pending.**

Shared MOTOR_CURRENT_SENSE_OHMS now620, matching the fitted burden resistor.
Normal-motion/display and native-rate sound protection use the same correction;
nominal mA=round(raw*3300*1540/(4095*620)),raw1000 ->2002mA. Current ceilings
remain labelled amps, sound cap3A is now nominally3A on this board. Existing saved
values/version18/layout are unchanged; limits now act at~75.6% of the physical
current they permitted with the erroneous820-ohm conversion. Melody waveform,
frequencies, durations and duty values are unchanged; recheck sound current margin.
Sense-ratio accuracy and diagnostic-voltage input protection remain separate work.

On the FIRST ordinary-motion OVERCURRENT trip, latch the fault immediately and
reject new commands. Instead of immediate GPIO off, retain direction and use TIM6
to write decreasing PWM compares at250us intervals:75%,50%,25%,0% of the applied
starting duty. Example95% ->71.25% ->47.5% ->23.75% ->OFF. PWM compare preload
remains enabled: intermediate steps latch at the next15kHz period boundary
(<=66.7us after the scheduled write); no asynchronous mid-cycle compare glitch.
Final OFF forces PWM/INA/INB low at nominal1ms after trip, subject to IRQ latency.
This is a four-step linear PWM taper, not closed-loop linear motor-current decay,
active electrical braking or an adjustable menu setting. Minimum-PWM floor does
not apply; taper must reach zero. Do not claim it has fixed the brick shutdown.

ADC acquisition continues during the taper. Any active clipping/malformed sample,
ADC overrun/missing acquisition, timer IRQ>=50us late, asserted physical limit,
explicit Stop/release or emergency cuts output immediately. Startup clipping
permission does not excuse clipping while tapering a fault. SysTick forces OFF
if the ramp IRQ does not finish within2 tick milliseconds (a failure backstop,
not the normal duration). First OVERCURRENT latch remains for diagnostic/reset;
hard abort of the taper does not silently clear it. Sound overcurrent/clipping
and other fault types keep their immediate shutdown; no audio excitation through
latched faults is introduced.

Preset cleanup waits for the backend taper to finish rather than issuing its own
immediate Stop early. Held-button fault polling likewise does not truncate it;
actual release/Stop retains priority. Direction/applied-drive status stays visible
until physical OFF, preventing a premature stopped checkpoint. Later movement
requires healthy3s held Reset and a fresh command. TIM2 preload and TIM6/ADC restart
are checked by full controller/backend tests after repeated clipping/current faults.

New test_overcurrent_cutoff.py checks all four compare writes, retained direction,
ADC samples during taper, no command resurrection, preset wait,620-ohm numerical
scaling, post-reset restart, and immediate stop/release/emergency/limit/clip/error/
watchdog/overrun overrides. Earlier37-suite regression includes sound ownership,
clipping classification, calibration/height persistence, envelope boundaries,
settings migration and UI. Register seams do not model physical rail regeneration
or Dell brick protection.

Bench next: pull/Clean/Build/flash exact source; verify own CubeIDE image fits.
Recheck displayed current against an independent measurement; review saved limits
before exercising startup. Capture rail/CS/PWM at high actual sample rate through
an intentional low-risk OVERCURRENT cutoff: confirm decreasing PWM followed by
OFF at~1ms, fault latch, Reset and fresh manual/preset retry. Recheck immediate
hard stops and accepted sounds/current margin. Compare brick shutdown/rail bump
with previous captures. Input diagnostic pulse protection (HW-03) and the brick's
actual shutdown mechanism (FW-11) remain unresolved hardware concerns.


## Latest delivery:50ms user and maximum-runtime stops (2026-11-30)

Implementation source `47862bd19cc8baba0315f6f6de82d7af2ca22b27`; the following documentation commit records it.
All39 host regression suites pass. Actual ARM13.2.1 -Os/hard-float/nano link:
FLASH60924/63488 bytes (2564 free), linker RAM21968/32768 (10800 free),
text60492/data432/bss21536. Delta versus59968/21960 image:+956 FLASH,+8 RAM.
No hardware programmed/CI run. New50ms paths are **implemented/offline-tested/
ARM-linked; hardware validation pending**. Earlier user's no-brick-trip result
applies to the previous1ms overcurrent delivery, not new50ms release/runtime tests.

Raise/Lower release, dragging off the control/losing valid coordinates, and preset
raw "touch to stop" now request a fixed50ms linear PWM taper. Same jog controls in
Motor Test and height teaching use it too.200 TIM6 updates at250us: compare follows
D_start*(200-n)/200 then physical OFF at nominal50ms, subject to IRQ latency and
hard overrides. PWM preload remains enabled, intermediate changes latch at next
15kHz cycle (<=66.7us); direction held until OFF. Minimum-PWM floor does not apply.
This is linear commanded PWM, not a guaranteed linear speed/current trajectory.
User deliberately requested a controlled stop instead of instantaneous release;
encoder counts during the tail remain in final height and stopped checkpoints.

User additionally requested maximum-runtime expiry use50ms: RUN TIME latches at
expiry and immediately blocks commands, but tapers output rather than instantly
cutting it. Runtime still applies to automatic presets only, with the existing
configured-span proportional budget/ramp/startup allowances. The50ms stop tail
follows that budget; physical/height/target guards can end it earlier.

MOTOR_STOPPING is a non-persisted state for normal user stops. Repeated release/
stop polling cannot restart/extend the taper. Movement requests are ignored until
it finishes; opposite direction retains250ms dead time measured from physical OFF.
Any pre-existing1ms overcurrent taper stays shorter; user release does not replace
or truncate it. Ordinary overcurrent remains1ms. Overcurrent detected during a
50ms user/runtime taper switches to1ms from the CURRENT reduced compare, never
jumps to pre-stop duty. Runtime-first fault remains latched if escalation occurs.

ADC acquisition/active clipping, current-envelope decisions and encoder tracking
continue during50ms. Referenced encoder epoch/health, physical switches, configured
height bounds and original cancelled preset target remain guarded. Hard clipping,
acquisition failure/staleness/overrun, late timer, bad encoder, emergency and
command/service faults stop immediately. Startup clipping permission does not
excuse clipping during any stop taper.2ms sample freshness applies to runtime
fault tapers too; selected-duration+1tick is a separate completion backstop.
Normal preset arrivals and height-limit stops retain existing immediate boundary
stopping after approach deceleration; no travel beyond a target/limit is authorised
by the new50ms tail. Internal Motor_Stop remains immediate; UI uses Motor_UserStop.

HMI release/drag polling requests stop non-blockingly. Menu/calibration/edit/flash
transitions wait cooperatively for physical OFF, servicing motor/audio, then
finalise stopped status before flash can run. Touch cancellation consumes its
contact even when released before50ms. Motor Test displays STOPPING and decreasing
PWM. Idle release polling must NOT cancel queued/playing notifications; regression
caught and corrected that interaction. Sound waveforms/current protection/fault
shutdowns remain immediate as before. Shared620ohm conversion retained. Settings
v18/layout/migration and saved values unchanged; no new duration setting.

New test_user_stop_backend.py executes production controller and TIM2/TIM6/ADC
backend register seams: both directions/all200 steps, repeated stops/new-command
inhibition, height counts, boundary/target cap, actual-off reversal delay, runtime
latch/taper,1ms escalation without duty jump, hard overrides, lost-ADC runtime
abort and tick wrap. test_user_stop_hmi.py runs real HMI with a timed backend seam:
manual release/drag/invalid contact, preset raw-touch consumption, menu transitions,
no early hard cleanup and no flash while physical stop is pending. Earlier37
suites retain coverage; total39 pass. Register seams do not validate rail energy,
physical deceleration, real IRQ latency or the driver's diagnostic output.

Bench next: pull/Clean/Build/flash exact source; verify CubeIDE image size. Capture
PWM/CS/rail for manual Raise and Lower release, preset touch cancellation and a
short configured-runtime expiry. Confirm~50ms PWM decline, zero at end, live/final
height, new-command/reversal behaviour, latched runtime Reset/retry and no brick
trip. Recheck1ms overcurrent and immediate hard-stop overrides. The~4V diagnostic
pulse may remain because off-state diagnostics need not indicate a protection
fault; a PWM taper is not ADC input protection. HW-03 remains open. Record actual
results separately from host/ARM evidence; do not claim supply problem universally
resolved from the prior single1ms trial.
