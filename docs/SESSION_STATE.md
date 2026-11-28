# Current session state

Date: 2026-11-28. Repository: FLRHW/Touch, branch `driver`.
Implementation source commit: `7878d680a4a5de34511a085f44faeba1cfb4a3e1`.
A following documentation commit records this source; `git log -1` gives branch
tip. Parent a94a3949 (collected requirements); previous firmware 3775f295.
Draft PR #3 targets `port/desk-controller`; do not merge without user instruction.
PROJECT_HANDOVER.md contains architecture/requirements/decisions/safety/history;
BACKLOG.md distinguishes remaining work. Update both after hardware results.

## Latest delivery: combined test, menu Reset and home hint

- Source confirmed both diagnostic tests differed only in title. Keep one Motor
  test top-left with count/current/absolute height/PWM and A/B/x4, held Lower/Raise
  and passive external encoder observation. Remove duplicate Encoder test/action
  and unreachable relative-only mode. Top-right empty; Limit switches/Fault remain
  bottom-left/bottom-right. Saved motion settings and all protection paths retained.
- Fault / Reset now has RESET - HOLD 3s, not a read-only notice. Uses the same
  Motor_ResetFault eligibility as Home; valid continuous 3-s hold, immediate success
  repaint without reset button, consume full remaining contact through release,
  fresh command required. Short/interrupted/invalid/outside holds do not count.
  Persistent bad ADC/encoder and clock/emergency refuse; RESET BLOCKED keeps retry
  available after release. No motor fault: status/Back only. Screensaver suppressed.
- Home preset TOUCH TO STOP moves y130->125 exactly; manual stop semantics unchanged.
- New test_fault_menu.py covers actual overcurrent -> menu -> reset, health refusal,
  short/interrupted/invalid/outside holds, immediate hide and no held-drag restart.
  Existing combined-test slow LCD, lease/current/reversal/passive encoder checks
  pass; blank former Encoder tile is exercised as non-interactive.
- No NVM/.ioc/hardware/pin/clock/controller-protection changes. User reports the old
  tile lacked a reset action; new code is offline-tested, not hardware-validated.
- UI-10/11/12/13 and FW-09 remain queued: screensaver, title cleanup, four-tile
  Overrides/provenance, test height-unit alignment, proportional preset runtime.

## Retained preceding implementation

User authorized all collected refinements plus limit-switch support, independently
swappable roles and selectable NO/NC contacts, all under Directions. User confirmed
fitted switches close to GND at end stop. NO is the default/migration choice.

- UI-06: live height-teach count/height strings cached; no pre-clear of visible
  digits. Glyph backgrounds overwrite prior digits, clearing only unused tails.
  Review page paints once until an action changes it; no repeated full repaint
  while waiting. Host rendering assertions cover unchanged-value suppression.
- UI-07: review shows counts/cm, entered Low/High, configured Min/Max and M1–M3,
  plus validation result. ADJUST still corrects invalid values explicitly; no
  clamping. Source warning M1 OUTSIDE LIMITS compares configured Min/Max, not
  taught Low alone. User's reported 73cm/75cm case is not a confirmed validator bug.
- UI-08: Set current height moved from Calibration to Calibration overrides
  page2 (Next). It still saves a stopped whole-cm measured reference immediately,
  preserving learned scale/physical bounds/presets/limits. Home shortcut retained.
  Calibration retains Height/Touch screen top row, Results bottom-right and an
  empty bottom-left slot; no unintended Results relocation.
- UI-09: current envelopes Lower left / Raise right. Point 3 fields/cutoffs retain
  correct directional mapping; Points 1/2 remain planned.
- FW-07: existing decel distance/minimum approach PWM also applies near configured
  software Min/Max during referenced held Lower/Raise and diagnostics, plus presets.
  Full configured distance sets the bound zone; moving away from a bound is not
  slowed by that bound. Actual duty=min(startup ramp, preset target curve, bound
  curve). Bound/release/fault stops override floor; distance0 disables approach.
  Unknown height and explicit height teaching do not invent/bind software proximity.
- Directions now four tiles: Motor top-left, Encoder top-right, Limit swap
  bottom-left, Switch type bottom-right (NO/NC). Local Back cancels; OK keeps draft;
  parent Save applies/persists. Motor/encoder/role/polarity options independent.
- Physical limits: BOT/PA9 and TOP/PA10 GPIO inputs already existed. Read one
  GPIOA snapshot; NO closes GND at stop, NC opens GND at stop. Apply polarity,
  then optional Lower/Upper swap. Both switches use selected contact type.
- First asserted input sample stops toward its bound in SysTick (including setup,
  zero-duty ramp, teaching and unreferenced holds), cancels preset, leaves no
  motor-fault/reset requirement and permits retreat. Both active blocks both.
  Deassert must stay stable 20ms. Same held direction cannot restart on bounce;
  release/new command required. Physical contact never assigns a height.
  Filter state handles tick wrap; current/lease/encoder/reversal safeguards remain.
- Diagnostics / Limit switches is implemented, motor-stopped/live read-only:
  saved NO/NC, saved mapping, logical Lower/Upper ACTIVE/CLEAR. Draft changes do
  not affect motion/diagnostics until saved. Combined Motor test remains the held-jog diagnostic.
- Config v16 reuses former reserved bytes 34/35 for swap/NC, both0/1. Settings64,
  record 128, CRC 112, 15 slots/final 2 KB/62 KB firmware region unchanged. v1–15 default
  normal mapping/NO; touch/calibration/palette/ramp/reference/current fields kept.
- No .ioc/pins/clocks/PWM-frequency/build-unit or hardware-repository changes.
  PA9/PA10 were already inputs with external pull-ups. User paletteF816/C81B kept.

## Previous implemented baseline retained

Layered UI with * unsaved state and single-page counts hidden; independent UI
colours/theme/savers; home retained for presets and live manual height; 3-s fault
Reset hides immediately and requires release/fresh command; steady Point 3 current
limits; independent motor/encoder flips; clean stopped-height NVM/dirty markers;
0–5 s zero-based ramp in 0.1s steps; distance decel/minimum approach PWM; two-point
Low/High measured teaching, learned/active scale and Results/Restore; configurable
preset runtime 1–3600s default 120. Preset progress timeout 1s after deliberate ramp.
No closed-loop speed regulation, active braking or automatic homing introduced.

## Validation evidence

All 25 Python/GCC host suites passed, plus STM32/CMSIS/LL-header syntax using host
atomic-intrinsic stubs. test_limit_switches.py and test_switch_hmi.py exercise
actual motor controller/HMI; updated direction tests exercise all 16 combinations
of motor/encoder/switch-swap/NO-NC through saved and rebooted UI settings.

Coverage includes real backend GPIO decoding; normal/swapped NO/NC; first-sample
stop without foreground servicing, setup/teach/preset/unreferenced interlocks,
retreat, both-active inhibition, stable deassert and no bounce-held restart,
SysTick wrap; software-limit approach both directions, floor and startup overlap,
move-away/full-speed behavior, target/bound stop; live switch diagnostic routing,
Current height relocation and independent immediate NVM save preserving learned
calibration; review entered/limits/presets text and cached value rendering;
independently constructed v15 migration and v16 flags round-trip. All prior
current/ADC/lease/encoder/PWM/display/touch/saver/preset/height/reset suites pass.

No ARM compiler/target ELF/link here. Host linker guards check reserved-region
rules on test images, not the actual firmware size. Actual 62KB fit and hardware
validation remain pending; Clean/Build in CubeIDE before programming. No CI run.
User-reported prior calibration flicker/usecase are observations of earlier code,
not validation of this fix or switch/motion/current safety. Earlier basic fitted
motor operation, M2/M3 and height persistence remain historical evidence only.

## Next-revision screensaver request (documentation only)

UI-10: replace Blank screensaver with a Time travel animation if target flash/RAM
allows. Verify actual ARM link/62-KB code region, RAM/stack and animation working
storage before claiming it fits; animation visuals and saved Blank-ID handling
remain to specify. User explicitly clarified screensaver time0 means DISABLED:
keep the normal UI on, not an immediate blank screen. Existing positive10–300s
range/default60s otherwise retained. Label0 clearly as OFF/disabled in next UI;
preserve wake-touch consumption and motion/calibration safety gates. Firmware
unchanged; no build/test/CI run for this documentation-only update.

## Further next-revision requests (documentation only)

UI-11: consolidate menu titles using concise current-screen names. Change
UI / COLOURS to COLOURS (UI COLOURS also accepted), SAVER TIME to SCREENSAVER TIME.
Review other headings consistently without losing needed direction/point/step cues.

FW-09: user confirmed proportional preset timeout uses configured height span
(Max-Min), not calibrated physical travel. Full configured time represents that
whole span. Travel allowance=T_full*abs(target-start)/(Max-Min)*1.10; add ramp-up
and startup/actual reversal delay allowances separately. Do not silently include
those delays inside the proportional travel allowance or apply the10% twice.
Keep timer/elapsed accounting consistent, preserve preset-only scope and all
independent protection guards. Integer precision and short/decelerated/slow moves,
zero-distance and inward recovery from outside limits need explicit tests.
Current firmware still uses a constant max_run_seconds from preset command start.
No firmware/build/test/CI changes for these recorded requirements.

## Next-revision Calibration overrides layout (documentation only)

UI-12: replace current two-row/two-page Overrides with a single four-tile page.
Encoder top-left, Restore cal top-right, Set current height bottom-left; unused
bottom-right stays empty/non-interactive. No page count or Next. Under ENCODER,
show CAL or MAN only; no numeric ratio or cnt/cm on this small tile. Show active
numeric scale and cnt/cm inside its edit screen. Preserve provenance, manual-edit
warning, restore and immediate measured-height behavior, and shared draft/Save.
Current firmware remains paginated until implemented; no firmware/tests/CI changed.

## Next-revision test height-unit alignment (documentation only)

UI-13: user reports Encoder test values overwrite height cm, while numeric value
position is satisfactory. Keep value start x110; move cm to a separate column to
the right of the height value. Shared Motor test should match. Source confirms
HEIGHT cm starts x14 and reaches x113 at11px/glyph, overlapping x110 values.
Reserve the unit column in value/tail-clear bounds, not merely its initial label
position; leave space for negative readings and SET HEIGHT. Observation is not
complete hardware validation. No firmware change, test/build or CI for this note.

## Known limitations and planned work

- Physical switch cutoff removes drive; inertia/coasting still determines physical
  stop. No automatic deceleration based on an unseen switch's distance, automatic
  reference at switch contact, hardwired inhibit, relay/diode/TVS change or certified
  collision protection. NO unplugged wires look inactive; NC unplugged wires block;
  stuck/shorted contacts and all electrical failures cannot be identified reliably.
- Both switches use one saved NO/NC setting. Verify polarity and role mapping with
  motor stationary before movement. Incorrect mapping/configuration defeats the
  intended directional inhibit. Switch contact does not bypass current/lease faults.
- Deceleration toward software limits needs a valid encoder height/scale. Teaching
  deliberately bypasses software limits/approach, while physical switches remain.
- PWM is not regulated speed; zero-based startup and insufficient approach floor
  can stall. Current is nominal K1540/R820/VDDA3.3V, needs bench comparison. Default
  0.1A may trip startup. 1-s progress guard can reject slow/coarse encoder motion.
- Whole-cm calibration endpoints, healthy increasing signed counts required. A
  cancelled teaching run keeps learned calibration but invalidates current height.
  Motion while unpowered and missed edges remain unobservable; software height
  can be wrong. Flash/debug stalls can lose counts. Single-page journal rollover
  is not power-fail atomic; newer records are not safe firmware-downgrade promises.
- Full current envelopes Points 1/2 remain deferred until user current-shape
  measurements; do not decide interpolation/time semantics now. Timed/no-encoder
  mode, sounds and further current-limit-specific UI response remain planned.
- HTML prototype predates firmware refinements; source/handover is authoritative.

## Next bench steps

1. Pull `driver`, refresh CubeIDE, Clean/Build; confirm actual image fits 62KB.
2. Motor stationary: Diagnostics / Limit switches. Default NO: close Lower then
   Upper to GND; check each ACTIVE. Set Directions / Limit swap, OK then Save,
   verify roles swap. Set NC, Save; grounded contacts CLEAR and opening ACTIVE.
   Test with suitable switch wiring rather than motion into a hard stop.
3. Restore correct fitted NO/NC and mapping. With unobstructed short travel verify
   each switch stops toward its end, both active blocks both, retreat remains
   possible, held contact/bounce cannot restart, release/new command is required.
   Check manual, nearby preset and calibration jog. Record exact flashed SHA.
4. Referenced height: probe PWM toward configured Min/Max; ensure existing distance
   and floor shape approach, stop at bound, moving away uses programmed duty,
   release/fault immediate. Check startup-ramp overlap and preset-target approach.
5. Teach calibration: check stable values and review entered heights/limits/M1–M3;
   adjust invalid values, Save and reboot. Test Current height on Overrides page2
   and envelope Lower/Raise placement. Verify local Back/Cancel/Save semantics.
6. Independently validate current scale/cutoff, encoder accuracy/coasting and Reset
   eligibility. Update SESSION_STATE.md and PROJECT_HANDOVER.md with actual bench
   outcomes, distinguishing observations from completed validation.
