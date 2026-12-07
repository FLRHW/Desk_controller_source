# Production motor notifications

Date: 2026-11-30. Branch: `driver`. Implementation source:
`f290e56a772109ef0ccb978065ceaa2090e1027e`. Initial integration was b0641214 (delivered a9e2851).
Selected implementation from `beep@5861c76dbefd9cb67e29d9f80a42484cfbe8c911`;
its latest source and both handover/state documents were inspected. This is a
selective integration, not a merge of the experimental HMI or controller bypass.

## Sound duty / PSU shutdown bench findings — 2026-12-06

Following ab2ea49 (implementation88d8eb76), user tested50% sound duty with the
Lower-at-minimum Invalid melody. First interruption required a physical Home
fault reset. A retry interrupted the sound and left Raise/Lower apparently
inoperative without a Home fault/reset indication. Diagnostics showed:
"No motor fault", retained "Last: SND INVALID N2", elapsed9ms,
"I/LIM: ADC CLIP /4.00 A". This is a retained snapshot, not proof of a currently
latched motor fault or a numeric current measurement during clipping.

User then identified a PSU shutdown and confirms resetting the PSU restores
functionality. No firmware fault-reset/display defect is established by this
incident: loss of motor supply explains no movement while MCU/UI stay alive.
The cause of the supply protection (inrush, shutdown transient, regeneration,
other) was not measured; do not assign one without evidence. The prior ordinary
overcurrent taper mitigation does not establish all audio/PSU combinations work.

Hardware results:20% previously reported working with reboot persistence;
30% subsequently completed five repetitions;50% caused a PSU shutdown in the
reported trial. Record30% as a five-repetition bench PASS for the user's tested
setup/melody, not universal/load/PSU validation or proof that all duties below50
will succeed. Other melodies/conditions were not specified for those repetitions.
No additional immediate test requested. Use a reported working setting for
normal operation;50% remains configurable per user request, not endorsed as a
validated operating choice.

No source/protection/limit/default/NVM/GUI change is made here. Keep ADC clipping
and sound current protection enabled; do not bypass them or add movement retries.
If this compatibility issue is pursued later, capture supply/waveform/current
and termination timing before proposing an audio taper, parameter limit or
supply-fault UI. No such feature is implemented/approved by recording this report.
Firmware runtime88d8eb76,66-suite/ARM build and GUI runtime/test evidence unchanged;
this is a docs-only hardware observation update, with no rebuild/test rerun.

## UI / Sounds submenu and50% duty — 2026-12-06

Firmware implementation `88d8eb763006fa97a0fd675f3b7965b5f457e15f` on driver; a following documentation
commit records delivery. GUI runtime unchanged; no GUI update is needed.

Hardware report following the previous ee9e260 delivery: user confirms sounds
work at20%, duty persists after reboot, and the sound-current maximum is8A.
Record audibility at20%, saved-duty persistence and8-A setting availability as
user hardware PASS. This is not a measured8-A trip-threshold validation or a
confirmation of the screensaver Values colour; do not infer those results.

Implemented now: UI -> SOUNDS opens one four-position tile page:
ON/OFF top-left, MAX CURRENT top-right, DUTY bottom-left; bottom-right unused.
ON/OFF toggles the existing draft mute flag. Max current retains0.1..8.0 A
in0.1-A steps; Duty is now1..50% in1% steps. Both retain existing numeric
editors and global draft Back/Cancel/Save behavior. Current Envelope now has
only Lower/ Raise envelopes, with former sound tile locations non-actionable.
Existing saved duty/current are not reset: a saved20%/8-A configuration remains
20%/8A. Defaults remain4%/3A. Settings version22/layout/record size, calibration,
height, timed profile and USB FIELD IDs remain unchanged. FIELD24 is still duty
in percent, now accepting/readable up to50. No settings writes added over USB.

Bipolar waveform, frequencies/durations,30-ms note gaps, once-only notifications,
ADC acquisition-start classification, current/clip/limit/latched-fault gates,
TIM2 ownership, IWDG and command leases are unchanged. The dead fault melody
remains removed; old wire event1 remains reserved.

Validation:66/66 firmware host suites pass. Extended real-HMI tests exercise
submenu navigation, mute/save/cancel and removed/unused tile hits; parser/NVM
checks cover1..50, rejection of0/51/extra digits, exact old v22 saved20%/8A
preservation and50% save/reload. Scheduler tests play all three motifs at1/4/20/50;
actual PWM2 backend tests include50% cycle completion/restore/safety aborts;
current/clipping shutdown tests also run with maximum duty50. No physical board
or Qt GUI was exercised by the agent. GUI code is unchanged; prior16-test result
is carried forward, not claimed as a new run.

Actual Arm GNU14.3.1 -Os/single-partition LTO: FLASH62932/63488B,556B free;
RAM25008/32768B,7760B free (text62428,data504,bss24504). Delta:+24FLASH/no RAM
versus previous delivery. ARM_BUILD_REPORT.json fingerprints match built sources.
GCC13/CI not run. New menu and duty above20% are hardware-pending.

Next: pull driver, Refresh/Clean/Build/flash. Check UI -> Sounds contains the three
options, old motion-envelope sound tiles are absent, saved duty/current survive,
ON/OFF/Save/Cancel work and edited duty survives reboot. Start at the already
working20% before incrementally trying higher duty if desired. No recalibration
or GUI update is required by this change.

## Screensaver Values / shared sound settings delivery — 2026-12-06

Firmware implementation: `e4347a01e07ed3848a70790cacfcae3ce7258ae8` on driver. The following
documentation commit records this delivery; use git log -1 for the delivery tip.
Implemented/offline-tested/actual ARM-linked; new settings and colour behavior
await user hardware validation. Earlier GUI/IWDG bench passes are retained below.

- All four screensavers now use value_colour_index rather than colour_index
  (Boxes). Black still falls back to white on the black saver background. Dimmed
  tails, themes, timing, wake contact consumption and USB wake policy are unchanged.
- Motion control -> Current envelope is four tiles: Lower envelope, Raise envelope,
  Sound limit, Sound duty. Sound limit is0.1..8.0 A in0.1-A steps, independent of
  motion envelopes. Existing saved limits and the3.0-A default are preserved.
- Sound duty is one shared1..20% setting, in1% steps, default4%, as selected by
  the user. It applies to Invalid, Saved and Target, including their every note.
  UI -> Sounds remains the persistent ON/OFF toggle. Save/Cancel and input limits
  use the existing numeric editor. Duty/current changes do not invalidate timed
  calibration. Upgrade default4% makes Saved/Target quieter than their old10%.
- Fault melody frequencies/durations and the dead request are removed: trip()
  latched the fault before Notify, and every latched fault prohibits excitation.
  Fault handling, current/clip/physical-switch/encoder/ownership gates stay intact.
  USB event IDs stay Invalid0, Saved2, Target3; former Fault1 is reserved/rejected.
  Bipolar PWM2 generation and complete-cycle note termination are unchanged.
- Settings v22 reuses reserved byte43 for sound_duty_pct. v1..21 migrate to4%;
  v21 sound limit and all existing calibration/settings/reference data are kept.
  DeviceSettings104B, records168B, CRC offset152, commit160 and11 slots unchanged.
  Single-page rollover limitation is unchanged. Older firmware cannot read v22
  records reliably; preserve the current checkout when upgrading.
- DT v1 retains every previous FIELD/opcode/reply ID and timing. Appends read-only
  FIELD24 for shared duty (percent), making25 numeric fields; no GUI/protocol write
  command added. Existing Home GUI remains compatible without updating its code.

Validation:66/66 firmware host suites pass;16/16 GUI unit tests pass. New sound
settings suite independently constructs v20/v21 records and verifies whole-record
migration, calibration/height/timed preservation, invalid v22 fallback and ranges.
Extended tests cover real menu save/cancel, all three motifs at1/4/20%,8-A audio
cutoff and clipping, unchanged safety/ownership/ADC tags, reserved event rejection,
USB FIELD24, PWM2 boundaries/duty at1/4/10/20%, and Values/black fallback across
all savers/both themes. These are host tests, not new electrical hardware results.

Actual Arm GNU14.3.1 -Os/single-partition LTO build: FLASH62908/63488B,
580B free; RAM25008/32768B,7760B free. text62404,data504,bss24504.
Delta from prior62848/25008:+60FLASH, no RAM increase. Source fingerprints in
ARM_BUILD_REPORT.json match built C/assembly bytes. GCC13 not rebuilt. No CI or
board programming by the agent. No new dependency or GUI runtime change.

Hardware status updates: user explicitly reports the current envelope tested
and validated and taper timings fine; record those as user hardware PASS without
inventing electrical captures. Encoder-loss/wrong-direction hardware testing is
user-deferred before first release; protections and offline tests remain enabled.
New sound duty choices (especially above the accepted baseline) and screensaver
mapping are not claimed hardware-tested. Prior validated waveform findings remain
historical engineering evidence in SOUND_INTEGRATION.md.

Next user steps: pull firmware driver, Refresh/Clean/Build/flash in CubeIDE;
leave old build/debug stash unapplied. Check calibration/height/settings retained,
Sound limit up to8A, Sound duty default4 and editable/persistent1..20%, existing
Sounds toggle, then play Invalid/Saved/Target and verify saver follows Values.
Start with4%; changing the selectable ceiling does not automatically raise it.
No additional encoder-fault injection requested before first release.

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

## Timed-mode compatibility2026-12-01

Source `afd0728cffee71f31e5246b1b56865544b75c58d` makes encoder readiness/epoch checks mode-aware:
explicit Timed mode can play existing accepted notifications without an encoder.
It does not weaken active/off-tagged ADC classification, current limits, physical
switch/audio ownership gates or latched-fault suppression. Audio contributes zero
to the timed height estimator. Mode-specific sound completion and clipping tests
pass; all49 suites and actual LTO ARM link pass. Hardware validation pending.
Sounds ON/OFF and the once-on-release prohibited boundary action are unchanged.

## Latest delivery: prohibited limit actions and timed-mode draft (2026-12-01)

Implementation source `001854ddb16ddab494d9a223fac344bbc6bf3032`; a following documentation commit records it.
All41 host suites pass. Actual ARM13.2.1 -Os/hard-float/nano build:60724/63488 FLASH
(2764 free),21936/32768 linker RAM (10832 free), text60292/data432/bss21504.
Delta versus preceding snapshot/8-A image:+112 FLASH,+8 RAM. Input hashes match
Core source/headers. New limit-action sound is **implemented/offline-tested/ARM-
linked; hardware pending**. No board programmed or CI run.

An outward held Raise at/above configured Max or Lower at/below configured Min
now queues one Invalid motif after30ms stable release. It does not repeat while
held; a new distinct press can notify again. This preserves touch-preempts-sound,
Sounds OFF and all physical/current/encoder/fault/audio ownership gates. Allowed
movement away supersedes the pending rejected-action notice. The common manual
preparation path covers Home and Motor Test; explicit height teaching bypasses
software bounds as before and does not queue this sound. No limit, motion,
waveform, settings layout/version or USB behavior was changed. Tests exercise
both bounds, a long hold with a10ms release glitch, two distinct presses, mute,
allowed interior movement and unchanged existing sound/safety regressions.

### Hardware feedback recorded2026-12-01

User confirms the8-A ceiling is available and Reset highlights while held.
User says the envelope "seems to be working properly": positive bench observation,
not independent validation of every stage/time/current threshold or ADC accuracy.
Limit switches are explicitly **still untested**. No new hardware confirmation
was supplied for fault snapshot fields/retention or50ms taper timing.

### Timed mode remains a proposal only

See [TIMED_MODE_PROPOSAL.md](TIMED_MODE_PROPOSAL.md). Confirmed choices: guided
held-control calibration; reuse saved estimated height; after interrupted motion
offer stale saved estimate with a warning and explicit user choice; fixed
calibrated directional cruise speeds initially; **retain ramp-up and deceleration**.
This supersedes the earlier suggestion to disable ramps in a simple first mode.

The draft proposes separate directional full-span measurements, an explicitly
marked estimated-height UI, PWM-weighted integration including stopping tails,
physical-endpoint drift correction, separate saved mode/calibration provenance,
and mode-aware diagnostics/protections. Those details are not yet approved or
implemented. In particular the linear duty/speed approximation and first-pass
calibration without a valid deceleration distance estimate need review/bench
validation. Existing Mode tile remains a preview; no timed estimator/calibration,
new settings schema, encoder-free operation or boot recovery was implemented.

Next: user reviews the proposal; hardware-check the new boundary notification
and outstanding limit switches before later timed-mode commissioning. Use a
separate implementation go-ahead for timed mode. Preserve old encoder operation.

## Previous delivery: persistent Sounds toggle (2026-11-30)

Implementation source `f21dc66090190054a99dd3c0d137ea6d6110998a`; a following documentation commit records it.
UI -> Sounds is now an ON/OFF tile: each tap toggles the settings draft in place,
sets the unsaved asterisk, and opens no child page. Save applies/persists it;
root Cancel discards it. OFF suppresses all four notification events (including
Save itself); saving ON restores the normal Save confirmation. Existing latched
fault restrictions remain. No waveform, current supervision, timer ownership,
encoder, stop taper, USB or ordinary motion behavior was changed.

The Event/Result/Done/Clips/Notes page and production counter/status collection
are removed. `MOTOR_SOUND_DIAGNOSTICS` is an explicit host-test instrumentation
option only, absent from normal firmware; it retains regression observability
without production RAM/counter writes. Per-conversion drive-state classification,
active clipping checks, shutdown conversion drain and safety gates remain active.

Settings v19 reuses byte47 (formerly decel_reserved) as sound_muted:0=ON,1=OFF.
DeviceSettings stays80 bytes; records stay144 bytes, CRC128/commit136,13 slots.
Versions1..18 migrate to sound ON without changing other settings/calibration.
Old firmware cannot read v19 records; downgrade is not a supported persistence path.

All40 host regression suites pass, including production-without-diagnostics mute
coverage, actual HMI toggle/Cancel/Save/reboot, disabled invalid-value silence,
re-enable confirmation, active cancellation/drain, v18 migration and motion while
muted. Actual ARM13.2.1 -Os/hard-float/nano link: FLASH59936/63488 bytes (3552 free),
RAM21904/32768 (10864 free); text59504/data432/bss21472. Net saving versus previous
60924/21968 image:988 FLASH and64 RAM. Same source with diagnostic instrumentation
linked uses60232 FLASH/21968 RAM: removing collection alone saves296 FLASH/64 RAM.
No sound_stats/ReadStatus/status-page symbols exist in production ELF.

New toggle/migration is **implemented/offline-tested/ARM-linked; hardware pending**.
Earlier production sounds remain user-confirmed audible; that does not validate
the new toggle. No board programmed or CI run. Bench next: toggle OFF + Save,
confirm invalid/target/save silence after reboot; toggle ON + Save and confirm
notifications return. New50ms stop paths from the preceding delivery still await
hardware validation. User requested no repeated ADC-voltage protection reminders;
retain the engineering record in repository documents without repeating it in
routine progress/final replies.

## Evidence and parameters

**Hardware accepted:** user reports the four melodies/duties below are suitable.
**Earlier production integration:** user subsequently confirmed sounds work.
The latest ON/OFF toggle has40 passing host suites and a real ARM link, but is
not yet hardware-validated. Exact flashed SHA for acoustic
bench observations was not supplied. Acceptance is not proof of safety at every
load/supply/current-limit setting or actual symmetric terminal voltage.

| Notification | Frequencies Hz | Requested durations ms | Duty per half-cycle |
| --- | --- | --- | --- |
| Prohibited value | 160, 110 | 55, 55 | 4% |
| Fault | 200, 130, 200, 130 | 150, 180, 150, 180 | 4% |
| Settings saved | 1200, 1600 | 55, 65 | 10% |
| Target reached | 900, 1200, 1600 | 90, 90, 180 | 10% |

Nominal inter-note off gap30 ms at the1-ms scheduler resolution, including the
next direction's2-ms setup. Initial selection waits250 ms off plus2-ms setup.
Durations round up to complete cycles, exactly as in the tested beep generator:
`cycles=ceil(frequency*duration_ms/1000)`. Thus110 Hz/55 ms lasts7 cycles (~63.64 ms),
not a truncated55-ms half-cycle. Final note includes at least2 ms off observation
and drains its outstanding conversion before completion/handoff is recorded.

Preserved hardware findings:

- 100 Hz/10% caused overcurrent; low frequencies need lower duty. No such100-Hz
  test tone was added to production. Accepted low motifs use4%.
- Bipolar excitation was audible up to3 kHz. Production's highest note is1600 Hz.
  Actual terminal voltage symmetry/full polarity reversal is not established;
  VNH7070AS switching delay can affect short half-cycles.
- MOT_CS ~4-V pulses after intentional off (INA/INB low), with captures consistent
  with off-state diagnostics. This is not proof of internal cause or electrical
  safety. The corrected earlier scope reading was4 V, not40 V.
- Old melodies sometimes aborted because acquisition overlapped shutdown. After
  per-conversion drive tagging, all six earlier experimental melodies completed
  once sequentially at10%, reporting FINISHED / OFF CLIP.
- The ~4-V ADC-pin input remains an unresolved **hardware protection concern**.
  Recording an off-state clip neither clamps the input nor establishes it is safe.

## Waveform and ownership

`motor_control.c` owns the scheduler and ordinary motor state. `motor_io.c` owns
GPIO, TIM2 and ADC. No new production C build unit or alternate experimental HMI.
UI/Sounds directly toggles ON/OFF, applied/persisted on Save; the old diagnostic
page is removed. No duty/frequency controls. Settings v19 keeps the same record size.

The tested waveform is retained: timer half-period counts `150000000/(2*f)`,
PWM2 compare `counts-counts*duty/100`, minimum3000 counts (20 us) command blank.
TIM2 update flips only the two complementary INA/INB states and follows HSDA/HSDB
with SEL0. **No alternative four-state bipolar waveform.** Normal end is after a
negative half-cycle, before commanding the next positive. Late IRQ after its PWM
blank stops/faults; explicit cancellation and emergency termination are immediate.
TIM2 update IRQ priority1 is higher than ADC1_2 IRQ priority2.

| State | Motor outputs / ownership |
| --- | --- |
| Pending event | No ownership yet; normal motion wins and discards request |
| Prepare | Stopped-only height dirty marker first, then recheck health/ownership |
| Guard / setup | Sound owns TIM2/ADC; outputs remain PWM-off until setup completes |
| Note | IRQ-driven bipolar output, native-rate ADC monitoring, independent SysTick supervision |
| Gap / tail | Outputs off, conversion tags retained and off clips recorded |
| Cleanup | Outputs off immediately; drain pending conversion, restore PWM1/ARR9999/15 kHz and disable audio IRQ acquisition |
| Handoff | Fresh ordinary service clock;250-ms polarity guard from last sound off, existing setup/command leases still apply |

Sound never borrows an ordinary motion command or changes MOTOR_FAULT to STOPPED.
A new touch cancels the pending/active selection; normal Request/MoveTo/Stop,
configuration changes and emergency stop have priority. No melody resumes later.
Pending/active events are not queued indefinitely; overlapping notifications can
be suppressed. Every invalid tap/confirmation, actual Save success, new fault or
target-completion edge is detected once, not retriggered by a persistent display.
Foreground sound servicing must remain fresh within50 ms; a display/UI stall
cannot keep the waveform alive. There are no playback delays/busy waits in IRQs.
The existing synchronous dirty-marker flash occurs before ownership/excitation.

## Eligibility and fault policy

All notifications require stopped ordinary motion, healthy initialized encoder
and current backend, saved valid settings, no teaching, no active/filtered limit
switch in either direction. User-approved operating Min/Max do not gate the
notifications, including at their endpoints; ordinary translation limits remain.
Raw limit contact also stops directly in the waveform IRQ. Encoder
epoch/health and physical limit state continue to be supervised during sound.
Unknown height remains unknown; no audio path zeros encoder counts or invents a
reference. A target at a software boundary may play its reached motif; an active
physical end stop or another safety gate can still legitimately suppress it.

**Every existing latched motor fault is conservatively ineligible for excitation.**
Current/sense, encoder, stall, wrong direction, runtime, lease, clock and emergency
faults imply an unsafe or unverified motor condition. A new fault is counted once
and suppresses/cancels sound; its latch/recovery policy remains intact. The tested
Fault melody is ported, but no current latched-fault condition has been declared
safe just to make it audible. Making a particular fault audible needs a justified
safe policy or a separate annunciator, not a fault bypass. Reset is never invoked
by sound. Cleanup sample errors cannot overwrite an earlier emergency latch.

Audio current limit is the independent saved Sound limit (0.1–3.0 A, default3 A).
It no longer follows the motion Point3 limits. Nominal current gain
is unchanged (1540,820 ohm,3.3 V). Twofold overload trips at the first valid partial
mean; smaller sustained excess trips after40 ms. Active clipping>=4090 trips
immediately. A partial mean is updated as active samples accumulate, reset after32
and at the next note; final active samples are processed even after normal stop.
Normal motion keeps its direction-specific limits,20-ms sampling and bounded32-
sample read; current-read settling, reset-health checks and all ordinary motion
supervision remain. An explicitly low saved Sound limit may abort playback.

## ADC acquisition and shutdown classification

ADC remains12-bit,15-MHz asynchronous clock and247.5-cycle sampling. Single software
conversions replace the old continuously running mode in source and Touch.ioc.
Normal motion obtains32 fresh samples with the original total2-ms bound. During
sound, ADC1_2 EOC interrupt immediately starts the next single conversion after
processing the preceding one: acquisition runs at conversion cadence, **not a1-kHz
scheduler grid**, avoiding aliasing the short higher-frequency PWM pulses.
A2-ms conversion/IRQ-service deadline faults rather than accepting stale data.

Tag and trigger occur atomically against stop/timer interrupts. Active means an
entire driven note (including its PWM blank/recirculation intervals); a conversion
which starts active and completes after shutdown remains active. Each EOC is
classified separately. Active clipping trips, off clipping increments cumulative
`sound_stats.off_clipped`; no whole acquisition block crossing shutdown is ignored.
ADC errors abort, including final partial acquisition. Final completion is only
counted after the converter is drained. Stop/preemption drains without excitation
before ordinary current polling regains ownership; IRQs are disabled/cleared at
handoff. Both acquisition and waveform handlers are in STM32 IRQ source; CubeMX
NVIC entries match priorities. Single-bank flash is never written while audio owns
the hardware; stopped height checkpoints wait for sound completion/coasting.

## Notification edges and persistence

- Invalid/prohibited numeric input or confirmation, invalid settings Save and
  relevant height/calibration validation attempts request the prohibited motif.
  Safety gates can suppress it (notably while teaching or faulted).
- Save motif is requested after successful settings Save, including acknowledged
  unchanged valid settings, explicit measured-height save and taught-settings save.
  Field OK/palette OK only edits a draft; automatic height checkpoints never beep.
  Flash failure/cancel never announces Save success.
- Target motif uses an explicit reached flag for actual automatic target crossing,
  including a target at a configured bound. Cancel/fault/physical switch/stall or
  already-at-target does not synthesize a success event. Physical safety wins.
- A clean known height is marked dirty before any audible excitation. TIM4 keeps
  counting; the existing stopped/coasting checkpoint later preserves the actual
  position. Interrupting playback/power still requires height confirmation as
  before. Single-page journal rollover/off-power movement limitations remain.

## Verification and bench work

All33 Python/GCC host suites pass. New tests:

- `test_motor_sound.py`: all exact tables/duties/gaps, once-only completion, normal
  motion priority/handoff, touch during note/gap, stop/emergency, clock wrap,
  bounds/limits, encoder health/epoch/tracking, lease/timer/ADC/current failures,
  final/cancel-spanning active clipping, off clips, failure of prepare callback,
  no latched-fault bypass, target-completion reasons and no automatic restart.
- `test_sound_wave.py`: actual production LL waveform code/register ordering,
  two-state polarity updates, ceil cycles/blank/duties, full-cycle end, immediate
  IRQ aborts, restore15-kHz normal PWM. No synthetic four-state generator.
- `test_sound_hmi.py`: real HMI/flash/height path for invalid, Save, reached/cancelled
  target and fault events; failed Save silence, checkpoint/dirty marker, active
  safety gates and fresh-touch cancellation.
- ADC backend test now executes the native32-conversion IRQ chain without a tick,
  trigger tags across off/on changes, active/off clipping and missing IRQ deadline;
  existing initialization/calibration/acquisition/tick-wrap tests remain.
- Existing UI, USB source/build, NVM, encoder, current, switch, calibration, reset,
  ramp, deceleration, timeout and motion regression coverage retained. Host-only
  weak sound seams are excluded from production source folders/build.

Initial integration ARM13.2.1 -Os/hard-float/nano link used56924 FLASH/21864 RAM.
Diagnostic checkpoint used57804 FLASH/21872 RAM. Current endpoint-policy update
uses57736/63488 FLASH (5752 free),21872/32768 linker RAM (10896 free):68 FLASH bytes
less than that checkpoint.
Latest ARM_BUILD_REPORT.json records source hashes/compiler/linker/header/ioc data.
Linked ADC/TIM2 IRQ and real backend symbols were checked. Whole-program peak
stack/IRQ latency/CPU load still require hardware measurement; per-function .su
is not a full nested-stack proof. No CI run or board programming performed here.

Bench next (record exact flashed SHA in mandatory handover/state documents):

1. Pull driver, refresh/Clean/Build CubeIDE. Confirm normal15-kHz PWM and saved
   settings/reference/palette/USB before testing audio; compiler sizes can differ.
2. Use the same unloaded/current-limited bench setup. Check invalid value motif,
   successful changed/unchanged Save and a mid-range preset target. Verify one
   notification per action and no Save success tone on invalid/cancelled input.
3. Probe PWM/INA/INB/SEL0/MOT_CS for note shape, full-cycle shutdown, gaps and active
   vs off-state clipping. Inspect cumulative sound_stats counters/sound_phase in
   debugger if needed. Do not equate an off clip with safe ADC input voltage.
4. Touch/new movement during tone/gap: immediate off, no replay, normal motion
   returns after polarity guard at15 kHz. Verify limits/bounds/encoder tracking,
   coasting checkpoint and reboot reference. Do not provoke hazardous faults just
   to obtain a Fault tone: all present latches are intentionally silent.
5. Recheck current thresholds under the production IRQ acquisition and foreground
   drawing/USB load, lease cutoff/reset behavior and complete melody termination.
   Acoustic acceptance on beep does not validate these production interactions.

## Original boundary-silence report / status readout (superseded policy)

User observed silence for invalid M1 entry and M1 arrival, no fault/Reset, then
confirmed M1 equals Min. The strict gate explains arrival silence and would also
explain invalid-entry silence at that position; the position during the invalid
attempt was not independently confirmed. No hardware playback success has yet
been confirmed on driver. Tests now reproduce both with
silent/no-fault/HEIGHT LIMIT, and an interior target with completed three-note
playback. These do not weaken the gate or validate acoustic/voltage behavior.

Historical diagnostic page (removed by latest delivery): UI -> Sounds reported Event, Result, Done, Clips, Notes.
The original Result distinguished HEIGHT LIMIT / LIMIT SWITCH / other suppression
from ADC/current/encoder/timer/lease failures and touch/Stop cancellation. Counters
are cumulative since boot; Done means completed selections and Notes means notes
started, not completed. Clips are off-state clips, not an assurance about4-V input
safety. The page does not play a test tone and restores correctly after saver wake.
Those moving-inward instructions are superseded by the explicit user policy below.
If sound is silent after this update, record Event/Result/Notes and flashed SHA.


## Current policy: operating height limits do not mute sound (2026-11-29)

User explicitly rejected the earlier conservative software-height audio gate:
accepted notification waveforms do not cause observable motor movement on their
bench, and configured Min is deliberately above the mechanical bottom. Decision:
**Min/Max are operating limits for translation, not notification eligibility. Do
not reintroduce this sound gate merely because the desk is at a configured limit.**

Implemented: remove the audio-only known-position Min/Max test. Invalid, Save and
Target notifications may play at Min and Max (and are not suppressed solely by
configured height). Normal held/preset travel, deceleration and outward software
limit stopping are unchanged. True physical limit switches still suppress/stop
bipolar sound; current/ADC clipping/timeouts, encoder readiness/reference epoch,
latched-fault, teaching, touch/emergency and timer/ownership gates remain. Encoder
counts/reference/checkpoint tracking continues if any edges occur; no count is
zeroed or ignored. Waveform, duty/timing, ADC IRQ and NVM layout are unchanged.

Removed the now-unused HEIGHT LIMIT diagnostic outcome. UI/Sounds continues to
show DONE or the remaining actual suppression/abort reason; reason IDs are not
persisted. All existing latched motor faults remain ineligible for excitation.

All33 host suites pass. HMI tests now assert invalid notification at Min=M1 plays
its two notes and arrival there plays the three target notes, both DONE/no fault.
Scheduler tests play Save at both Min and Max then verify ordinary outward travel
still cannot energise. Existing physical switch/current/ADC/encoder/lease/emergency/
NVM/normal-motion tests pass. Real ARM build/link passes: FLASH57736/63488B (5752
free), RAM21872/32768B (10896 free),68 fewer FLASH bytes than the diagnostic build.
No CI run or board programming. New production behaviour at operating endpoints
remains hardware-pending; the user's no-movement statement is bench evidence for
the accepted motifs/setup, not a blanket assertion for all motors/loads.

Next bench: pull/build/flash; with physical end-stop inputs clear, retry invalid
M1 entry while at Min and automatic arrival at M1=Min. Check sound and UI/Sounds
Event/Result/Notes, regular travel limits, live height and normal current protection.
Record exact flashed SHA and actual results in both handover documents.


## Motion acquisition/envelope update (2026-11-29)

Current implementation source `c01e7fc5470ba708df5c58da044a66a104df549d`. Normal motion now uses TIM6-paced
250us individually tagged samples and4-sample rolling-average envelope cutoff.
This supersedes the historical20ms/32-sample normal-motion path above. Shared
ADC IRQ dispatch distinguishes motion from native-rate sound ownership. TIM6
stops before audio; in-flight tagged conversions are drained, not discarded.
The ordinary startup Unlimited/clipping exceptions NEVER apply to sound; existing
sound tables, native sample chain, active/off classification, current threshold/
40ms sound-overload policy and all latched-fault suppression remain.35 host suites,
including an explicit motion-exception-versus-sound active-clipping test, pass;
ARM59512 FLASH/21944 RAM. User previously confirmed production sounds work; new
motion/sound handoff must be checked again on hardware. See CURRENT_ENVELOPES.md.


## Shared620-ohm conversion / ordinary-current taper update (2026-11-30)

Source `e3a0bade62fd9b0105cb824bcc8efa8e6c08f855`. Shared sense conversion now matches fitted620ohm, including
sound's min(saved Raise,Lower,3A) threshold. Accepted waveform/frequency/duty/timing
are unchanged. Recheck physical sound current margin after correction. The new1ms
ordinary-motion overcurrent taper is explicitly excluded from sound: sound faults
still immediately disable excitation; no waveform alteration, new latched-fault
bypass or ADC clipping exception. All37 host suites and actual ARM link pass;
new conversion/stop integration hardware-pending. See SESSION_STATE.md.


##50ms user/runtime stop integration (2026-11-30)

Current source `47862bd19cc8baba0315f6f6de82d7af2ca22b27`. Normal user motion release/touch cancellation and
maximum-runtime stops now taper50ms. Ordinary overcurrent remains1ms; sound faults
and new-touch cancellation during sound remain immediate. Sound retains exclusive
TIM2/ADC ownership, accepted two-polarity waveform/tables and620ohm current scaling.
Idle release polling does not cancel queued/playing notifications. UI stopped
transitions service/wait for audio cleanup and ordinary stop completion before
flash. All39 suites (including real HMI sound routing) and ARM link pass; new50ms
integration needs hardware checks. See SESSION_STATE.md for exact boundaries.
