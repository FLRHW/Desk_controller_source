# Current session state

Date: 2026-11-28. Repository: FLRHW/Touch. Active branch: `driver`.
Implementation commit: a63764f8a002327be2af754afeb1c22c09b6ee30.
Latest firmware baseline: e5a5f6dfef476c9cb03a561818442d9addd94929 (minimum PWM
implementation plus handover). Updates since that baseline affect documentation and the UI prototype only;
source still matches a63764f8 above. `git log -1` identifies the documentation tip.

## Latest update: Two Motion control tile pages

Motion control now has two four-box pages: page 1 Speed profile / Directions /
Mode / Envelope; page 2 Height limits / Maximum run time / Calibration overrides /
Diagnostics (reading order). Directions contains motor and encoder direction
only, with encoder direction conditional on Encoder mode. Mode opens Encoder/Timed
selection directly. Envelope contains Raise/Lower; runtime moved to page 2.
Fixed tile pagination to render only four items and dispatch correct item indices;
Next cycles two pages; child Back preserves parent page. Syntax/DOM/geometry and
targeted pagination, destination, mode/direction and parent-return checks passed.
Firmware/NVM unchanged; no browser screenshot/hardware validation. Envelope timing
and point 3 clarification remain pending as recorded below.

## Previous update: Speed profile and Deceleration tiles

Speed profile is now a single four-box page: Lower speed top-left, Raise speed
top-right, Ramp up time bottom-left, Deceleration bottom-right. Deceleration opens
Distance top-left and Minimum PWM top-right; bottom row empty. Numeric bounds,
draft values and meaning of Minimum PWM are unchanged. Back returns to Speed
profile, with Back/Save and no pagination on both pages. Syntax and DOM/geometry
checks passed, including all tile positions, numeric editor bindings, independent
values, Back navigation and draft preservation. Firmware/NVM unchanged; no
hardware/browser screenshot QA. Envelope point 3 clarification remains pending.

## Previous update: Screensaver type tiles

UI / Screensaver / Type now shows Blank/Bounce on the top row and Rain/Stars on
the bottom, using four shared 150-by-64 tiles on one page. Existing highlight and
Back/OK draft behavior retained, with no Next or 1/1. Choice pagination accounts
for four-tile pages while other pickers keep their existing layout. Syntax and
89-state DOM/geometry checks passed, plus all option positions/selection, cancel,
acceptance and clean/dirty page-marker checks. Firmware/NVM unchanged; no hardware
or browser screenshot validation. Envelope point 3 clarification remains pending.

## Previous update: Envelope point selection tiles

Raise and Lower envelope now open a single three-box page: Point 1 top-left,
Point 2 top-right, Point 3 bottom-left. Each point opens its own input page with
Current/Time for points 1/2 and Steady current for point 3. The earlier current-only
point 3 definition is retained pending clarification of the latest "each point"
wording. Timing/interpolation remains deferred until hardware measurements.
Syntax, DOM/geometry and point/direction isolation, editors and Back navigation
checks passed. Firmware and NVM unchanged; no browser/hardware validation.

## Previous update: Hide redundant single-page indicators

User confirms keeping * for unsaved settings. Preview menus and choice pickers
now omit 1/1 on single pages, retain counters for multiple pages, and preserve
the independent unsaved asterisk. Wizard progress counters are unchanged.
Syntax and the 77-state DOM/geometry suite passed, with targeted clean/dirty,
single/multi-page menu and picker checks plus wizard counter checks. Firmware/NVM
unchanged; no browser screenshot/hardware validation.

## Previous update: Envelope behavior decision deferred

User will measure the actual motor current shape on hardware before choosing the
envelope timing/interpolation/steady-state transition behavior. Ask again after
those measurements, not during the current UI review. The suggested linear curve
and absolute motion-start times are not approved. No new hardware results or
firmware changes; the existing five-field preview is unchanged. Documentation-only
update; no tests/CI run.

## Previous update: Directional current-envelope design

Replaced preview Raise/Lower current fields and generic envelope placeholder with
Raise envelope and Lower envelope editors under Motion control / Protection.
Each has five inputs over three pages: point 1 current/time, point 2 current/time,
point 3 steady current only. Values are local illustrative examples. Existing
0.1–5 A in 0.1 A increments retained for preview input; time bounds/steps are
provisional and labelled Range to agree. Timing/interpolation/steady transition
remain pending clarification; no curve enforcement is simulated. Firmware/NVM
are unchanged and still use fixed directional limits. Updated proposal, backlog
and handover. Syntax and DOM/geometry checks plus directional-field independence,
editing/cancel and navigation checks passed; no hardware/browser visual validation.

## Previous update: UI / Colours tile layout

UI / Colours now uses four 150-by-64 tiles: Boxes top-left, Text top-right,
Highlights bottom-left, Values bottom-right. Each opens the existing palette for
its corresponding role. Back/Save footer remains; no pagination. Syntax and
66-state DOM/geometry checks passed, plus targeted tile-corner and role-specific
palette selection/cancel checks. Firmware/NVM unchanged; no hardware or browser
screenshot validation. Current source tip is identified by `git log -1`.

## Previous update: Calibration tile layout

Calibration now repeats the root tile geometry: Height top-left (height calibration),
Touch screen top-right, Current height bottom-left, Results bottom-right. It is a
single page with Back/Save. Updated matching proposal/handover documentation.
Syntax, 66-state DOM/geometry checks and targeted four-corner/destination/Back
checks passed. Firmware and NVM remain unchanged; no browser screenshot or
hardware validation. Commit tip is identified by `git log -1`.

## Previous update: UI and Height presets tile layouts

UI now uses the root screen's 150-by-64 tile geometry: Colours/Theme across the
top, Screensaver/Sounds across the bottom. Height presets uses M1/M2 across the
top and M3 bottom-left, with no bottom-right button. Each preset opens its numeric
height editor directly. Submenu footers are Back/Save; only root has Cancel/Save,
so Back preserves the settings draft. No pagination is needed in these submenus.
Syntax, 66-state DOM/geometry checks and targeted positions, editors, Theme picker
and Back-with-draft-preservation checks passed. Firmware/NVM unchanged; no browser
screenshot or hardware verification. This is a preview/design update only.

## Previous update: Root layout, Height limits and ramp-up definition

User also specified root tile positions: Height presets top-left, UI top-right,
Motion control bottom-left, Calibration bottom-right; preview/tree order matches.
Renamed Operating limits to Height limits throughout the preview and current UI
proposal, preserving the distinction from calibrated physical travel. Replaced
Ramp-up placeholder with an editable Ramp up time field: 0–5 s, one decimal
place (0.1 s steps), illustrative initial value 0.0 s. User requires it on every
motion start from M1/M2/M3 and held Raise/Lower; zero disables ramp-up. Recorded
this requirement in BACKLOG.md and PROJECT_HANDOVER.md. Firmware and NVM remain
unchanged; the preview does not simulate PWM ramping. Shape/minimum-PWM/short-move
interactions still need engineering decisions. Syntax, DOM/geometry and targeted
range/precision/save/cancel checks passed; no hardware/browser screenshot QA.

## Previous update: Settings hierarchy correction

User moved Diagnostics under Motion control and Height presets to the root beside
UI, Calibration and Motion control. Updated root tiles, submenu links, parent/Back
navigation, full structure tree and UI_MENU_PROPOSAL.md. Root order was initially UI, Calibration, Motion control, Height presets; the
latest layout above supersedes that order. Firmware remains unchanged. Syntax,
66-state DOM/geometry and targeted hierarchy/Back-navigation checks passed; no
browser screenshot or hardware validation performed. Current committed preview
is identified by `git log -1`; firmware baseline remains the hashes above.

## Previous update: Motor test preview layout

Motor test retains Lower left / Raise right. User approved removal of the redundant
Stop button; its footer now contains Back only. Home shows "Touch to stop" only
while a preset is moving, not during manual holds or while idle. This update
changes the preview only; firmware is unchanged. Syntax and the 66-state
DOM/geometry checks passed, plus targeted checks for button placement, release
stopping jogs, no Motor test Stop, manual/idle hints absent, all preset hints
present, and hints cleared after cancellation/completion. No browser screenshot
or hardware validation was performed for this correction.

## UI structure review

Confirmed user agreements: Height presets as the fourth root group, Diagnostics
inside Motion control; Motion control
as the shorter name; an extra grouping layer inside it; calibrated physical travel
separate from operating limits. The user requests the full UI rendered for
approval before firmware changes. Added previews/ui-menu-review.html and expanded
UI_MENU_PROPOSAL.md with the proposed complete hierarchy and clickable 320-by-240
screens, including home status/reset, colour/field editing, encoder calibration,
conditional timed fields and explicit Override/Restore. Remaining subgroup order,
layouts/flows and provisional parameter ranges are not approved.

The preview has only illustrative local state, no hardware/network API. Syntax
and DOM/geometry checks cover 66 rendered states and key navigation/edit paths.
Browser screenshot QA could not run: missing Chromium binary and HTTP 403 on its
download. No firmware tests/CI were run; no source, NVM or hardware changes made.
Actual firmware remains a63764f8/e5a5f6d as identified above. All planned firmware
behavior (home-preserving presets/live height/reset/timed mode) remains backlog,
not implemented merely because it is represented in the preview.

## Prior design/backlog context

Added FW-06 for encoder-free operation: time-based height/preset estimation,
limit-switch travel protection, full-travel timing calibration and possible
occasional recalibration prompts. Timing/model/mode/protection policies remain
unresolved; this adds a thirteenth backlog item. Existing firmware still requires
encoder/reference feedback for automatic presets.

The user asked to decide a layered settings UI before further firmware changes.
UI_MENU_PROPOSAL.md records their UI / Calibration / Motion parameters concept
and the Diagnostics group (now under Motion control), large touch areas, subgroups, CAL / USER
OVERRIDE source badges, explicit Override/Restore and separate physical versus
operating limits. This is a proposal awaiting agreement, not implemented or
approved. UI-01 links it. No code, NVM format, hardware or protection change made;
only documentation content/diff checked, with no manually triggered tests/CI.


Refined FW-03 with the user's two-point height calibration requirements: use
Lower/Raise controls to position at the lowest limit and enter measured height;
repeat at the highest position, sampling stopped encoder counts at both. Derive
counts/cm from abs(count difference) / height difference and establish absolute
height. Full flow/formulas and pending design choices are in BACKLOG.md. The user
explicitly requested documentation only, not implementation. No wizard, NVM format,
limit policy or encoder-direction behaviour changed. That earlier update refined FW-03 rather than adding an item; the subsequent
FW-06 request brings the current total to thirteen.


Added four user-reported latest-revision issues to [BACKLOG.md](BACKLOG.md):
- UI-03: height must update on the home screen while Lift/Lower is held.
- UI-04: keep the home screen during M1/M2/M3 moves; extra "Moving to Mx" status
  is acceptable instead of replacing the layout.
- UI-05: display a Reset button, held continuously for 3 seconds, to reset the
  fault/control state and permit fresh movement commands without a power cycle.
  Fault eligibility/persistent-cause handling remains a design task. This also
  refines the recovery requirement in the earlier current-limit UI item UI-02.
- FW-05: make maximum run time configurable for deliberately slow travel. Current
  source hard-codes presets to 120 s; separately review the 1-s progress guard.

The four reported issues brought the earlier total to twelve, including firmware/UI/hardware work
and motor-generated beeps. All remain planned; none of these fixes is implemented.
The user reported these on the latest revision, without an exact flashed commit.
Source inspection confirms stopped-only main-height drawing, a separate preset
screen, reset-required fault text and fixed 120-s maximum preset run time.
No new validation of deceleration, minimum PWM or protection accuracy is implied.
Firmware/hardware are unchanged. Documentation content and git diff --check were
checked; no tests or CI were manually run for this documentation-only update.

## Latest implemented firmware

- Added MIN PWM after DECEL DISTANCE: page 6, second row. Range 0–100%, step 1%.
  Zero preserves the old zero-endpoint ramp, including whole-percent rounding.
  Set the minimum from actual motor/load tests, then OK and parent Save.
- Preset deceleration now ramps linearly from cruise to an effective minimum:
  floor = min(saved MIN PWM, logical raise/lower cruise duty);
  duty = floor + ceil((cruise - floor) * remaining_counts / ramp_counts).
  Outside the zone keep cruise; stop PWM at target crossing. A floor at/above
  cruise prevents slowdown but never boosts that programmed duty. A zero cruise
  still prevents motion. Short moves ramp over their entire distance as before.
- Example: 20 -> 50 cm, 5-cm deceleration, 50% cruise and 20% minimum: 50% through
  45 cm, then 44/38/32/26% at 46/47/48/49 cm, and off at 50. Whole-percent ceiling
  may leave 21% on the last decoded count before crossing, always >= the floor.
- Minimum affects the preset approach only. Manual holds/Motor Test retain their
  selected duty. Target/soft limits, touch stop, explicit Stop, current/sense,
  encoder/progress/wrong-sign, lease and run-time faults always override the floor
  and switch outputs off. No automatic torque boost or retry was added.
- Seventeen entries / nine two-row pages: M1, M2, M3, Screensaver, Min height,
  Max height, Lower current, Raise current, Lower speed, Raise speed, Decel
  distance, Min PWM, Screen calibration, UI colours, Directions, ENC scale,
  Motor test. Directions/ENC scale are page 8 first/second rows; Motor Test is
  page 9 first row. Menu/keypad units, bounds and cancellation match other fields.
- Persistence version 13, settings still 48 bytes / records 128 / CRC offset 112.
  Byte 46 (formerly reserved) stores uint8 minimum PWM; byte 47 remains reserved
  zero. First 46 bytes including deceleration and stopped height are unchanged.
  Versions 1–12 default the floor to zero, retaining all existing configuration,
  saved height, calibration, palette and directions. Changing minimum does not
  invalidate height. No GPIO/clock/Touch.ioc/flash-layout changes.

## Offline verification

All 16 host suites pass (-Os). Expanded test_deceleration.py covers exact up/down
linear-to-floor duties, short moves, zero/equal/above-cruise floors, zero speed,
independent physical flips, disabled distance, explicit stop and current/lease/
no-progress faults overriding the floor. Actual UI tests cover percent keypad,
Save/reboot and local/parent cancellation while preserving height/deceleration.
Version-12 migration tests retain distance/height/directions with floor zero;
invalid floor ranges and fractional/extra-digit input are rejected. Existing
NVM interruption/checkpoint, palette/settings, touch/calibration, display timing/
pixels, motor/current/ADC, encoder and screensaver suites pass with navigation
updated for the ninth page. STM32/CMSIS/LL-header syntax and diff checks pass.
No ARM compiler is installed here: target build/link/62-KB image fit remain
for local verification. Minimum/deceleration hardware behavior is unverified.

## Hardware evidence and remaining limits

User previously confirmed M2/M3 and height persistence work after 2bfc1cf; manual
Lower/Raise with fitted driver, encoder and touch/calibration/settings also work.
No hardware results yet for the 462aca0 deceleration or this minimum-PWM update.
Basic success does not validate exact preset accuracy or current cutoff levels.
The earlier generic preset rejection cause was not isolated; inward recovery and
specific start diagnostics remain. Height flicker fixes are regression-tested,
without a separate explicit hardware confirmation from the user.

PWM is not regulated physical velocity. A selected floor can still lack torque;
the existing 1-s no-progress guard then stops/latches. Mechanical coast, inertia,
encoder resolution and reference/scale errors affect final height. There is no
active holding/braking, stopping-distance compensation, physical switch inhibit,
automatic homing or calibrated anti-collision. Current conversion is nominal;
validate it independently (VDDA/R11/K/supply matter). A plausible stuck-zero
sensor is not detected. Protection faults require reset after investigation;
only command timeout recovers on release/new press.

Height is checkpointed while stopped after 300 ms quiet; clean boot restores it.
Interrupted moves require CHECK HEIGHT confirmation, with stopped-only dirty
markers and fresh touch after flash. Unpowered/back-driven motion is unobservable.
Flash journal page rollover is not power-fail atomic; normal append safety does
not eliminate that existing limitation. Source palette F816/C81B is preserved.

## Next bench steps

1. Pull `driver`, refresh CubeIDE, Clean/Build and check the 62-KB firmware bound
   before programming. Existing height/settings should remain; floor defaults
   to zero so prior behavior stays until explicitly configured.
2. Save a suitable MIN PWM for the actual motor/load, with a nonzero deceleration
   distance. Try a nearby preset in both directions. Probe PA15 PWM to verify
   cruise -> minimum approach, no drop below the effective minimum, and off at
   target/touch stop. Check floor >= cruise never boosts duty and zero speed
   stays disabled. Test guarded low-duty behavior, not an uncontrolled stall.
3. Measure physical final height/coasting and independent current before loaded
   use. Record results/selected minimum in both handover documents. A higher floor
   may prevent a stall but can increase coast; don't treat it as a guarantee of
   position accuracy or bypass existing stops. Approach/velocity regulation,
   physical limits/homing and calibrated protection remain future development.
