# Desk controller firmware handover

Repository: FLRHW/Touch. Active branch: `driver`; draft PR #3 targets
`port/desk-controller`. Hardware: FLRHW/Desk_controller rev 1.1.0.
Implementation source: `1d6e1a1e4842f5a3b8d168671ed50c3a2b6d50f7` (2026-11-29).
Read SESSION_STATE.md for this delivery, evidence and bench steps. Update both
files after important changes/hardware tests; conversation history is not the
project record. DEVELOPMENT_HISTORY.md preserves superseded snapshots and
historical decisions; BACKLOG.md tracks pending firmware and hardware work.

## Architecture

- STM32G431K8T: 64-KB flash, 150 MHz from 20-MHz HSE; firmware must fit 62 KB.
  Last 2 KB at 0x0800F800 is the touch/settings journal, not firmware space.
- ILI9341 SPI1 mode 0, 8-bit MSB-first, 9.375 MHz; XPT2046 touch temporarily
  uses 1.172 MHz on the shared bus. Drain DMA/FIFO/shift tails before changing
  control lines or bus ownership. No framebuffer. DIV2 was out of spec; retain
  the corrected divisors in both source and .ioc. User estimated SCK at 50 ns
  high/50 ns low by eye, not a precision timing verification.
- TIM2 CH1/PA15: 15-kHz active-high PWM, ARR9999 at 150 MHz. PB5/PB4: VNH7070
  INa/INb; PA1 SEL0 follows the physically active high-side sense leg. Stops
  force PWM and direction inputs low (all-off, not active braking).
- TIM4/PB6/PB7 counts quadrature x4. SysTick 1 ms extends counts and supervises
  motor outputs. Motor/encoder/ADC use LL backends, existing HAL tick/flash.
- PA0/ADC1_IN1 senses CS through R10 2.2-kohm series, R11 820-ohm burden/filter.
  ADC: single-ended calibrated 12-bit, asynchronous 15 MHz, 247.5-cycle sampling,
  average 32 fresh samples (~0.55 ms). Bounded waits; interrupts remain enabled.
- `motor_control.c`: state machine, ramps, referenced position and protection.
  `motor_io.c`: GPIO/TIM2/ADC. `encoder.c`/`encoder_io.c`: acquisition/conversion.
  `hmi.c`: touch UI, drafts, teaching and stopped checkpoints. `device_settings.c`:
  integer-only bounds/parsing/theme/calibration model. `touch_calibration.c`:
  affine touch mapping and shared flash journal. No new build units or .ioc changes.

## UI and settings

Root four tiles: Height presets/UI across top; Motion control/Calibration below.
Submenus retain a common four-tile geometry (150x64, x4/166, y34/110); Back keeps
parent draft/page, root Cancel discards, Save validates/persists/applies and exits.
Single-page menus omit 1/1; * means unsaved settings. Numeric keypad rejects
invalid extra digits. M1/M2/M3 hints use current draft Min/Max, inclusive; editor
OK enforces them and blocks appended above-Max digits. Physical endpoint teaching
still uses0..180 independently. Values right-align at x 232, units start at x 243.

UI: Colours/Theme/Screensaver/Sounds. Theme directly toggles Dark/Light with draft
preview. Screensaver Type directly cycles the four saved types; no child selector.
Both persist only on Save and are discarded by root Cancel. Mode directly toggles
Encoder/Timed planned as a session-only preview; actual motor control stays encoder
based, no NVM field/dirty marker, reopening Settings resets to Encoder. User agreed
this explicit preview while timed operation remains planned. Colours: Boxes/Text/Highlights/Values,
12 swatches in 3 rows x 4 columns; user-tuned F816 magenta/C81B violet retained.
Light/Dark preserves chosen colours except a foreground equal to the background
uses the opposite neutral. Screensavers: Time travel/Bounce/Rain/Stars. Time 0=OFF (UI stays on);
otherwise 10–300 s, default 60 s. Former saved Blank ID 0 selects Time travel.

Calibration: Height top-left/Touch screen top-right/Results bottom-right;
bottom-left is empty. Set current height is bottom-left on the single-page Calibration overrides.
Motion page 1:
Speed profile, Directions, Current envelope, Mode. Page 2: Height limits,
Max run time, Calibration overrides, Diagnostics. Speed profile: Lower/Raise
speed, Ramp up time, Deceleration; Deceleration: Distance/Minimum PWM.
Diagnostics is one four-tile page: Motor test top-left, top-right empty,
Limit switches bottom-left, Fault / Reset bottom-right. The combined Motor test
provides held Lower left/Raise right and Back only,
with left-justified COUNT/CURRENT/HEIGHT/PWM, live A/B/x4/status. Motor test
uses saved motion settings; an unsaved settings draft does not drive hardware.
Very long diagnostic counts show COUNT OVERFLOW instead of drawing off-screen.

Heights/presets are whole cm, 0–180; max>min, presets inside height limits.
After height teaching, height limits must also remain inside taught physical
travel; these are separate concepts. Encoder scale is 0.10–1,000,000.00 decoded
counts/cm in 0.01 steps. Do not multiply already-x4 counts by four again.
Directions uses four tiles: Motor/Encoder across top, Limit swap/Switch type
across bottom. All four flags are independent persistent settings. Switch type
is NO or NC, both grounding-based contacts; default NO matches the fitted board.
Current envelope now shows Lower left / Raise right, preserving directional data.
Encoder
scale/sign change invalidates absolute height; cosmetic edits preserve it.

## Motion, ramps and protection

Boot stopped. Three stable fresh touch readings authorize held motion. Release,
drag-off/invalid samples stop; fresh coordinates renew commands between display
regions. SysTick independently expires the 50-ms command/service lease. Reversal
waits 250 ms off, then two setup ticks before PWM. A fault/error handler stops
outputs. No cached-touch blind keepalive or automatic fault retry.

Ramp up time: 0–5 s in 0.1-s steps, default/migration 0 (disabled). User explicitly
selected starting from zero. Every actual start after setup, including manual,
preset, diagnostics/teaching jogs and reversal, ramps linearly in whole-percent
PWM from zero to logical direction cruise duty. Release/fault stops immediately.
Minimum PWM is an approach-only floor; it does not jump-start this zero-based
ramp. Duty is not measured/regulated speed; low PWM can fail to move a motor.

Preset distance deceleration: 0.0–180.0 cm in 0.1-cm steps; zero disables.
Span is min(ceil(distance_mm*scale_centi/1000), initial remaining counts).
Approach duty = floor + ceil((cruise-floor)*remaining/span), floor=min(MIN PWM,
cruise). MIN PWM 0–100%, step 1, default 0. Target crossing always stops. Short
moves decelerate over their whole travel. During overlap, actual duty is the
smallest of time-ramp duty, preset-target approach and configured-bound approach.
No forced boost. Held Lower/Raise and both diagnostic jog pages also decelerate
near configured Min/Max when referenced, using full configured distance and the
same floor/linear formula toward the approached bound. Moving away is unaffected
by the bound behind; actual bound/release/fault stops override the floor. Unknown
height does not invent proximity; explicit teaching bypasses software bounds and
their approach curve. Physical switch contact always stops immediately, not via
a deceleration inferred from contact alone.

Preset targets require a valid reference/scale/ADC, suitable nonzero duty and
valid target; already reached targets do not energize. Small overtravel may
return inward. Any raw touch cancels a preset through release. Home stays visible
with MOVING TO Mx / TOUCH TO STOP; manual holds show live cached height without
that hint. No periodic full-area erase/flicker for unchanged height text.

Target/soft bounds and encoder validity are checked each tick. Wrong-way retreat
from best count >=0.1 cm (minimum 4 counts) faults. No new best count for 1 s faults,
except that the deliberate startup ramp refreshes the progress timer; the 1-s
no-progress interval therefore begins after ramp-up finishes. Maximum preset
full-travel time is 1–3600 s, default 120, representing the configured Max-Min span.
Preset travel budget is ceil(T_full_ms*actual_distance/span*1.10), plus ramp time.
The runtime clock starts at actual direction-setup completion, including zero-PWM
startup ramp; actual startup/reversal delay is thus added, not estimated or counted
twice. Every move captures its budget once. Manual/teaching holds remain excluded.

Current Point 3 per direction is the existing steady threshold, 0.1–5 A in 0.1-A
steps, active throughout motion. Points 1/2 remain PLANNED; envelope timing and
interpolation are deferred until the user measures actual current. Samples every
20 ms: >limit for 40 ms or >=2x on first valid sample stops/latches. Clipping or
100 ms without valid current during nonzero PWM faults; no extended inrush bypass.
Zero-duty ramp time is not driven-current time. Command lease/current protection
remain active while teaching. A changed encoder epoch during teaching faults.

Nominal current(mA)=round(raw*3300*1540/(4095*820)); K = 1540, VDDA3.3V and R11=820ohm
require independent validation. K varies especially at low current; ST sense
specifications cover 7–18 V but board rail is labelled S19V5. PWM winding current
is not supply-input current. Plausible stuck-zero sensing is not detected. Default
0.1 A is retained and can stop startup; do not silently raise it.

Home and Diagnostics / Fault / Reset both provide a continuous valid 3-s hold. Successful acknowledgement hides
Reset immediately, then consumes contact until release; no movement resumes.
Fresh unclipped ADC and healthy encoder required. Clock/emergency or persistent
sensor faults refuse reset. It does not zero counts or repair an invalid reference.
Lease timeout also recovers on actual release. Flash failures remain separate.

## Two-point height calibration

User-approved decisions: linear zero-based ramp; keep valid existing limits and
presets, require corrections before calibration Save; bypass software height
limits only during explicitly held teaching while retaining current/lease/release
protections and physical switches. There is no automatic seeking into an end stop.

Save motion settings first. Calibration / Height opens an explicit Cancel/Next
intro. Next invalidates the old persisted height before any jog, enters teaching
and disables screensaver. At LOW: held Lower/Raise, then HEIGHT enters the measured
whole-cm height. At HIGH: repeat, enter measured high height, then Next reviews.
Every HEIGHT capture requires 300 ms stationary counts (1500-ms bounded wait),
unchanged count/epoch during numeric entry and at Next. Moving afterwards clears
the entered endpoint. Counts continue accumulating between endpoints.

Require high>low within 0–180, healthy same encoder epoch, increasing signed counts
and delta<=2e9; reject negative polarity and return to teaching rather than silently
flipping it. User may cancel and change independent Encoder direction. Scale is
round((C_high-C_low)*100/(H_high-H_low)), stored in hundredths counts/cm, within
existing scale range. No extra x4 factor. Review ADJUST exposes Min/Max and M1–M3;
no silent clamping. Invalid limits/presets block Save. Review shows counts/cm,
entered LOW/HIGH heights, configured LIMITS and M1/M2/M3 values plus validation
status. It paints only on entry/after an action. Live teach values are cached;
changed glyphs overwrite their own background, only unused tails are erased,
and unchanged values are not periodically cleared/redrawn.

Save preserves taught physical bounds and learned scale separately from active
manual scale. Config is first committed with invalid height, then a stopped
count/epoch-anchored high reference is installed and checkpointed. Retain edges
between endpoint capture and reference installation; power failure between the
two commits cannot restore a stale height. Cancel/fault/invalid/save failure does
not intentionally replace a previous learned calibration; height stays unknown
after a cancelled teaching run because the desk may have moved. Single-page
journal rollover still has its existing power-failure limitation.

Results shows taught Low/High and learned scale, with active calibration/manual
status. Calibration overrides uses four tiles: Encoder/Restore cal across top,
Set current height bottom-left, bottom-right empty. Encoder shows label+CAL/MAN
only; its numeric ratio and cnt/cm are inside the editor. Manual edit keeps learned scale but sets MAN; Restore cal restores learned
scale in the draft. Save of a changed scale clears height; set a measured current
height afterwards. No calibrated travel is invented for old firmware records.

## Height persistence and NVM

An incremental encoder needs a measured absolute reference. Current height opens
a whole-cm measured reference within height limits; configured scale required.
Find it under Motion control / Calibration overrides / Set current height
(or tap the home height). OK saves the reference immediately, without modifying
learned scale/physical bounds, presets or configured limits; root Cancel does not
undo this independently saved reference.
A dirty marker commits while stopped before normal movement. After stopping and
300 ms unchanged height, checkpoint once in 0.01 cm; clean boot restores it.
Interrupted movement leaves CHECK HEIGHT for confirmation. Failed marker writes
inhibit starts. No flash while outputs active; fresh held touch required after
flash. Movement/back-driving while unpowered cannot be tracked.

Config v16: DeviceSettings stays 64 bytes; former reserved direction bytes 34/35
hold limits_swapped/limits_nc (0/1), added in v16. v1–15 migrate normal/NO;
v17 stamps saver OFF/Time travel and normalized-runtime semantics without adding
fields or changing offsets/CRC. Existing positive timeout/full-travel time values
are retained. Former Blank ID 0 becomes Time travel by design. v15 grew settings 52->64: original v14 prefix 52 stayed
unchanged at that stage. Ramp_up_ds at 52,
physical low/high at 54/56, cal_valid/scale_manual at 58/59, learned scale at 60.
Consumes former 12 padding bytes; record remains 128 bytes, CRC 112, commit last,
15 slots in same 2-KB page. v1–14 migrate ramp off/no learned calibration; earlier
migrations preserve palettes, directions, height/decel/minPWM/runtime appropriately.
Never interpret old padding as a new setting. Normal boot does not write.
Rollover erase is not power-fail atomic. Future extensions need a storage design;
there is no remaining padding before CRC. Downgrading firmware can ignore newer
records; do not assume rollback preserves all newer settings/checkpoints.

## Limit-switch hardware and software policy

Hardware evidence: Limit_switch_interface.kicad_sch in FLRHW/Desk_controller/main,
read 2026-11-28, has 10k pull-ups to 3.3V and RC filters. BOT_filt is PA9, TOP_filt
PA10; both already inputs/no internal pull in .ioc and main.c. User confirmed
fitted NO switches close to GND at end stop, then requested NC support as well.
MotorIO reads one GPIOA input snapshot; bit0 reports grounded BOT, bit1 grounded
TOP. Controller decodes NO: GND=active, NC: open/high=active, then optional swap.
Swap never changes electrical polarity, motor direction or encoder direction.

SysTick checks switches every 1 ms including direction setup, zero-duty startup,
manual/preset/diagnostic/teaching and unreferenced operation. First active sample
stops all motor outputs toward that bound and cancels any preset, without a
latched motor fault/reset requirement. Movement away remains allowed; both active
blocks both directions. No contact event silently assigns a height reference.
Deassertion needs 20 ms stable; same held direction stays inhibited until release/
new command, preventing bounce from restarting it. No automatic preset resume.
Motor_Release clears contact-history inhibition; actual active switches still block.
Filter state clears after stable deassertion, avoiding a stale timestamp after
SysTick wrap. Current/encoder/lease protections and 250-ms reversal remain.

Diagnostics / Limit switches is live, read-only and motor-stopped. It displays
saved NO/NC mode, saved normal/swapped mapping and logical Lower/Upper ACTIVE/CLEAR.
Draft direction changes only affect hardware after parent Save. NC disconnected
inputs appear active; NO disconnected inputs appear inactive and cannot provide
protection. Both switches share selected contact type. A shorted NC contact can
still look inactive; no software diagnostic detects every wiring failure.
No new relays/diodes/TVS or hardwired inhibition were added; not safety-certified.

## Hardware observations motivating this refinement

User reported calibration numeric values flickering while labels/text remained
stable. Source confirmed periodic pre-clear/value repaint and repeated review
page repaint. Rendering fixes are implemented/offline-tested, not yet verified
on the display. User believed Low=73cm and M1=75cm but saw M1 OUTSIDE LIMITS;
exact entered/saved values and flashed SHA were not supplied. Code checks presets
against configured Min/Max, not Low alone. Review now exposes all relevant values;
no separate range-validation defect was confirmed or silently changed.
UI-06/07/08/09 and FW-07 are implemented; BACKLOG.md records remaining work.

## Delivered recent refinements (2026-11-28)

User explicitly authorized all remaining recent refinements together. UI-10/11/12/
13 and FW-09 are implemented/offline-tested, not pending. Other long-term backlog
items (envelope Points 1/2, timed mode, sounds, hardware work) are still planned.

Time travel replaces Blank at saved type 0. Integer-only squared radial phase moves
16 star streaks from centre to edges; erase old small rectangles before drawing
new, no framebuffer or per-star RAM. 32-byte const direction table; 48-byte measured
function stack frame in Arm GNU 13.2. Flash delta 192 bytes relative to the same
build with drawing calls removed/unused code collected. Default settings unchanged
except type 0 is now animated. Time 0 disables inactivity animation and shows OFF;
1–9 remains invalid,10–300 s valid. Wake contact is still fully consumed. No saver
motion or flash writes. Range/migration/idle/wake behaviour tested in both themes.

Titles name the current screen consistently: COLOURS, THEME, SCREENSAVER TIME,
SCREENSAVER TYPE, CALIBRATION RESULTS, CALIBRATION ADJUST, LOW/HIGH POSITION,
RAISE/LOWER POINT 3. No ancestor breadcrumb prefix. Needed direction/step remains.
Overrides now one four-tile page, no Next/page count. Encoder top-left label+CAL/
MAN only; Restore cal top-right, Set current height bottom-left, empty bottom-right.
Ratio/cnt/cm visible in editor; editing warning, provenance, Restore, local/draft
Save and immediate measured-height persistence retained. With no learned data,
Restore shows NO CAL rather than implying an unfinished implemented feature.

Combined Motor test keeps numeric value x110, separates HEIGHT label at x14 and cm
at x 286. Height tail clear is bounded at x 275, leaving an 11px gap before the unit;
negative/unknown values tested. Other values retain their original wider area.
No value refresh may erase the unit. This resolves earlier UI-13 overlap in code;
physical display validation remains pending.

Proportional preset timeout uses configured height span (Max-Min), explicitly
selected by user, not taught physical travel. Full-travel time remains1–3600 s,
default 120. Integer implementation: travel_ms=ceil(distance_counts*T_full_seconds*
110000/((max_cm-min_cm)*scale_centi)); budget=travel_ms+ramp_up_ds*100. This keeps
fractional start positions and rounds up only to 1 ms, with 10% margin once.
Clock starts on first post-setup drive-phase tick (even if ramp PWM0), so actual
setup/reversal waiting is added automatically. It does not wait for first nonzero
PWM or add ramp a second time. Target stop/already-there, physical/software limit,
current/lease/encoder/wrong-direction/progress guards remain independent. Manual
holds still excluded. Distance includes inward recovery from small overtravel;
not clipped to a full-span fraction. Guard distance<=2e9 before multiply and reject
budgets>UINT32_MAX/2 as MOVE DISTANCE TOO LARGE rather than overflowing. Budget
captured under lock for each move. Run time error still uses deliberate held Reset.

Changing timeout semantics intentionally shortens nearby-preset budgets. Time is
a supervision reference, not a speed controller/model; configure measured full-span
time for the intended duty/load. Deceleration/friction/coasting may require tuning.
The1-s no-progress guard after deliberate ramp remains and may reject slow/coarse
encoder movement; no margin silently disables a separate safeguard.

## ARM build and memory evidence

Built/linked complete target firmware with Arm GNU Toolchain 13.2.Rel1/13.2.1,
Cortex-M4/hard-float, Debug source set, -Os, function/data sections, linker garbage
collection, nano/newlib and the actual62-KB linker region. No hardware flashed.

- FLASH53476/63488 bytes:10012 free (84.23% used); text53048 + data428.
  Direct-tile/UI fixes save316 vs53792-byte ASCII checkpoint.
  Printable-ASCII font saves7388 vs the prior61180-byte image; USB unchanged.
- Linker RAM 21728/32768 bytes:11040 free, including alignment and linker reserved
  heap/stack in its allocation. size data+bss 21724 differs by 4 bytes of alignment.
- Time travel read-only table 32 bytes/function stack frame 48 bytes; no new per-star
  static RAM/framebuffer. Caller/interrupt stack depth is not this isolated frame.
- `docs/ARM_BUILD_REPORT.json` records compiler, memory, per-source hashes, linker
  hash and animation comparison. `scripts/check_firmware_build.py` builds the
  tracked Debug source set in isolation and emits ELF/map/.su/BUILD_REPORT.json.
  From a complete checkout: `python3 scripts/check_firmware_build.py
  --toolchain-dir /path/to/arm-toolchain/bin --out /tmp/touch-build` (single command).
  It does not overwrite tracked Debug products or program hardware.
- This is now an actual ARM build/link, superseding earlier unavailable-toolchain
  statements. CubeIDE's installed14.3 toolchain may produce different size; retain
  -Os and verify its own link/62-KB limit too. No target compiler upgrade assumed
  on the user's machine. No CI run or hardware validation is implied.

## Combined diagnostics and menu fault acknowledgement (2026-11-28)

Source comparison confirmed Motor test and Encoder test were identical except
for title: the shared function forced motor_mode=true. Consolidated into Motor
test, retaining count/current/height/PWM, A/B/x4, external encoder observation,
held Lower/Raise and fresh-touch/current/encoder/physical/software-limit/lease
protection. Removed unreachable relative-only code and duplicate menu action.
Top-right diagnostic tile is empty/non-interactive so switch/fault positions stay.

Fault / Reset previously only displayed a notice, requiring Home for recovery.
It now has the same stopped Motor_ResetFault health gates and 3-s continuous valid
hold as Home, with Back. Success immediately removes the button and consumes
remaining contact through release; no old motion resumes. Short, interrupted,
invalid/outside holds do not accumulate. Failed resets show RESET BLOCKED and keep
the button; healthy unclipped ADC/encoder required, clock/emergency still refused.
With no motor fault it shows NO MOTOR FAULT, no Reset button. Screensaver disabled
while this diagnostic is open. Flash errors are not cleared by motor reset.

Home preset TOUCH TO STOP moved up exactly 5 pixels (y130->125), without changing
manual/preset stop semantics. That preceding consolidation passed 25 host suites; the later delivered
refinements above now pass 26 host suites and a real ARM link, with new hardware
validation still pending. User report of menu reset missing is evidence for old notice-only
behavior, not a claim of bench validation for this implementation.

## Important evidence and limitations

User previously validated touch/settings/calibration, signal outputs/encoder,
fitted-driver Lower/Raise, and (after 2bfc1cf) M2/M3 and height persistence. Earlier
flicker was confirmed repeated drawing; exact old M2/M3 generic rejection cause
was not isolated. Later layout/reset-release observations are not validation of
new protection, current accuracy or this calibration/ramp implementation.

Violet near-full-red sometimes looked blue; pure F81F appeared magenta. RGBSET
startup LUT programming was added; its hardware effect remains inconclusive.
Preserve the user's tuned palette unless asked to change it.

The earlier UI/runtime delivery had26 passing host suites and an actual ARM build/link with memory
report above. Tests exercise actual controllers/UI/storage with mocks; they do not
validate current accuracy, motion smoothness or stopping distance on the board.
Tracked source/pins and user palette remain; CubeIDE build-size check and bench
verification are still needed with the user's toolchain/hardware. Encoder extension requires <32768 net counts/sample; external motion
while flash/debug stalls can lose counts, and electrical missed edges are not
universally detected.

TVS/relay/diode hardware changes, timed/no-encoder
mode, automatic homing, active braking/holding, stopping-distance compensation,
full current envelopes and motor-generated sounds remain planned. Software height
and current thresholds are not safety-certified collision protection. Keep actual
hardware evidence separate from implementation and offline tests.


## Memory audit follow-up (2026-11-28; firmware unchanged)

See MEMORY_AUDIT.md / MEMORY_AUDIT.json for the same ad4d07f1 ARM image. Time
travel is 192 FLASH bytes (0.30%),32-byte table included,48-byte individual stack
frame/no per-star static RAM. Disjoint blocks>10% of 62-KiB code flash: HMI 17399,
font 11776, USB 9993, motor/PWM/current 6588; pooled strings separate. RAM>10%:
active TFT text buffer 14720 (44.92%), USB state/buffers 4924 (15.03%).

Unused helpers/alternate commented font already cost 0 via GC/not being compiled.
Remaining optimization candidates measured in isolated variants: printable ASCII
font saves 7388 FLASH bytes; disabling currently app-unused USB virtual COM saves
10116 FLASH/~4936 data+bss; obsolete row-render paths 144 FLASH. None applied.
USB is live enumeration/IRQ code with no desk command/telemetry consumer; removal
needs a deliberate functionality decision. Big text buffer is active; shrinking
requires renderer work, not just a smaller array. Read attribution caveats in the
audit, especially merged strings/shared code and non-additive variant savings.


## Printable ASCII font (2026-11-29)

User selected this optimization and explicitly retained USB. Store only95 original
11x23 glyphs, ASCII32..126 (space through tilde),4370 bytes. Font_Glyph(uint8_t)
returns the correct offset or '?' for every unsupported byte; all three polling,
DMA and scaled text paths use it. No direct byte-as-table-index lookup remains.
NUL still terminates strings. No extended/accented or Unicode text support; if
future UI text needs that repertoire, extend the font/encoding deliberately.
Existing ASCII bitmaps are identical (digest test), including punctuation/numbers.
The alternate16x24 font was commented out already and contributed no linked bytes;
its source was removed together with the replaced table. This is not extra savings.

At the ASCII checkpoint all27 host suites passed; actual renderer pixel tests cover all non-NUL bytes in all
three paths; font tests cover0..255 and table size/original bitmap digest. Real ARM
build verified53792 FLASH/21728 linker RAM. Current ARM_BUILD_REPORT.json now
references the direct-tile delivery; ARM_BUILD_REPORT_before_ascii.json preserves
the original audit baseline.
The earlier MEMORY_AUDIT.md/JSON is historical to ad4d07f1: its ASCII candidate is now
implemented, USB/row/render-buffer candidates remain unapplied. No hardware test
or CI run here; check text after flashing. UI-17/18/19 were subsequently implemented
as recorded below; UI-20 is explanation/review only. No unrelated UI, motion, NVM, USB or safety changes.


## Direct tiles, bounds and non-blinking menus (2026-11-29)

UI-17/18/19 and UI-21 implemented; all28 host suites pass and actual ARM link
passes (53476 FLASH,21728 linker RAM). New test_direct_tiles.py covers configured
and unsaved-draft preset hints, inclusive validation, above-Max digit rejection,
warning navigation/invalidation, invalid-hit no-clear behavior, direct toggles and
modal saver wake. Height-teach test also enters0 with operating limits20..150 to
protect independent physical-endpoint entry. No hardware validation or CI run here.

Encoder override warning now has BACK and PROCEED. BACK returns one menu level to
Overrides without editing/invalidation; PROCEED enters the normal numeric editor.
Editor Back cancels; saving a changed scale retains existing height invalidation.

Rejected touch/gutter/empty-tile/absent-Next actions no longer clear the display.
Layered menus, palette, numeric editors, Directions, notices/confirmation and
calibration adjustments track whether repaint is needed. A saver wake explicitly
invalidates modal contents; it is not treated as a valid settings tap. Existing
motion-cancel, fresh-touch authorization and wake-release consumption are unchanged.
Direct Theme/Type settings use the existing draft/Save/Cancel/NVM semantics.
Mode preview is deliberately not a stored operating mode; never infer timed drive
support from its TIMED PLANNED tile. See FW-06 for real timed-operation backlog.
No pin/clock/USB/settings-layout/NVM-version/motor behavior changes in this delivery.

## Collected next-update UI refinements (2026-11-29; not implemented)

User reported the following display/layout issues and requested them for the next
update. Record as UI-22..UI-30 in BACKLOG.md; firmware source remains
1d6e1a1e4842f5a3b8d168671ed50c3a2b6d50f7, delivered at46c28c7. The exact flashed
commit for these observations was not supplied; do not infer hardware validation
of every earlier feature. This checkpoint changes documentation only, with no
build/regression/CI run or hardware programming.

- UI-22: M1/M2/M3 height editors: place cm close to the entered number with a readable single-space gap (e.g. 105 cm), rather than a fixed distant unit column; accommodate changing digit counts.
- UI-23: Remove the persistent top-right 123 sample from every UI colour-selection screen, regardless of which object/role is selected.
- UI-24: Draw the entire time value plus unit (e.g. 60 s) in Values colour; right-align the complete string at the current numeric-only right edge (x232), matching the Type value above. Preserve 0/OFF semantics.
- UI-25: In Height limits, draw cm in Values colour alongside the numeric Min/Max values; preserve label Text colour and existing geometry unless required for legibility.
- UI-26: Move HEIGHT cm close to its number and use Values colour for the unit. Keep PWM in Text colour; draw the rest of that status line (e.g. OFF 0% ENC IDLE) in Values colour. Preserve live updates and prevent overlap/stale trailing glyphs.
- UI-27: Use Values colour for the contact-behaviour description (e.g. NO . GND=STOP) and mapping value (e.g. NORMAL), including their alternative states; labels remain Text colour. No switch logic change.
- UI-28: Move Fault / Reset to top-right. Keep Motor test top-left and Limit switches bottom-left; bottom-right becomes blank/non-interactive. Preserve held reset behaviour.
- UI-29: Move Results to bottom-left. Keep Height top-left and Touch screen top-right; bottom-right becomes blank/non-interactive.
- UI-30: Draw CALIBRATED in Values colour within Results (the ACTIVE label remains Text colour); preserve provenance semantics.

Await implementation go-ahead for this collected set. Preserve current font/USB,
draft Save/Cancel, preset limits, direct toggles, no-redraw-on-invalid-touch, motor
protection and reset semantics. After implementation verify actual draw positions,
colours, variable-width value refresh and blank-tile hit testing, then record offline
and hardware evidence separately.


## Experimental beep branch
Dedicated motor-frequency test, not normal desk operation. 24 frequencies 16–20000 Hz, adjustable 1–100% conventional PWM, default 10%. Bipolar equal command intervals restricted to 16–900 Hz because VNH7070AS direction cross delay is up to 350 us; actual voltage symmetry unverified. One-second maximum burst, any touch stops, 50 ms foreground lease, both physical limits block (saved NO/NC), nominal averaged 3 A cutoff; external current-limited supply essential, current feedback is not peak protection. Dirty height marker before motion; no normal height/motion control. Existing touch calibration reused; new calibration RAM only. No ARM build, host regression or hardware validation performed; do not treat as validated. Use unloaded motor, scope differential voltage safely, verify current and restore height after returning to normal firmware.


### Adjustable bipolar duty (85f650fe, 2026-11-29)
User observed 900 Hz working and lower bipolar frequencies producing a click with CURRENT / SENSE STOP. This identifies the current/sense path, not necessarily a measured 3 A exceedance. Shared duty editor now controls the on-time fraction of each positive and negative half-cycle; 100% retains the original continuous square wave. Below 100%, TIM2 PWM2 gives a PWM-low interval before each polarity pulse, with a minimum 20 us command blank (near 100% actual duty may be slightly reduced). This is a single pulse per half-cycle, not a high-frequency carrier. PWM low does not guarantee zero differential motor voltage during recirculation. Late timer IRQ detected after the blank aborts the burst; hardware timing remains unverified. 3 A nominal threshold, ADC clipping/read protections, limits, one-second duration and 900 Hz bipolar ceiling unchanged. Separate messages 3A CURRENT STOP, ADC CLIPPED and ADC READ FAILED distinguish the previous combined status. Start testing at 1–5% with unloaded motor and current-limited supply. No target build or hardware validation for this revision.


### Frequency range extension (758adec9, 2026-11-29)
User requested removal of all frequencies below 50 Hz and accepted extending experimental bipolar operation to 3 kHz. The 24 tiles now select 50, 65, 80, 100, 130, 160, 200, 250, 320, 400, 500, 650, 800, 900, 1200, 1600, 2200, 3000, 4000, 5500, 7500, 10000, 15000, 20000 Hz. Unipolar enables all; bipolar enables first 18 through 3000 Hz and greys/blocks higher values. This supersedes earlier range/ceiling statements. No change to duty, PWM2 blank, current threshold, limit or burst protections. Above 900 Hz actual polarity reversal is experimental; VNH7070AS cross-conduction delay can consume most or all of a half-period. Verify output on scope; commanded frequency does not guarantee actual terminal waveform. Arithmetic range checks passed 1800 bipolar frequency/duty combinations; target build and bench validation pending.


### Bench observation (2026-11-29)
User reports bipolar operation remains audible at 3 kHz after frequency extension. Duty, actual waveform, measured current and exact flashed SHA were not supplied. Audible excitation is confirmed by user report, not full polarity reversal or voltage symmetry. No firmware change in this checkpoint.


### Bipolar-only melodies (c20a3699, 2026-11-29)
User confirmed audible 3 kHz and chose not to extend range further; discard unipolar and add selectable melodies using shared duty. All 18 frequency buttons 50–3000 Hz retained, six former high-frequency tiles replaced by original notification motifs UP, DOWN, ALERT, READY, SOFT, FANFR. DUTY and STOP occupy bottom row; no mode toggle. Notes 392–1175 Hz, fixed individual durations <=1 s, 30 ms off between notes, optional rests; initial 250 ms off guard and 2 ms direction setup. Shared 1–100% duty, previous PWM2 blank and 100% behavior, 3 A nominal threshold, clipping/ADC/limit/lease/timing supervision retained. Every note turns outputs off at end; only normal duration completion advances; any touch (including during gaps), fault or limit cancels entire selection without resumption. Fault during final ADC read also aborts. Single tones retain 1 s duration. Dirty height written once before selection. No display writes while energized. Source-derived table/range/timer arithmetic checks passed 4400 frequency/duty cases including melody notes; not a target build or execution test. Hardware validation and ARM compilation pending. Prior unipolar/range UI descriptions are historical.


### Configurable pure-tone duration (ec4a3b0e, 2026-11-29)
User requested 0.1–10 s pure-tone duration for debugging. Added separate TIME tile between DUTY and STOP, with stopped-only editor +/-0.1 and +/-1.0 s, DONE, inclusive clamp 0.1–10.0 s, default 1.0 s, RAM only. Applies to all 18 individual frequency buttons; six melody note durations and gaps unchanged. Pure tone duration passed in ms via existing Note/32-bit SysTick deadline; maximum accepted note duration now 10000 ms, no change to 50 ms lease, current/ADC/limit/timing/stop protections or shutdown sequence. All 100 duration values and 500 editor arithmetic transitions checked; source inspection only, not target compilation or hardware validation. User also reported intermittent DOWN abort at 2% and end-of-tone CS spikes; cause remains unverified, no change to fault handling in this duration-only revision.


### Complete-cycle shutdown and drive-tagged ADC (20aca5e7, 2026-11-29)
User authorized changes after corrected scope captures showed MOT_CS ~4 V with INA and INB low ~173 us after INA fell, OUTB secondary rise ~4.3 V; consistent with off-state diagnostic signalling, not proof of internal cause. Earlier 40 V reading was scope attenuation error; no evidence of 40 V at PA0. Hardware input overvoltage concern remains. Normal notes now finish after ceil(f*ms/1000) complete commanded bipolar cycles at TIM2 update after negative half-cycle; independent SysTick timing-fault deadline requested duration+22 ms, 50 ms lease and immediate fault/limit/touch stops retained. 100% PWM can extend last polarity by IRQ latency; actual terminal symmetry not guaranteed. Beep uses single ADC conversions tagged at trigger under IRQ lock, with conversion spanning shutdown conservatively treated as active. Active clipping >=4090 aborts; active samples averaged in blocks up to 32 including final partial block, threshold >1982 unchanged. Off-state clipped samples counted separately during tail of block and 2 ms nominal post-note observation; successful selection reports FINISHED / OFF CLIP if any observed, otherwise FINISHED. ADC read failures still abort. Added observation modestly lengthens inter-note gap. Continuous ADC API retained for normal controller source. No changes to hardware/clamping, duty, frequency grid or duration editor. Source-derived duration/guard arithmetic checked 1826 cases; target compile and hardware validation not performed. Scope and test DOWN at low duty; compare FINISHED / OFF CLIP vs ADC CLIPPED; verify normal note end, early stop and output safety. Off-state classification does not make 4 V safe for MCU.


### Hardware validation: drive-tagged ADC (2026-11-29)
User reports pulling latest firmware and testing each of the six melodies once, sequentially at 10% duty. All six returned FINISHED / OFF CLIP. This establishes successful completion with post-shutdown clipping detected and no reported active-drive protection abort in these six trials. Exact flashed SHA, current waveform and repeated DOWN/other duty tests not supplied. Supports shutdown diagnostic hypothesis without proving internal driver cause or electrical safety of PA0. User also reported earlier firmware OUTA/OUTB pulses adjacent rather than evenly spaced; four-state drive discussed but not authorized/implemented. No firmware change in this checkpoint.


### Event-specific notification candidates (2026-11-29)
User measured 100 Hz at 10% duty causing overcurrent; lower frequencies require reduced duty. User requested four notification sounds. Replaced generic six with INVAL (160 Hz 55 ms, 110 Hz 55 ms, default 2%), FAULT (200 Hz 150 ms, 130 Hz 180 ms, repeated, default 4%), SAVE (1200 Hz 55 ms, 1600 Hz 65 ms, default 10%), TARGET (900 Hz 90 ms, 1200 Hz 90 ms, 1600 Hz 180 ms, default 10%). Existing 30 ms inter-note gap, cycle rounding, post-shutdown observation, initial 250 ms off guard retained. Duty tile opens selector for pure tone or each notification individually; settings RAM only. Pure tone remains default 10%, 18 frequencies and duration editor unchanged. Two unused grid cells noninteractive. Duty defaults tentative, not validated loudness or safe current at these frequencies; start low, current/ADC/lease/limit protections unchanged. Fault sound is bench selection only; actual production fault handling must not reenergize unsafe motor/driver after a protection event; no integration into driver branch. Save must indicate successful save, not merely button press if save fails. 1100 note/duty arithmetic checks passed, not a target build or execution test; hardware validation pending. Prior generic melodies superseded. No four-state waveform changes.


### Accepted notification parameters / integration handover
User reports INVAL and FAULT are fine at 4% duty, SAVE and TARGET at 10%. INVAL default updated to 4%; other note tables and duty values unchanged. These are user-accepted acoustic bench settings, not proof of production fault safety, all load conditions or electrical safety. User plans separate integration into driver branch. Port waveform/tables, not entire beep HMI or motor bypass; preserve normal motion protections, settings, USB and height tracking; never reenergize on unsafe faults; retain active/off ADC classification and complete-cycle termination, immediate abort priority. Keep actual fault sound inhibited when safety conditions do not permit motor excitation. No target build or hardware test performed for this default-only change.
