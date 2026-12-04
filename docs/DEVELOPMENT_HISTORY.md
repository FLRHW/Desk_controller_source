# Historical development notes

> Historical archive from FLRHW/Touch. Current firmware development is at
> FLRHW/Desk_controller_source on driver. Names and branch/PR references below
> describe their original dates; read PROJECT_HANDOVER.md and SESSION_STATE.md
> for the current repository and status.

Archived on 2026-11-28 from PROJECT_HANDOVER.md before ramp-up and two-point
height calibration. Statements about the then-current implementation, planned
features and approvals below are historical, and may be superseded. Read
PROJECT_HANDOVER.md and SESSION_STATE.md for the actual current firmware.

# Desk controller firmware handover

Repository: FLRHW/Touch. Active branch: `driver`; draft PR #3 targets
`port/desk-controller`. Hardware schematics: FLRHW/Desk_controller, rev 1.1.0.
Read this and SESSION_STATE.md before continuing. Keep both synchronized with
committed source after significant changes, design decisions and hardware tests;
conversation history is not the sole project record.

## Latest refinements and configurable preset run time (2026-11-28)

Current implementation source: `ac5099b9c9c8816fb9c573ba360023ad92e461ae` on `driver`.
This supersedes the earlier delivery's fixed runtime and previous row placements.

User confirmed preset-only maximum run time, 1–3600 seconds in whole seconds,
default 120. Runtime starts at preset command start (includes setup/reversal) and
SysTick stops/latches RUN TIME on expiry. Manual holds are excluded. Existing
1-second progress guard, current/sense and 50-ms lease are unchanged. Save/reboot,
range filtering, exact 1/120/3600-second cutoffs, tick wraparound and manual scope
are offline-tested; this is not motor hardware validation.

Config version 14 extends DeviceSettings from 48 to 52 bytes. The first 48 bytes
are unchanged; max_run_seconds uint16 is at 48, reserved zero uint16 at 50. Record
padding shrinks to 12, retaining 128-byte records/CRC offset 112 and the existing
15-slot 2-KB journal/62-KB firmware region. Versions 1–13 load with 120 s regardless
of their old padding; palettes, calibration, height, directions and minimum PWM
are preserved. No continuous flash writes or .ioc/pin/clock changes.

Refinements: screensaver type and time numbers share right edge x=232 (units
x=243); ordinary rows are single-line vertically centred. Override label becomes
ENCODER with MAN plus active scale (or NOT SET); it uses centred two-line groups,
as does RESTORE CAL/NOT IMPLEMENTED. CAL must only be shown once real learned
calibration/provenance exists. No such calibration is fabricated in this version.
Diagnostics removes Current sensing; running amps remain in Motor test. Mode
moves bottom-right on Motion page 1; Current envelope moves bottom-left with its
label wrapped across two lines. Height-limit/diagnostic/tile text is centred.

After a successful 3-second Reset the button disappears immediately, before
finger release. The contact is still consumed through release, so movement needs
a fresh press. Reset refusal gates remain. All 20 host suites and STM32-header
syntax checks passed (host intrinsic stubs). Target build/link and hardware
validation remain pending; there is no ARM compiler here. User observations on
previous layout/reset behavior are not proof of new protection/accuracy validation.

## Current firmware delivery: layered UI and held fault reset (2026-11-28)

Implementation source commit: `5f0c9e54a34d39c9417db6bf8d667d7fe35f71c3` on `driver`.
User authorized the reviewed UI with existing functions and clearly unfinished
entries, then additionally requested on-screen fault reset in this version.

- Reviewed root/UI/colours/calibration/preset/speed/deceleration tiles and two
  Motion pages are implemented in `hmi.c`. Next cycles only actual pages; no 1/1.
  Unsaved * is retained. Child Back preserves drafts and the parent's page;
  root Cancel discards. Save from any menu validates/persists and returns home.
- Each direction's Envelope has Point 1/2 marked PLANNED (opens NOT IMPLEMENTED),
  and Point 3 -> Steady current mapped to the original current-limit fields.
  Point 3 acts throughout every movement, with the previous 40-ms/2x cutoff
  behavior; it does not wait for an envelope time. 0.1–5 A in 0.1-A steps.
  There is no new envelope state, curve, inrush allowance, NVM format or migration.
- Presets keep home visible with MOVING TO Mx and TOUCH TO STOP; any raw touch
  still cancels. Manual holds update cached height at 200-ms intervals, without
  the touch-to-stop hint. Renewal still requires fresh coordinates; the 50-ms
  independent lease remains effective during blocked drawing.
- Motor test is Lower left / Raise right, Back only, plus current/count/absolute
  referenced height and encoder input/status. It uses saved motor settings;
  unsaved drafts do not drive hardware. Encoder diagnostics remain read-only;
  legacy ZERO/SCALE test footer actions were removed. Manual scale editing remains
  under Motion page 2 -> Calibration overrides, with an invalidation warning.
- Reset appears on home for motor faults. Continuous valid contact for 3 seconds
  calls stopped-only Motor_ResetFault. It clears no command/preset back into
  motion, consumes contact through release, and requires a fresh movement press.
  Persistent/unavailable/clipped ADC, unhealthy encoder, clock and emergency
  faults refuse reset. Encoder count/sign/reference are not silently reset;
  invalid height still requires a measured reference. Reversal dead time is kept.
  Sensor checks at rest do not establish that the load is now safe: the existing
  current/progress guards still act after a fresh start. Flash-save errors remain
  distinct from a motor fault and are not erased by this acknowledgement.
- Timed mode, two-point height teach/results, ramp-up, Points 1/2, sounds, configurable
  maximum runtime, learned-calibration Restore and limit-switch support remain
  clearly unfinished. Encoder stays the only active mode. No fabricated physical
  calibration or timed movement is enabled. Fault reset is implemented, not planned.
- 18 host suites and STM32/CMSIS/LL-header syntax checks passed. Syntax checks use
  host-only atomic-intrinsic stubs; they are not ARM compilation. Target ELF/link
  and the 62-KB firmware fit remain unverified (no ARM compiler in this environment).
  No hardware validation for this delivery; do not infer it from earlier bench results.

The later design-history notes below record prior stages; this current delivery
supersedes statements that the new UI/home/reset changes exist only in preview.
[SESSION_STATE.md](SESSION_STATE.md) is the current checkpoint and bench plan.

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
- Menu is now layered, matching the reviewed tile layout. Root: Height presets,
  UI, Motion control, Calibration. Motion has two four-tile pages; see current
  delivery below and SESSION_STATE.md. Unfinished actions say NOT IMPLEMENTED.
- Currents: independent logical raise/lower 0.1–5.0 A in 0.1-A steps. Heights and
  targets: whole cm, 0–180, max > min, each preset within min/max. Duty 0–100% is
  not regulated speed. Scale 0.10–1,000,000.00 decoded counts/cm, step 0.01,
  explicitly marked configured; do not multiply an already x4 scale by four.
- Decel distance: 0.0–180.0 cm, step 0.1, default/migration 0.0 disables. Save
  applies to both preset directions while retaining the current height reference.
- Min PWM: 0–100%, step 1%, default/migration 0. Effective approach floor is the
  smaller of this setting and the logical direction cruise duty, never a boost.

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

Incremental counts alone cannot establish absolute height. Tap SET HEIGHT on the
main screen while stopped and enter a measured whole-cm height within limits;
configured scale is required. This reference is saved in NVM. After moves, save
the encoder-derived position once stopped and unchanged for 300 ms; normal boot
restores the last clean checkpoint at 0.01-cm precision. Main height shows one
decimal, including preset progress on the retained home screen. Rendering caches displayed text/style and writes
only changed glyphs; do not reinstate a periodic full-area blank/repaint.

Before any referenced movement, commit a dirty marker while outputs are off.
Only a later stopped checkpoint clears it. Interrupted movement leaves CHECK
HEIGHT at next boot, with the last saved value prefilled for measured confirmation.
Missing/failed marker writes block starting. No flash operation runs while motor
outputs are active; manual holds are freshly sampled after flash before enabling
PWM. Repeated idle polling/holding at a soft bound does not cycle flash writes.
Motion or back-driving while power is off cannot be tracked by this encoder.
The former per-boot RAM-only policy was superseded by the user's NVM request.

Reference count/height/encoder epoch define an absolute coordinate. Encoder ZERO,
encoder-sign change or scale change/unconfiguration invalidate it in RAM/NVM.
A clean checkpoint survives reboot; a dirty one requires confirmation. Cosmetic
changes preserve it. Bounds changes recompute thresholds. Referenced
manual moves obey min/max; unreferenced manual holds remain available for setup.
Losing a referenced encoder during movement faults instead of silently dropping
soft limits. ZERO is separate from referencing and is guarded while stopped.

M1/M2/M3 stable taps start automatic moves on release. Missing reference, invalid
scale/target, unavailable ADC, zero required duty or motor fault prevents starting.
Each rejection states its actual reason (ADC NOT READY, RAISE/LOWER SPEED IS ZERO,
TARGET OUTSIDE LIMITS, SET CURRENT HEIGHT, etc.). An already reached target needs
no ADC or PWM. Small overtravel beyond a software bound permits a preset inward
so coasting does not trap the mechanism; targets remain restricted to min/max. Motion uses the logical saved duty and stops on the first target-count
crossing; reaching the target requires no direction correction. Any raw touch
stops a preset, even with invalid coordinates, and is consumed through release.
Dragging away from a memory tap cancels it. Screensavers do not interrupt motion.

Preset deceleration is position-linear PWM. Capture the logical configured
cruise duty at start. Ramp span is the smaller of the configured distance (rounded
up to an encoder count) and the entire initial move. Outside the span retain
cruise; inside use floor + ceil((cruise - floor) * remaining / span) at each 1-ms
tick, where floor = min(MIN PWM, cruise). Target/limit
crossing stops before computing the ramp; no direction reversal is inferred.
With 20 -> 50 cm, D=5 cm, 50% cruise and 20% MIN PWM, output is 50% through
45 cm, then 44/38/32/26% at 46/47/48/49 cm and off at 50. Short moves ramp over the whole trip.
Zero deceleration distance disables the ramp; manual holds/Motor Test are unchanged. Conversion and ratio
products use 64 bits. No flash, waiting or drawing runs in the ramp tick.

This is not closed-loop speed control. Whole-percent rounding retains at least
the effective minimum until the final encoder edge (at least 1% if the setting
is zero). A minimum at/above cruise leaves cruise unchanged; it never overrides
zero-speed/stop/fault. Low-duty friction/torque may still stall if the selected
minimum is insufficient, triggering the existing no-progress fault. Encoder resolution, inertia and load affect physical results.
Verify/tune on hardware before claiming smooth velocity or stopping accuracy.

Preset renewal runs only in Motor_Service foreground calls. SysTick independently
checks target/soft bounds, the 50-ms service/command lease, encoder validity,
no new best count for 1000 ms, wrong-direction retreat from best count by at least
0.1 cm (minimum four counts), and configured preset total run time (1–3600 s). These faults stop and
latch; they never infer an end-stop height or automatically reverse. The progress
timeout may reject unusually slow/coarse encoder systems and needs bench tuning.

Stopping de-energizes outputs; there is no active holding, stopping-distance
compensation or reverse correction. A configurable PWM approach ramp is present. Actual accuracy includes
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
faults require deliberate acknowledgement after investigation. Hold the home
Reset for 3 seconds; see eligibility below. Lease timeout also recovers on release.
Timing constants are exposed in motor_control.h.

The same nominal estimate feeds display and thresholds; it needs independent
measurement before loaded use. K varies substantially at low current; ST's sense
table covers 7–18 V, while the board rail is labelled S19V5. ADC clipping is not
classified as a specific driver fault. A sensor stuck at plausible zero is not
detected. Default 0.1 A is retained and may trip on startup; deliberately configure
appropriate measured limits rather than silently raising them. PWM motor winding
current differs from supply input current. See MOTOR_BRINGUP.md and ST datasheet.

## Persistence and known limitations

Version 14 uses 52-byte settings, preserving the version-13 48-byte prefix.
Runtime is at offsets 48–49, reserved zero 50–51; older records default to 120 s. The existing first 46 bytes, including
saved height and deceleration distance, are unchanged; bytes 36–43 hold signed stopped height (0.01 cm),
saved/dirty flags and reserved zeros. Bytes 44–45 hold uint16 distance in mm; byte 46
now holds MIN PWM (former reserved byte), byte 47 stays reserved zero. Versions
1–12 default MIN PWM off; versions 1–11 default deceleration off, preserving data/height.
Record size 128, CRC offset 112, commit marker last. Versions 1–10 default height
metadata to unknown (never read old padding as position); calibration/settings/colours/directions are preserved through existing
migrations. Position/checkpoint saves share the same append-only journal as
settings. Pending settings drafts merge the latest position before Save; scale/
encoder-sign changes clear its validity. No continuous flash writes during motion.

Journal has 15 slots in a single reserved page. Rollover erase is not power-fail
atomic. Normal boot reads without writing. Saves happen with MCU motor outputs
stopped; external motion during flash/debug stalls can still lose counts.
Signed 16-bit extension requires fewer than 32768 net counts between samples;
half-wrap/overflow faults do not detect all missed-edge/electrical failures.

## Evidence and continuation

User confirmed touch/calibration/settings, manual signal outputs and encoder
operation. On 2026-11-25 the fitted driver was reported to run from Lower/Raise;
this predates current shutdown, referenced presets and the new direction/current
readout changes. On 966abcb the user reported continuous height flicker and M2/M3
refused with a generic settings/ADC message. Repeated redraw is confirmed in code;
the exact earlier rejection cause was not isolated. After 2bfc1cf the user
confirmed M2/M3 operation and height persistence now work. This confirms basic
preset/restore functionality, not exact accuracy, power-failure corner cases or
calibrated current cutoff. Deceleration and configurable minimum PWM are implemented/offline-tested only;
no hardware validation or loaded protection/accuracy claim is made.

Historical display issue: near-full-red violet sometimes appeared blue. Pure
F81F looked magenta. RGBSET startup LUT programming was added before this work;
its effect is still not conclusively confirmed. User's custom palette is kept.

Host tests exercise actual state machines, timing, UI, flash migrations, ADC LL
setup and pixel streams with instrumented I/O. They do not replace an ARM target
build/size check, scope captures, current comparison or stopping-distance tests.
See SESSION_STATE.md for committed implementation, checks and next bench steps.


## Requested development backlog

The agreed list of requested future firmware/UI and hardware work is maintained
in [BACKLOG.md](BACKLOG.md), added on 2026-11-26. It covers the settings-menu
revamp, current envelope, speed ramp-up, motor-terminal TVS, end-of-travel relay/
diode circuitry, guided height calibration, changed current-limit UI behaviour
and, added on 2026-11-27, motor-generated beeps (motor used as a speaker).
The beep item includes firmware/hardware feasibility and motion/current effects.
These are planned items, not changes to the current firmware or hardware. Their
ordering and detailed design remain to be agreed. Consult this backlog before
selecting the next development task, and update it alongside both handover files.


User-reported issues added on 2026-11-28: live home-height updates during manual
holds (UI-03), retaining the home screen during presets with optional movement
status (UI-04), on-screen fault-state Reset after a continuous 3-second hold
(UI-05), and configurable maximum run time for deliberately slow motion (FW-05).
Current source still refreshes main height only while stopped, opens a separate
preset screen, requires reset for protection faults and fixes preset run time at
120 s. The separate 1-s progress guard also needs consideration for slow travel.
These desired changes are not implemented; UI-05 refines recovery requirements
for the earlier current-limit UI item UI-02. See BACKLOG.md for scope and evidence.


FW-03 height-calibration flow was specified on 2026-11-28, documentation only:
provide held Lower/Raise to teach the lowest position and enter its measured
height, then teach the highest position with the same controls and enter its
height. Capture the two stopped encoder counts and calculate decoded counts/cm
as abs(count difference) / positive height difference. The count sign is needed
for polarity verification; do not apply x4 twice. The completed calibration also
establishes absolute height. BACKLOG.md records the exact flow and pending input,
polarity, persistence and commissioning-limit decisions. Updating user Min/Max
settings from these taught physical limits has not been specified. No calibration
wizard or automatic end-stop seeking has been implemented or authorized yet.


On 2026-11-28 the user added FW-06: encoder-free operation using timing for height/
preset estimation, end-of-travel switches for travel protection, and full-travel
calibration with possible occasional recalibration prompts. Model, direction-
specific times, mode selection and protection interactions are pending design.
The user then requested UI agreement before any more firmware changes: layered
UI / Calibration / Motion parameters groups, with calibration-derived overrides
clearly highlighted. [UI_MENU_PROPOSAL.md](UI_MENU_PROPOSAL.md) records a draft
four-category layout (Diagnostics is an assistant proposal, not approved), grouping,
source badges and explicit override/restore controls. This is not an approved UI
specification or authorization to implement it. Firmware remains encoder-based;
no timed mode, new menu or protection policy has been implemented.


UI review update, 2026-11-28: the user agrees to Diagnostics, the shorter Motion
control name, its grouping layer, and separating operating limits from calibrated
physical travel. They request a full rendered structure before firmware changes.
UI_MENU_PROPOSAL.md and previews/ui-menu-review.html now contain a clickable
320-by-240 draft, full hierarchy, conditional encoder/timed fields and override
presentation. Six Motion control subgroups are proposed, not yet approved.
Preview data/actions are local examples, not firmware or hardware behavior.
Browser screenshot QA was unavailable; documented syntax/DOM/geometry checks are
not equivalent to a visual/hardware test. No firmware source or NVM was changed.


Motor test preview correction, 2026-11-28: user requires Lower left / Raise right.
This is recorded in the preview and UI proposal only. Manual jogs are hold-to-run;
release stops movement. The user subsequently approved removing the redundant
Stop: the Motor test footer contains Back only. Home must display "Touch to stop"
only during automatic M1/M2/M3 moves, not manual Raise/Lower holds or idle. These
rules are implemented in the preview only. No firmware behavior changed.


Settings hierarchy revision, 2026-11-28 (supersedes the earlier root-Diagnostics
proposal): user places Height presets at root alongside UI, Calibration and Motion
control, with M1/M2/M3 under it. Diagnostics is inside Motion control, replacing
the former Presets link as its sixth subgroup. Preview links, parents/Back and
full structure are updated, with syntax/DOM/geometry validation only. Firmware
menus remain unchanged pending approval of the full design.


UI/motion requirement revision, 2026-11-28: rename the user operating-limit menu
to Height limits; retain separate calibrated physical travel. Ramp up time is
0–5 seconds in 0.1-second steps and applies on every motion start, whether from
M1/M2/M3 or manual Lower/Raise. Zero disables it. Preview numeric entry is present
(initial 0.0 s illustrative only), but firmware ramp-up remains planned (FW-02).
Ramp shape and minimum-PWM/deceleration/short-move interactions remain undecided;
existing protections must remain effective during ramp-up. No firmware/NVM change.

Root settings placement subsequently specified by user: Height presets top-left,
UI top-right, Motion control bottom-left, Calibration bottom-right. Preview and
full structure follow this reading order. Diagnostics remains inside Motion control.


Submenu layout agreement, 2026-11-28: UI repeats the root 2-by-2 tiles with Colours
top-left, Theme top-right, Screensaver bottom-left, Sounds bottom-right. Height
presets uses M1 top-left, M2 top-right, M3 bottom-left; bottom-right empty. These
are single pages with Back/Save (root alone has Cancel/Save). Preset tiles open
numeric editors. Preview and documentation updated; firmware remains unchanged.


Calibration layout agreement, 2026-11-28: same 2-by-2 tile geometry; Height (height
calibration) top-left, Touch screen top-right, Current height bottom-left and
Results bottom-right. Single page, Back/Save footer. Updated preview only; firmware
and calibration algorithms are unchanged. DOM/geometry checks are not hardware
or browser visual validation.


UI / Colours layout agreement, 2026-11-28: Boxes top-left, Text top-right,
Highlights bottom-left, Values bottom-right, using the shared 2-by-2 tiles with
Back/Save and no pagination. Each tile retains its corresponding palette action.
Preview/documentation only; no firmware or NVM changes.


Current envelope requirement, 2026-11-28: replace standalone Raise/Lower current
limits with two independent user-defined three-point protection envelopes.
Points 1/2 each have current and time; point 3 has steady-state current only.
Preview contains five editable fields per direction; firmware still uses its
existing fixed directional limits, with no NVM migration yet. Time interpretation,
interpolation, steady transition and time range/resolution await agreement.
Preview currents retain 0.1–5 A/0.1 A; time bounds/steps and all examples are
provisional. Preserve existing protection behavior until the replacement design
is settled and implemented; these envelopes are limits, not current commands.


Envelope decision deferred by user, 2026-11-28: do not settle timing semantics,
interpolation or steady-state transition yet. User will first measure actual motor
current on hardware, then decide the most appropriate envelope behavior. Revisit
these questions after measurements; do not treat the suggested linear curve or
times-from-motion-start interpretation as accepted. No new measurements reported.


Page indicator decision, 2026-11-28: retain * to indicate unsaved settings changes;
hide 1/1 on single-page menus and pickers. Keep page counts on multi-page screens
and wizard progress indicators. Pagination must not suppress the unsaved marker.
Preview-only implementation; firmware remains unchanged.


Envelope UI revision, 2026-11-28: each direction opens one three-tile page with
Point 1 top-left, Point 2 top-right, Point 3 bottom-left. Selecting a point opens
its input page. Points 1/2 have Current/Time; point 3 retains Steady current only
from the original requirement pending clarification of the latest "each point"
wording. No timing/interpolation policy is chosen. Preview only, firmware unchanged.


Screensaver type layout, 2026-11-28: one 2-by-2 choice page, Blank top-left,
Bounce top-right, Rain bottom-left, Stars bottom-right. Preserve selection
highlight and Back/OK semantics, omit pagination on this single page, retain
unsaved marker. Preview only; firmware screensavers are unchanged.


Speed profile layout agreement, 2026-11-28: four tiles, Lower speed top-left,
Raise speed top-right, Ramp up time bottom-left, Deceleration bottom-right.
Deceleration submenu has Distance top-left and Minimum PWM top-right (bottom
row empty), opening existing numeric fields. Relocation does not alter minimum
PWM behavior or decide ramp-up/floor interactions. Preview and docs only; firmware
and NVM are unchanged.


Motion control page agreement, 2026-11-28: two four-tile pages. Page 1 reading
order: Speed profile, Directions, Mode, Envelope. Page 2: Height limits, Maximum
run time, Calibration overrides, Diagnostics. Directions now holds only motor/
encoder directions (encoder conditional as before); Mode separately selects
Encoder/Timed. Envelope contains Raise/Lower, with runtime removed to page 2.
Child Back preserves parent page; Next cycles two pages with correct dispatch.
Preview-only, with no firmware/NVM changes or new timing/protection decisions.
