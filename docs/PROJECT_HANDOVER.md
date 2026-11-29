# Desk controller firmware handover

Repository: FLRHW/Touch. Active branch: `driver`; draft PR #3 targets
`port/desk-controller`. Hardware: FLRHW/Desk_controller rev 1.1.0.
Implementation source: `bb57ba05c41188a634c6a025c8b1a3a98311eb76` (2026-11-29).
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
still uses0..180 independently. Values right-align at x232, separate units start at x243. Screensaver time is
a combined value+unit in Values colour, right edge x232; Height-limit units use
Values colour. Preset-height editor units follow the input with one space.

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

Calibration: Height top-left/Touch screen top-right/Results bottom-left;
bottom-right is empty. Set current height is bottom-left on the single-page Calibration overrides.
Motion page 1:
Speed profile, Directions, Current envelope, Mode. Page 2: Height limits,
Max run time, Calibration overrides, Diagnostics. Speed profile: Lower/Raise
speed, Ramp up time, Deceleration; Deceleration: Distance/Minimum PWM.
Diagnostics is one four-tile page: Motor test top-left, Fault / Reset top-right,
Limit switches bottom-left, bottom-right empty. The combined Motor test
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

- FLASH53700/63488 bytes:9788 free (84.58% used); text53272 + data428.
  Unit/value styling adds224 vs53476-byte direct-tile checkpoint.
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



## Implemented refinement: unit/value styling and tile positions (2026-11-29)

User authorized all nine collected refinements UI-22..UI-30. Implemented:

- M1/M2/M3 editor cm follows the current number (or empty underscore) with one
  character-space gap. Same shared-editor spacing applies to current-height and
  endpoint-height entry; other editor units keep their existing positions/colours.
- Removed the top-right123 sample from every colour picker, including Values.
- Screensaver TIME now draws the full number+space+s in Values colour, with its
  right edge at x232 (same edge as Type). OFF remains unitless and right-aligned.
- Height limits cm uses Values colour, retaining numeric/unit column alignment.
- Motor test HEIGHT draws number+space+cm together in Values colour at x110.
  Cached updates paint backgrounds and clear the unused198-pixel tail through
  x308; unit moves with digit count and old cm cannot remain. Unknown SET HEIGHT
  stays red without a dangling unit. PWM prefix stays Text; healthy status/encoder
  details use Values. Fault details retain red. Touch/lease polling is preserved
  between the extra status draw calls, including slow-display/release tests.
- Limit-switch CONTACT and MAPPING labels stay Text; NO/NC contact behaviour and
  NORMAL/SWAPPED values use Values colour. No switch logic change.
- Diagnostics: Motor test top-left, Fault / Reset top-right, Limit switches
  bottom-left, blank/non-interactive bottom-right. Held reset behavior unchanged.
- Calibration: Height top-left, Touch screen top-right, Results bottom-left,
  blank/non-interactive bottom-right.
- Results ACTIVE label stays Text; CALIBRATED / MANUAL OVERRIDE uses Values.

All29 host suites pass. New test_ui_value_layout.py executes real HMI drawing in
both themes with distinct Text/Values colours: dynamic preset unit positions,
all four colour pickers without123, complete saver value right edge, limit units,
Motor test74.00 ->9.00 ->105.00 cm refresh/tail, split PWM status, NO/NC and both
mapping states, both provenance states, relocated actions and inert old slots.
Existing fault/menu/switch/teach/motor tests updated for the new positions or
split glyph calls; motion/current/lease/release/reset regressions pass.
Real Cortex-M4 ARM build/link passes: FLASH53700/63488B,9788B free (84.58% used),
224B larger than prior53476 image. Linker RAM21728/32768B unchanged (11040 free).
Build report references this source. No pin/clock/settings-layout/NVM/USB/motor
logic changes. No CI run, board programming or new hardware validation here.
Reported visual issues came from user hardware observations; exact flashed SHA
was not supplied, so they do not validate all earlier changes. Pending bench checks
are to pull/build/flash this source and verify these nine refinements on the LCD.

## Collected next-update refinements (2026-11-29; UI-31..33, not implemented)

User requested the following after the UI-22..30 delivery. Firmware source remains
bb57ba05c41188a634c6a025c8b1a3a98311eb76 (delivered at0654f98); this checkpoint
records requests only, with no firmware/build/regression/CI or hardware changes.
Exact flashed revision for these visual observations was not supplied.

- UI-31: In every numeric-entry screen, draw both the entered figure and its unit in Values colour (including initially selected/replacement text); place the unit after a readable single-space gap. Cover M1/M2/M3, Screensaver time, Lower/Raise speed, Min/Max height and all other figure-entry screens, including scale/current/decel/ramp/runtime/current-height/teaching entry. Keep selected-input replacement semantics, validation and button feedback unchanged.
- UI-32: Add missing colons: LOWER: and UPPER:, consistent with CONTACT: and MAPPING:. Align the left edge of CLEAR/ACTIVE with NORMAL/SWAPPED and the contact-behaviour values (currently x107). Preserve Text labels and Values-coloured results; no switch logic changes.
- UI-33: Use LOW: 73 cm; HIGH: 118 cm; Scale: 3624.78 cnt/cm; Active: Calibrated (example values). Consistent row spacing, common left edge for figures/status, labels including colon in Text colour and figures/status/units in Values colour. Retain two-decimal counts/cm display (e.g. 3624.78), stored 0.01 precision and existing motor calculations; user clarified the integer example was a typo. Active can also show Manual override; preserve no-calibration notice. Explain learned-versus-active scale distinction.

Results meaning verified against source: LOW/HIGH and Scale describe the saved
two-point physical calibration, with Scale using learned_scale_centi, not necessarily
the current manual counts_per_cm_centi. Active: Calibrated means the draft's
scale_manual is false (learned scale selected); Active: Manual override means a
manual scale was selected. Normal settings Save applies that draft to motor control.
Changing current height alone changes the absolute position reference, not this
scale-source badge. Restore cal copies the learned scale into the draft and clears
scale_manual; a changed scale on Save still invalidates height. Without a valid
learned calibration, Results shows NO HEIGHT CALIBRATION rather than either row.
The reworked Scale row will retain its meaning as the learned calibration scale,
including when Active shows Manual override. Its two-decimal display must not quantize
the stored or active scale. Await implementation go-ahead for this collected set.

## Screensaver wake bug in Calibration Results (2026-11-29; UI-34)

User hardware observation: while Calibration Results was open the saver started;
touching to return left the screen apparently frozen on the saver. Exact flashed
revision not supplied. Source bb57ba05 confirms a missing repaint: Results draws
once before its input loop; idle_poll returns from the saver with
ui_menu_invalidated=true, next_tap returns false, but Results does not redraw.
This explains a stale final animation frame after wake; a full MCU lockup has not
been established. Do not classify other screen wake paths as hardware-validated.

Fix is collected for the next update alongside UI-31..33, not implemented here.
Restore Results on wake, consume wake contact, preserve Back/draft and do not
reintroduce repaint on rejected touches. Review other draw-once modal loops and
test repeated idle/wake, all saver types/both themes and navigation after waking.
Firmware source remains bb57ba05c41188a634c6a025c8b1a3a98311eb76; this checkpoint is
documentation only, no build/regression/CI or hardware programming performed.
