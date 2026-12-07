# Current session state

## Maintainer release artifacts verified — 2026-12-07

Maintainer CubeIDE Debug build supplied in commit `f756ed2461ecaad3befc10f15a9d8bf2bea9512f`, based on
checkout `1553c5a510cd2d46aa3de5f0f696cbf9c54b8e1e`; runtime source
`8950254a27c6f4a85474ddfe2400be6d19bd1845`. The same commit enables Intel HEX post-build output
without changing compiler/linker optimization flags or runtime source.

Both committed artifacts independently match the maintainer-reported SHA-256
checksums. All Intel HEX record checksums pass; the 63,212 programmed bytes
match the ELF's file-backed load segments byte for byte. Address range
0x08000000–0x0800F6EB, leaving 276 bytes before the reserved settings page
at 0x0800F800. ELF is ARM; file sizes/checksums are in firmware/SHA256SUMS
and source provenance in firmware/SOURCE_COMMIT.txt.

The earlier independent ARM build used 63,296 bytes, with 192 bytes free;
the maintainer image is not binary-identical to that earlier build.
69/69 regression suites and previous bench results are carried forward as
source-level evidence. No tests or builds rerun by the agent; no independent
hardware test of this exact rebuilt image is claimed. Local compiler version
was not separately supplied. Timed mode remains under development.

Artifact checks are complete. Final release review and explicit authorization
to merge to main, select a version/tag and publish remain pending.


## Release review and hardware confirmation — 2026-12-07

This entry supersedes earlier hardware-pending statements for the Motor Test
layout and software height-limit bypass. Executable source remains
`8950254a27c6f4a85474ddfe2400be6d19bd1845`; this is a documentation-only update
on `driver`, based on branch tip `9d9742287e0d910ae8c464567d1d076ce2926d06`.

User hardware validation:
- Approved Motor Test screen layout is displayed as required.
- Both directions remain usable outside configured software height limits in
  Motor Test; normal height limits apply again after leaving that screen.
- Previously reported jog WRONG DIRECTION and NO PROGRESS protections take effect.
  These observations complement the existing host tests; no new timing or
  physical-switch/current fault-injection claims are implied.

USB observation: establishing GUI communication initially needed two or three
attempts while the board displayed Home and was still moving toward a locally
requested preset. Repeating the scenario connected on the first attempt. No
exact error text or reproducible cause was established. User explicitly chose
to leave firmware/GUI unchanged and investigate if it recurs. Preserve the
300 ms command watchdog, existing protections and no automatic movement retries.

User approved the current README on `driver` as-is. No README wording or
executable source changes are made here. Existing 69-suite regression and actual
ARM build results remain applicable: FLASH 63296/63488 bytes (192 free), RAM
25016/32768 bytes (7752 free). Tests/build were not rerun for this notes-only change.

Remaining release actions: obtain the maintainer's final clean-build HEX with
source commit and checksum; verify the packaged image matches the final source;
complete release review, then merge to main and select/publish the version only
when authorized. README approval does not itself authorize a merge or release.
Timed mode retains its under-development designation.

Date: 2026-12-07. Repository: FLRHW/Desk_controller_source. Branch: `driver`
(`main` remains the pre-timing-fix snapshot).
Current firmware source: `8950254a27c6f4a85474ddfe2400be6d19bd1845` (approved Motor Test layout).
Includes the existing USB v1/motion implementation and Desk_controller project rename.
History import: `40b5ac1300f3ec6cf9dca84c49afa268f374bbaa`; a following documentation
commit records the move. `git log -1` gives branch tip. Earlier04d5cab recorded
hardware-confirmed production sounds. The old Touch PR #3 is historical.








## Approved Motor Test layout — 2026-12-07

Implementation8950254a27c6f4a85474ddfe2400be6d19bd1845, firmware driver; the following
documentation commit records delivery. User approved a mockup after clarifying
Values/Text/Highlights roles, then chose the single HEIGHT LIMITS OFF line beside
MOTOR TEST in Values colour. Latest approval explicitly authorizes implementation.

Implemented geometry (320x240,11px glyph width): MOTOR TEST at8,2; HEIGHT LIMITS
OFF at125,2 (17characters ends at312, not the earlier miscounted16characters).
A/B/ENC labels at231 on Count/Current/Height rows28/53/78; readings at275, in
Values. No colon or X4. Left values share x110; PWM OFF0% and all normal PWM
status values start there too. Count/current/height use110px cells, leaving a
column gap before the right labels. Long values show OVERFLOW rather than
painting across that column; START CLIP is the compact current warning. Right
encoder state is IDLE/POS/NEG, or red ERR for a real sensor fault. Labels use
Text; readings and the height-bypass header use Values. No palette is hardcoded.
Motor fault messages retain red full-width status-row display. Timed PWM status
retains EST; raw encoder diagnostics remain independently visible on the right.

Removed the redundant combined A/B/X4 string and PWM/encoder concatenation.
A shared cached-cell update loop erases only each cell's tail; it cannot clear
header/right labels. Actual touch polling remains between each dynamic cell so
slow display operations do not blindly renew a held movement command. Back,
Lower-left/Raise-right hit areas, persistence, diagnostic bypass policy, physical
switches, current/ADC protection, encoder tracking, USB, IWDG and settings layout
are unchanged. The prior diagnostic software-height fix remains present.

Fresh69/69 host regression suites PASS. New real-HMI rendering suite verifies
both themes with distinct role colours, both A/B bits changing, encoder states,
header/label/value coordinates, redraw isolation, screen fit and controls. Updated
existing layout assertions reflect the intentional x58->x110 PWM move and separate
ENC value. Existing slow-LCD, fault/reset, software-overtravel, taper and USB suites
pass. Actual Arm GNU14.3.1 -Os/LTO build PASS: FLASH63296/63488B,192free;
RAM25016/32768B,7752free including linker reservation. Compared with prior Motor
Test fix:188B flash saved, no static RAM increase. Local hmi_main compiler stack
estimate848B includes inlined code; it is not a measured maximum whole call stack.
Target fingerprints and candidate checksums reflect this build.

New layout is NOT hardware-validated yet. Prior jog-fault/diagnostic encoder-bypass
hardware passes remain valid; configured-height bypass still awaits its requested
retest. Next: pull, Refresh/Clean/Build/flash; check actual A/B bit values/colours,
ENC state and PWM alignment, header readability during updates, both controls
outside configured bounds and restored Home protection on Back. Restore correct
wiring/directions and actual height after fault-injection tests. Rebuild intended
release HEX from this source; do not reuse an older candidate. No main merge,
version tag or release publication. Earlier dated sections are delivery history.

## Motor Test software-boundary and indicator fix — 2026-12-07

Implementation d12755cb481c4bef40a0f8351431e42d69300524; the following documentation
commit records delivery on driver. User hardware report: diagnostic direction and
no-progress bypass both work. Two defects were then found: software height limits
still blocked one jog after reversed encoder counts crossed a configured boundary;
and only EN remained of ENC CHECK OFF at the top, overlapping A/B/X4 status.
The latter was exactly the input redraw clearing x187..308 on the same top row.

Implemented: Motor Test bypasses the HMI's software-height start rejection and
controller software bounds/approach deceleration for diagnostic manual jogging.
Its release/current tapers also ignore those software bounds, so the ordinary50ms
release is not truncated merely because diagnostic counts crossed Min/Max. The
physical limit switches, current/clipping, reference health/epoch checks, command/
foreground/USB leases, reversal guard, emergency and fault latch remain active.
Normal Home/USB jogs and presets retain configured height bounds. Motor Test Back
stops drive and disables its nonpersistent mode; configuration/init clear it too.
The HMI passes an explicit diagnostic flag to its preparation helper rather than
adding a second global mode that could leak into Home. Dirty-height preparation,
checkpoint format and existing teaching/timed behaviour are unchanged.

Indicator is now ENC/HEIGHT OFF at x130,y205 beside Back, in Highlights colour.
It indicates encoder direction/progress and software-height bypass, not disabled
physical switches/current protection. Its23px text row fits the footer and cannot
be erased by the top A/B input refresh or count/current/height/status redraws.

68/68 host suites PASS. Extended real-HMI regression reproduces Min74/Max84,
reversed feedback, a Raise jog below Min and a subsequent Lower jog. Controller
cases cover both bounds, diagnostic approach-floor behaviour, restored normal
bounds on exit, and retained other guards. The real timer backend proves a50ms
release completes despite diagnostic overtravel. Text renderer checks exact footer
coordinates and screen fit. The actual Arm GNU14.3.1 -Os/LTO build passes:
FLASH63484/63488B (4free), RAM25016/32768B (7752free). Delta:+92FLASH/no RAM.
Initial implementation overflowed12B; passing a scoped HMI argument instead of
storing a duplicate global mode recovered16B without removing protections. The
wrong-distance threshold now uses its mathematically equivalent32-bit calculation
(scale is uint32 and the divided result fits); regression thresholds unchanged.

New boundary/indicator fixes are NOT hardware-validated yet. Prior Home jog
WRONG DIRECTION/NO PROGRESS and Motor Test encoder-bypass passes remain valid;
do not describe the diagnostic software-height bypass as healthy before retest.
Next: pull driver, clean/build/flash; verify both jog buttons work below Min/above
Max with reversed feedback, footer indicator remains intact, physical switches
still block travel toward the engaged stop, release stops normally, and exiting
restores Home guards. Keep physical-end clearance and restore correct wiring,
directions and actual height after testing. Rebuild any intended release HEX from
this source after testing; only4bytes headroom means toolchain differences can
make a local build overflow. No main merge, tag or release publication occurred.
Older dated sections below are delivery history; this section is current.

## Jog fault hardware confirmation — 2026-12-07

Following the e6e42174 implementation (delivery bef5fcb), user confirms that both
WRONG DIRECTION and NO PROGRESS now take effect on manual jogs. Record both jog
fault detections as user hardware PASS. This report does not specify separate
Home/USB input cases, both directions, measured trip timing, a complete reset
sequence or Motor Test exemption/exit checks; do not infer that whole matrix.

Next bench action: verify Motor Test permits inspecting wrong-sign/missing-count
feedback, and Back restores the Home jog guards. Restore correct wiring, direction
settings and actual height reference afterwards. Motor Test exemption/exit remains
host-tested and hardware-pending. Prior preset wrong-sign/missing-channel hardware
passes remain valid. No new firmware, build or regression rerun is required for
this documentation update; runtime remains e6e42174 with68 passing host suites and
the recorded ARM build (FLASH63392/63488B,96free; RAM25016/32768B). README review,
maintainer-built HEX and release publication remain separate pending work.
This result supersedes the earlier blanket statement that jog faults were
hardware-pending; older dated sections remain delivery history.

## Home/USB jog encoder supervision and documentation review — 2026-12-07

Implementation: `e6e42174eaf8e4b5351c6f722421ef705b83202c`, firmware driver; the
following documentation commit records delivery. New production behaviour is
implemented, host-tested and ARM-built, not yet hardware-validated. Main and draft
PR publication state remain unchanged: README review is required before release.

Encoder-mode manual jogs now share preset wrong-direction and no-progress checks.
At actual direction preparation, a jog captures the encoder count/epoch and
progress time. Repeated held/USB renewals do not reset that baseline. Backward
movement beyond max(floor(scale/1000),4 decoded counts), i.e. approximately0.1cm,
latches WRONG DIRECTION, stops drive immediately and invalidates height. No new
best count for1000ms after the configured ramp/setup allowance latches NO PROGRESS.
A changed encoder epoch/health faults even on an unreferenced jog. Existing Home
fault/reset UI and USB fault status are reused; healthy3-second reset never resumes
a command. Proportional run-time budgeting remains preset-only;300ms USB and50ms
foreground leases, current envelopes/tapers, switch/height bounds, IWDG, sound
and NVM layout are unchanged.

Diagnostics -> Motor Test enables a stopped-only, nonpersistent bypass of manual
encoder direction/progress inference and displays ENC CHECK OFF. Back stops drive
and disables it; configuration/init clear it too. The bypass does not disable
current/clipping, switches, reference health, leases, reversal or emergency stops,
and never suppresses preset direction/progress checks. Teaching remains on its
existing commissioning path; timed estimates cannot prove encoder progress.

New user hardware evidence on the preceding implementation: removing ENCB before
a preset or during travel causes NO PROGRESS and stops movement; same behaviour
reported for ENCA. Manual jogs previously continued with either removed. Record
both preset missing-channel cases as user PASS, alongside the earlier wrong
encoder/motor configuration preset passes. This does not hardware-validate the
new jog extension or all wiring faults. Record test results rather than continuing
to label all encoder fault injection deferred.

Fresh68/68 host suites PASS, including both jog signs, referenced/unreferenced
operation, best-count and minimum thresholds, ramp allowance, epoch/reset/latch,
Motor Test exit/config isolation, retained protection, actual Home fault/reset and
actual USB JOG sign/progress faults. Full Arm GNU14.3.1 -Os/LTO build PASS:
FLASH63392/63488B,96free; RAM25016/32768B,7752free including heap/stack reservation.
Delta from prior62932/25008: +460FLASH/+8RAM. Fingerprints match committed source.
The very small flash margin must be respected for the maintainer's clean CubeIDE
build. ARM_BUILD_REPORT.json and RELEASE_CANDIDATE.json reflect this image.

Public docs now read as the intended released-main content: remove preparation,
history/migration/downgrade and candidate bookkeeping from README/release notes.
Offer a prebuilt HEX and compatible programming tools rather than ST-LINK only.
The isolated-build script is present and actually exercised for target builds;
foreign verified HEX files are usable, whereas stale generated object/build trees
should not be copied over a local build. Architecture defines Home, separates
software responsibility from hardware, adds display output and height calculation,
and simplifies USB buffer/testing explanations. Implemented features only; no
future hardware-gate proposal. SVG PWM/current-envelope examples are illustrative,
not measured motor trajectories, and regenerate with the documentation-only
matplotlib script. Firmware has no plotting dependency.

Maintainer requested instructions to build and commit their own HEX on driver.
firmware/README.md documents that artifact location; no HEX is added to the repo
by the agent. A locally built candidate exists separately with source/checksums.
Next: pull/clean/build/flash; repeat wrong encoder/motor direction on Home jogs,
remove either channel before/during jog, verify fault/reset and no restart, then
confirm Motor Test allows diagnosis and exiting restores both guards. Restore
correct wiring/directions and actual height before normal use. Maintainer then
builds/commits firmware/Desk_controller.hex plus source/checksum records. Review
the updated README/architecture before any main merge, version tag or publication.
This section supersedes earlier dated status; older delivery notes are history.

## Direction-mismatch hardware tests — 2026-12-07

User deliberately reversed the encoder direction setting: manual Raise physically
raised the desk while the displayed height decreased. Starting a preset then
stopped movement with WRONG DIRECTION and a fault-reset button. User reports
similar behaviour after deliberately choosing the wrong motor direction setting.
Record preset mismatch detection for both configuration errors as user hardware
PASS. Trip latency/distance and subsequent reset/no-restart recovery were not
measured or separately confirmed in this report. Restore correct directions and
the actual height reference before normal operation.

This exposes the existing scope boundary: automatic encoder-based target travel
checks wrong-way displacement; manual jogs do not use that same mismatch guard
and can continue with an inconsistent direction/height indication. User expects
a warning for a manual mismatch, which could indicate configuration or hardware
trouble. Added to the firmware backlog; warn-only versus stop-and-latch policy,
threshold and commissioning/calibration applicability need a separate decision.
No new manual warning/protection or firmware change is implemented here.

Missing-pulse/encoder-disconnection hardware injection remains deferred. Do not
treat wrong-direction passes as validation of encoder-loss detection, every
manual protection path or the entire fault matrix. This documentation-only update
retains runtime88d8eb76, the66-suite/ARM build evidence and unchanged GUI runtime.
No tests/build rerun, merge, tag or release publication for these observations.
This dated result supersedes earlier statements that wrong-direction hardware
testing was deferred; older dated sections remain delivery history.

## Release preparation — README review pending (2026-12-06)

Prepared on driver from535d4dbbb1a49d5f3a6c78d636a221ad2e48de30. Runtime source
remains88d8eb763006fa97a0fd675f3b7965b5f457e15f; only release documentation changes.
Main remains181d4f403fd71975c9cec7376b1fce059a8546e3, a direct ancestor (no divergent
main commits at preflight). No merge, version tag or published release is authorized
by this preparation. User specifically requests README review before publication.

FIRMWARE_ARCHITECTURE.md adds a current-source high-level guide with GitHub Mermaid
diagrams and source links; README links it. It describes foreground/interrupt
boundaries, timing/ownership, motion and stop policy, position/timed calibration,
ADC tagging, flash dirty markers/journal limits, USB sessions and IWDG.
README now describes operation, first setup, build/flash, USB Home semantics,
settings and current boundaries. RELEASE_NOTES.md is an unversioned first-release
summary; RELEASE_CANDIDATE.json records source provenance,66 suite names and
checksums for the freshly built ELF/HEX/BIN/map. ARM_BUILD_REPORT.json is unchanged
because a full build rerun matches its compiler, memory figures and fingerprints.

Fresh validation:66/66 firmware host suites PASS; actual Arm GNU14.3.1 -Os with
single-partition LTO PASS, FLASH62932/63488B (556free), RAM25008/32768B (7760free,
including heap/stack reservation). Host tests took26.92s; no CI or hardware run by
the agent. Earlier user hardware evidence is preserved in RELEASE_VALIDATION.md.
GUI runtime3b19f732 is unchanged (compatible checkouta6561e0d); prior16-test result
is historical, not rerun for firmware-only release preparation.

Timed mode remains under development; encoder-loss/wrong-direction hardware tests
are user-deferred with protections retained. Single-page flash rollover remains
non-atomic. Setup-specific40/50% audio PSU trips remain bench history, not release
limitations. Hardware-only end-switch gating is a future design discussion, not
part of this board/firmware or an implemented safety claim.

Next: user reviews README; revise as requested, then merge only on instruction.
Choose a release version and verify the final main revision before tagging and
publishing matching assets. Do not silently promote unrun matrix rows to PASS.
Earlier dated sections below are delivery history; this section supersedes their
pending-release/build status where it differs.

## Latest bench results — 2026-12-06

User reports the following on the current delivered firmware (implementation
`88d8eb76`) and GUI; no new executable was produced for this documentation update.

| Check | Hardware observation |
| --- | --- |
| Maximum run time | Reducing the configured maximum causes a run-time fault. Fault occurrence is confirmed; this report does not measure the proportional budget or repeat its reset/restart checks. |
| Interrupted power | Reconnecting power does not resume movement; CHECK HEIGHT appears. The warning is expected after an interrupted move because position may be stale. Exact mode-specific reference/consent recovery was not separately reported. |
| Screensaver colour | Screensaver uses the intended Values colour. |
| GUI and screensaver | GUI interrupts/wakes the active screensaver. Closing the GUI and measuring the subsequent saver timeout was not separately reported. |

Previously reported current-envelope and taper checks remain hardware-passed.
Encoder-loss/wrong-direction hardware tests remain explicitly deferred before
the first release; their protections stay enabled. Timed mode remains under
development. These results do not establish a complete fault matrix.
Sound/PSU observations below are specific bench history, not release limitations.

Next work is release preparation: identify exact firmware/GUI revisions, retain
build/test and memory records, document known limitations and provide programming/
installation instructions. No version tag or published release is created here.
Source and protections are unchanged. Existing66-suite firmware/ARM and16-test
GUI results are carried forward; no tests/build were rerun for these notes.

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
reported trial. The user subsequently reports that40% can also trip the PSU. Record30% as a five-repetition bench PASS for the user's tested
setup/melody, not universal/load/PSU validation or proof that all duties below50
will succeed. Other melodies/conditions were not specified for those repetitions.
These PSU trips are specific to the user's motor/driver/supply combination.
Per user decision, retain them as engineering bench history, not a general
firmware defect, release limitation or release blocker. The configurable1..50%
range and default4% remain unchanged. No additional immediate test requested.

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

## Reconnect hardware PASS / next firmware UI request — 2026-12-06

User confirms the updated GUI behavior: movement stops on unplug; status and
controls return automatically after reconnect; movement stays stopped until a
fresh command. Record user-reported hardware PASS for that reconnect scenario
following GUI main513b15f (implementation3b19f732). Exact reconnect/stop latency
was not measured. Missing-keepalive-only expiry and suspend remain separate tests.
User additionally confirms GUI close stops movement and reopening does not restart
it: user-reported U3 close/reopen hardware PASS. No stop latency was measured. Existing16 offline GUI tests are unchanged, not rerun.

New request is queued for the next firmware build: screensaver drawing should
use the configured Values colour, rather than the Boxes colour the user believes
it currently uses. Firmware backlog UI-39 is authoritative. Verify current
mapping when implementing; do not change firmware in this docs-only delivery.
Keep screensaver selection, timing, wake behavior and theme handling intact.

User confirms physical touch stops the GUI-launched preset, including a held
physical Raise/Lower contact: motion stays stopped throughout that contact.
Releasing and pressing again permits local movement. Record U5 touch stop,
contact consumption and fresh-press local takeover as user-reported hardware
PASS; no stop latency measured. This does not establish all USB/protection cases.
User confirms the requested board-menu availability test: GUI movement controls
become unavailable in the board menu and return after exiting to Home. Record
U6 menu gating/restoration as user-reported hardware PASS. Exact pages were not
specified; diagnostic motor-test and watchdog-recovery acquisition gates remain
separate pending checks. No calibration change was requested.
User confirms preset movement continues while the GUI is minimised: U3
minimised-preset hardware PASS. The held-mouse manual-jog minimise test cannot
be performed with the user's normal mouse interaction, so it is not exercised,
not failed and not claimed passed. Manual release/focus-loss hardware PASS and
offline hide-event stop coverage remain separate evidence; no further awkward
minimise test is required now.

User confirms a GUI-launched preset arrival plays its melody once: Target
notification/cleanup hardware PASS. User also confirms pressing GUI Lower at
minimum height plays a sound: prohibited-action audibility hardware PASS.
The latter brief report does not separately establish exact repeat count,
sound-OFF behavior, Raise at Max or explicit Stop during the melody.
No current-limit, duty, notification or other runtime changes are made.

User confirms movement stops when a limit switch is reached and movement away
is allowed: user-reported hardware PASS for basic P1 stop/retreat behavior.
Exact switch/direction coverage and stop timing were not specified. This does
not establish the full switch matrix (mapping/polarity, preset/calibration,
contact bounce and held-command latch behavior).

User confirms the held-command switch-release test: motor stays stopped until
the movement button is released and pressed again. Record P1 held-command latch
behavior as user-reported hardware PASS. No switch-release timing/bounce waveform
was measured; do not claim the full polarity/mapping/preset/calibration matrix.

User confirms GUI fault-reset behavior: release before3seconds leaves the
fault latched; full3-second hold clears a healthy fault without movement
restarting. Record GUI reset hold/cancellation/no-restart as user-reported
hardware PASS. Fault type and unhealthy-sensor refusal cases were not supplied;
do not claim the entire reset matrix. Local reset's earlier report remains
separate.

User confirms saved height returns without movement after the requested clean
stopped power cycle: clean stopped-height persistence user-reported hardware
PASS. This does not test dirty interrupted-movement recovery, journal rollover
interruption, or watchdog-specific clean checkpoint acknowledgement (W6).

GUI keepalive-loss test: requested SIGSTOP during a preset while retaining
USB/board power, then SIGCONT after1second. User confirms desk stops while GUI
execution/keepalives pause, stays stopped after SIGCONT, status/controls recover
and a fresh command works. Record user-reported hardware PASS for keepalive-loss
stop, stale-session no-resume, GUI recovery and fresh-command operation.
Exact stop latency and300ms lease/50ms taper timings were not measured; host
suspend remains separate. No automatic movement retry is introduced.

The principal GUI control/recovery checks in this bench sequence now pass for
the reported cases. No additional immediate test is requested. Broader pending
release items retain their individual status in firmware RELEASE_VALIDATION.md;
this is not a blanket full-release or fault-matrix validation. Next firmware
delivery must include queued UI-39 (screensaver uses Values colour). FW-23/24
sound ceiling8A and adjustable duty remain backlog-only.
No firmware or GUI runtime change, build or test-suite rerun is made here.
Docs-only update; no code/build/test rerun for this record.
Firmware runtime remains e029c325; no reflash, code change or new build here.

## USB unplug validation and GUI reconnect fix — 2026-12-06

Hardware report on the preceding GUI: unplugging USB during a GUI-launched
preset stops travel; reconnecting does not resume the old move. The GUI remains
unusable until closed/reopened; user confirms reopening restores status/control.
Record the cable-loss stop/no-resume part of U4 as user PASS. Stop latency and
separate missing-keepalive/suspend cases were not measured/tested by this report.

Root cause: Worker.run exits after a transport exception. Its previous idle
STATUS timeout path made only one reopen attempt; an absent device or a transport
failure during motion ended the worker permanently. Reconnecting the cable could
not restart a finished QThread. Firmware stop/lease behavior needs no change.

GUI implementation: 3b19f732e16f038b3a02916faec858197a263cd8 on main.
After a transport failure, clear live display, pending/held inputs and active
session; attempt STOP on the old transport when an active mode is known, then
close it/DTR. Continue connection attempts every500ms. Rediscover automatic
by-id paths each attempt, refuse ambiguous discovery, or honor explicit --port.
A successful new connection uses a new Controller and STATUS only. Fresh valid
telemetry re-enables appropriate controls; only a fresh user action may ACQUIRE
and start movement. Never replay JOG/PRESET/RESET, old keepalives or pending input.
Close/shutdown also exits while the device is absent. Existing75ms request limit,
95ms polling/10ms spacing, focus/release rules, sounds and firmware300ms lease
are unchanged. Settings/calibration/watchdog-recovery pages still gate controls.

Offline validation:16/16 GUI unittest tests pass. Five new tests execute the
actual extracted Worker methods with real Python threads and substituted signals/
transports: unplug/absent/ambiguous/new-path recovery; lost JOG acknowledgement
with no replay and a fresh press using a new token; startup absence/failed STATUS;
idle STATUS timeout recovery; prompt shutdown while absent. The lost-JOG
reconnect regression fails against the previous Worker and passes with this fix.
Existing PTY tests still exercise the real Linux serial backend/deadlines with
DTR ioctls substituted; these are not physical USB or Qt event-loop validation.
New auto-reconnect behavior is implemented/offline-tested; subsequent user
hardware PASS for automatic status/control recovery and no resumed movement is
recorded in the newer section above. Other reconnect edge cases remain pending. No new dependency. Firmware runtime e029c325 and prior ARM/host build
results are unchanged; no firmware build/regression run is claimed for this GUI
change. No protections, NVM, watchdogs or motion retries changed.

Next: close GUI, pull GUI main and reopen once to load the fix. Leave it open,
repeat a short preset/unplug/replug test. Expect automatic status recovery with
no resumed travel; a fresh command should work. Also check idle unplug/replug
and closing the window while disconnected. No firmware reflash required.

## GUI motion hardware checks — 2026-12-06

User confirms the following on physical hardware with updated IWDG firmware:
- Manual Raise/Lower stops on button release.
- Manual movement stops when the GUI loses window focus.
- M1-M3 preset travel continues when the GUI loses window focus.
- The GUI Stop button works.

Record user-reported hardware PASS for these specific U2/U3 cases. Separate
minimise, GUI-close, arrival/prohibited melody, cable loss, keepalive expiry and
reconnect/no-resume cases are not established by this report. Exact running GUI
commit was not supplied; no GUI code changed during this test sequence. Firmware
runtime remains e029c325 (user updated local checkout to0f5909e and rebuilt).

Next requested bench check: short GUI preset, unplug USB only while retaining
board/motor power, verify stop and no old movement resumption after reconnect.
Keep local touchscreen available for stop. The subsequent U4 cable-loss test
passed for stopping/no resumption; see the newer reconnect section above.

Firmware watchdog evidence, recorded in its RELEASE_VALIDATION.md: user confirmed
halt/reset and recovery notice with freeze0/PR3/RLR1999, Home/menu recovery,
normal menu/screensaver responsiveness without unwanted resets, low PWM/INA/INB/
SEL0 through reset/startup, then normal powered UI/movement. This does not cover
exact expiry timing, separate foreground/IRQ injected stalls or watchdog reset
during powered travel. Earlier purported edc9af4 normal-use evidence was actually
old localcf2c86e; it was superseded by the subsequent updated-firmware tests.
Docs-only update; no code/assets/settings change, new build or test suite run.

## Hardware watchdog halt/reset observed — 2026-12-06

After pulling to local0f5909e (containing production source e029c325), rebuilding
and restarting the debugger, user reports the watchdog message now appears on
the physical display during the instructed halt/resume test. Screenshot shows
freeze-bit expression0, IWDG_PR3 and IWDG_RLR1999; source locations now match
main.c109 and ui_delay at hmi.c94. User had explicitly disabled debugger watchdog
suspension and restarted the session. This supersedes the failed attempts with
old localcf2c86e, which contained no Watchdog_Init call.

Hardware evidence: core-halt watchdog expiry/restart and reset-cause notice are
user-confirmed. The nominal2s timeout has not been measured. Motor power was
instructed disconnected. In the subsequent requested scope check, user confirms
PWM(PA15), INA(PB5), INB(PB4) and SEL0(PA1) remain low through watchdog reset/startup.
No captured waveforms, bandwidth or exact timing were supplied. Motor-powered
recovery and interrupted-motion behavior have not yet been tested. User subsequently confirms Home and menus respond after the recovery step.
USB acquisition refusal and no stale command resumption have offline coverage
but remain separate pending bench checks. W1 is passed for reset/notice only, not the full
motor/USB safety matrix. Foreground-only and IRQ-only injected stalls remain
offline-tested, hardware-pending.

Recovery follow-up: user confirms Home and menu respond after recovery, then
confirms the requested normal-use/screensaver check stays responsive with no
unexpected watchdog notice. This is a user-reported normal-use PASS on the
updated IWDG firmware, superseding the old-checkout observation for that scope.
Exact elapsed time, long calibration waits, flash rollover and maximum
non-cooperative interval were not measured/reported; those W4 portions remain
pending. Pin OFF levels now have the user-reported scope check above.
After the requested exit-debug/normal-power-cycle and short manual/preset checks,
user reports "UI and movements behave normally." Record this as a basic
powered-operation PASS on the updated IWDG firmware; no detailed timing or
broader fault matrix is implied. Watchdog reset during powered movement remains
untested and was not requested.

Next user checks use the desktop GUI: manual release and loss of window focus
must stop a jog; preset travel must continue on loss of focus. Use short moves
within clear travel. User has now reported these U2/U3 cases passing; see the GUI motion hardware checks section above.
Current runtime source/build is unchanged by this docs-only result update;
previous65 host suites and ARM build remain the offline evidence, not rerun.

## Confirmed stale local checkout — 2026-12-06

User terminal output identifies local driver HEAD as cf2c86e ("Record working
USB controls and screensaver wake fix validation"), predating the IWDG source
implementation e029c325. git grep Watchdog_Init -- Core/Src/main.c produces no
match. This confirms the tested local source was not the watchdog implementation;
it explains the absent initialization and invalidates attribution of the earlier
normal-operation report to edc9af4. No watchdog firmware defect is established.
PR0/RLR4095 and no reset are consistent with this old build. Running-binary
identity should still be verified after pulling/rebuilding/flashing.

Local changes listed are build outputs/generated Debug makefiles, language
settings and the debug launch configuration, with untracked build artifacts.
User was instructed to terminate debugging, preserve these using a path-scoped
git stash push -u for Debug, .settings/language.settings.xml and
"Desk_controller Debug.launch", then git pull --ff-only. Keep that stash
unapplied during validation to avoid restoring obsolete build metadata.
Verify main.c now calls Watchdog_Init, refresh the CubeIDE project, Clean/Build,
flash the new ELF, run to Home, verify PR3/RLR1999 and repeat the halt test with
motor power disconnected. Recheck active watchdog-suspension setting after the
launch configuration changes; Disable is appropriate for this halt test.

W1 and watchdog-enabled normal-operation validation remain pending. The prior
responsive/no-reboot observation remains valid only for the old local firmware.
Docs-only update; no production source change or new build/test run.

## Live watchdog register evidence / build identity — 2026-12-06

User confirms watchdog suspension was set to Disable and the debug session
restarted. Paused screenshot shows freeze-bit expression=0, IWDG_PR=0 and
IWDG_RLR=4095 (expressions truncated visually; interpretation assumes they are
the three expressions supplied). Expected initialized values are0,3,1999.
Home resumes normally, no watchdog recovery notice. Running Expressions showing
"Target not available" are debugger read availability, not evidence of an MCU fault.

These observations indicate the expected watchdog configuration was not present
at the paused Home path; they do not demonstrate a working watchdog or establish
why initialization was absent. An older/different executable is strongly
suspected: screenshot maps hmi_main call to main.c107 and ui_delay/HAL_Delay to
hmi.c92; current committed source has hmi_main call at109 and cooperative delay
at94 with Watchdog_Service at93/94. Optimized debug line attribution alone is not
proof, but the register readings corroborate the mismatch.
The current main includes Watchdog_Init at83 before SystemClock_Config; tracked
.cproject has no explicit source exclusion / WATCHDOG_DEBUG_FREEZE occurrence.

Next: verify local branch, git log, main.c Watchdog_Init call, watchdog.c presence
and CubeIDE project location; terminate debugging, refresh project, Clean/Build
and flash that freshly linked ELF. Recheck PR/RLR before repeating halt expiry.
Do not replace source or discard local edits merely to fix a stale binary.

Correction to earlier evidence: normal responsiveness/no reboot remains a
user-reported observation, but edc9af4 running-binary identity and watchdog-enabled
normal-operation validation are unconfirmed pending rebuild/register verification.
W1 and watchdog-specific W4 remain pending; no hardware expiry pass.
Docs-only update, no production source/protection/build change or tests run.

## Watchdog pause/resume follow-up — 2026-12-06

User reports Home responds normally after leaving the core paused and resuming;
no WATCHDOG RESET / CHECK BEFORE MOVING message appears. W1 is still unvalidated:
the previous possibility of a reset caught before UI execution has no supporting
observation after resume. Do not diagnose a firmware failure or a debugger freeze
as confirmed without live register evidence.

Next, motor power disconnected, check the active CubeIDE debugger watchdog setting.
After running to responsive Home and suspending, read DBGMCU_APB1FZR1 bit12
(address0xE0042008, mask0x1000), IWDG_PR (0x40003004, expected3) and IWDG_RLR
(0x40003008, expected1999). Addresses/fields verified against the repository's ST
stm32g431xx.h CMSIS header. A set freeze bit explains paused watchdog operation;
the programmed PR/RLR support initialization but alone do not prove the counter
is running. If the bit is clear, continue investigating live startup/build,
reset flags and debugger behavior before changing production watchdog code.
The tracked launch setting is not proof of the user's active debugger settings.

Docs-only report; normal-operation no-nuisance-reset pass remains valid.
No new firmware build, runtime change or hardware-expiry pass is claimed.

## Watchdog halt check inconclusive — 2026-12-06

After the normal-operation pass on flashed edc9af4, the user reports that
nothing visibly happens after clicking Suspend in CubeIDE. This is an
inconclusive W1 attempt, not a verified watchdog expiry and not proof of an
IWDG failure. Pause duration, actual core location/reset catch and live freeze
register state have not yet been established. A halted display cannot itself
show whether the debugger caught a reset before recovery UI execution.

Source inspection: Watchdog_Init explicitly unfreezes IWDG unless the bench-only
WATCHDOG_DEBUG_FREEZE flag is defined. The tracked Desk_controller Debug.launch
has stlink.watchdog_config="none" and stop-at-main enabled. These tracked settings
do not establish the user's active launch configuration or live register state.

Next check, motor power disconnected: Resume and confirm Home responds, Suspend
for at least five seconds after startup, then Resume again and report whether
WATCHDOG RESET / CHECK BEFORE MOVING appears. If absent, inspect the live IWDG
configuration and DBGMCU freeze state before changing runtime code or claiming
the watchdog is validated. Normal-operation pass remains separate.
Documentation-only update; firmware, protection settings and build are unchanged.

## Reported normal-operation check / sound backlog — 2026-12-06

User confirms firmware **edc9af4** is flashed and running, with responsive
operation throughout and no reboot or WATCHDOG RESET notice during the requested
normal-operation exercise. Record this as a **user-reported hardware pass for
normal operation without nuisance watchdog resets**. It does not validate forced
watchdog expiry, reset/pin timing, flash rollover or the remaining protection/USB
fault matrix. Those checks remain pending in RELEASE_VALIDATION.md. Runtime
firmware remains e029c325fb0689816d43ddec0a6dbe0e231c9b6a.

Two new requests are backlog-only:
- FW-23: increase the selectable sound-current ceiling maximum from3A to8A,
  matching the motor's configurable maximum. Keep the sound ceiling independent;
  no limit/default/protection changes are made now.
- FW-24: user-adjustable sound loudness through PWM duty cycle. Range/step,
  global versus per-event controls and menu placement remain to be agreed.
  Existing accepted4% Invalid/Fault and10% Saved/Target parameters remain current;
  new duty choices will need hardware validation.

No firmware or GUI code, assets, NVM format, limits or duty cycles changed in
this documentation delivery. No new build/regression run was needed. Next:
deliberate IWDG reset with motor power disconnected, then record W1 separately;
motor-protection and USB/GUI bench checks follow the prepared checklist.

## IWDG and first-release validation — 2026-12-06

Firmware implementation `e029c325fb0689816d43ddec0a6dbe0e231c9b6a`; GUI timed-development label
`75af42cd6c596bf8727e67c3f05e52f3117e5d7e`. Following documentation commits record this delivery.
**Implemented /65 firmware offline suites and11 GUI tests pass / actual ARM14
build passes. IWDG reset/pin timing and the new labels are NOT hardware-validated.**
Firmware driver advances; main remains historical. No board was programmed by
the agent. The separate hardware-validation tests require user bench observations.

### Implemented and accepted decisions

- New independent hardware watchdog starts in main USER CODE after HAL_Init and
  before clock/peripheral waits, after preloading motor PWM/SEL0/INA/INB OFF and
  making them outputs. Software-started CMSIS/LL implementation, no additional
  HAL module or generated initializer. Existing IOC mapping/LSI nominal value
  unchanged. Preserve watchdog.c and USER CODE hooks on regeneration.
- Prescaler32/reload1999/window disabled: nominal2s, about1.882–2.170s using the
  datasheet LSI range. Starting before the register-update wait also covers an
  initialization hang; that pre-configuration deadline can differ. Default Debug
  builds keep IWDG running during core halt. WATCHDOG_DEBUG_FREEZE is opt-in bench
  only. No ISR ever refreshes IWDG.
- Completed motor+encoder SysTick progress is counted. The foreground ui_delay
  reloads only after observing new completed safety progress. Either foreground
  stall OR missing safety ticks causes expiry. Menus/calibration/saver user waits
  continue normal cooperative servicing. The50ms motor and300ms USB leases and
  every motion/current/switch/audio/reference guard are unchanged.
- RCC IWDG reset cause is captured before clearing flags and retained for the boot.
  WATCHDOG RESET / CHECK BEFORE MOVING requires local acknowledgement before Home
  and USB acquisition. Reset never resumes an old motor/sound/USB command. Clean
  checkpoint restore and dirty-position handling remain unchanged; timed stale
  estimate still requires its existing explicit consent.
- User accepts height re-reference/recalibration after power loss during movement.
  No NVM layout/page change. This is not a claim of atomic single-page rollover:
  interruption of its erase can also lose settings/calibration. That limitation
  remains documented; no unrequested two-page redesign was made.
- Timed mode is low priority/under development for the first release: MODE shows
  TIMED (DEV), GUI shows Timed / estimated (under development). Existing guided
  profile calibration/lockout/protections stay. Future user-approved automatic
  traversal to physical Min/Max switches is FW-22 backlog, not implemented. It
  must not happen autonomously after power-up/fault/watchdog reset.
- Priorities4 (motor protections) and6 (USB/GUI) are accepted for bench validation.
  RELEASE_VALIDATION.md contains W/P/U IDs, expected observations and pending
  result fields. Basic historical successes are distinguished from untested
  combinations. Priority3 means bounded SPI/ADC/clock waits; that separate audit
  remains planned. IWDG provides recovery but does not replace those checks.

### Evidence and resource limits

New actual-module register/timer-model tests cover early OFF order, watchdog keys,
reset cause, clock-range timing, no ISR feed, both progress-stall modes, bounded
pauses and a stuck startup-update wait. Actual HMI/NVM/controller test covers long
local acknowledgement waits with foreground service, STATUS but refused ACQUIRE,
clean checkpoint restore and dirty/unreferenced position with no motion or extra
NVM writes. Existing65-suite motor/USB/touch/saver/calibration/audio tests all pass.
GUI11/11 tests pass; its actual render-method test includes the development label.
These models are not physical IWDG, GPIO reset or USB latency measurements.

Actual upstream ARM GNU14.3.1, -Os/single-partition LTO: FLASH62848/63488B,
**640B free**; linker RAM25008/32768B,7760B free. text62344/data504/bss24504.
Versus previous ARM image: +316 FLASH/+8 RAM. ARM_BUILD_REPORT.json fingerprints
all built C/assembly sources. Reserved2KB calibration region unchanged; GCC13 was
not rebuilt. Margin is still compiler-sensitive; no modes/protections were removed.

Read [WATCHDOG.md](WATCHDOG.md) and [RELEASE_VALIDATION.md](RELEASE_VALIDATION.md).
Next: pull driver in SW_repo, Clean/Build/flash and run normally; first check OFF
pins/reset with motor power disconnected, then ordinary menus/calibration/saver
waits without nuisance reset. Report those observations before controlled motion/
fault/USB tests. Pull GUI main for its timed-development label. Normal Debug core
halt now allows watchdog expiry; no blind main/ISR refresh or motor retry should
be added to make a failing test pass. Older dated sections below are history.

## GUI notification cancellation fix — 2026-12-04

GUI implementation `ea719bcd5378b8ee0c2fe829c6abd49e928f3631`; firmware regression source
`640b08c023346b5b0c11a0ad41e6044c15590afa`. Firmware runtime remains e9057a15849e2a8d623f946015695bceb4751ff4.
The following documentation commits record this delivery. **Implemented/offline-
tested; new GUI notification behavior not yet hardware-validated.**

User reports no target melody after GUI M1 arrival, and no Invalid melody when
GUI Lower is pressed at Min. Traced both to automatic GUI STOP: Controller.tick
sent it as soon as motor state became Stopped; Controller.start sent it immediately
after RANGE/NOT_READY rejection. Firmware Motor_UserStop deliberately cancels
queued/active sounds. The250ms audio guard explains why nothing was heard.
Firmware already sets reply flag bit7 for pending OR active sound, before it
acknowledges these events; no new protocol, notification or firmware fix is needed.

GUI now keeps preset ownership/keepalives until motor is Stopped AND sound-busy
clears, then performs normal STOP cleanup. A rejected RANGE/NOT_READY movement
with a stopped, fault-free, same-session sound-busy reply enters a notification-
only wait: only keepalives, never movement retries. After that confirmed rejection,
the worker clears its held-jog marker so release/focus loss doesn't cancel the
Invalid sound. A STOP already queued while delivery was uncertain is preserved.
Explicit STOP, shutdown, transport failure, physical touch and firmware protections
still cancel; accepted manual movement still stops on release/focus loss. A muted/
suppressed sound takes the immediate cleanup path. Presets still continue when
minimised/inactive.95ms cadence/75ms deadline/10ms spacing and300ms lease unchanged.

GUI8/8 tests pass, including failing-before/fixed-after completion and rejection
cases, worker held-state/queued STOP, focus, transport and no-retry behavior.
New test_usb_sound.py executes real firmware USB/motion/audio scheduling: old GUI
STOP reproduces both missing melodies before any note; waiting on actual reply
bit7 completes Target3 notes and Invalid2 notes exactly once. Explicit STOP during
a playing note still cancels; muted rejection is immediate. That suite plus the
existing USB remote, motor sound and sound HMI suites pass. No Qt event-loop or
hardware audio test executed by the agent. Firmware runtime/ARM build inputs are
unchanged, so prior62-suite/ARM14 evidence is carried forward, not claimed as a
fresh full63-suite run or rebuild. Prior ARM FLASH62532/63488B, RAM25000/32768B.

Next: pull GUI main and restart it; **no firmware reflash is needed for this fix**
when running e9057a1/cf2c86e. Verify M1 arrival and Lower at Min/ Raise at Max each
play once (sound ON), and explicit STOP still cancels. Saver wake hardware status
remains unconfirmed. Older dated sections below retain their original evidence.

## USB screensaver availability — 2026-12-04

USB identity checked on request: firmware already advertises manufacturer
FLRHW / product Desk Controller (USB_Device/App/usbd_desc.c). No VID/PID or serial
change is made. Reconnect after flashing to refresh host descriptors; a generic
STM32 database label is not proof that the USB product string is wrong.

Implemented firmware source `e9057a15849e2a8d623f946015695bceb4751ff4`; following documentation commit
records this delivery. User now reports **GUI Raise, Lower and M buttons work** on
the preceding USB timing fix. Do not infer focus-loss/unplug/fault safety or timed
accuracy validation from that report. New finding: once the physical screensaver
starts, the GUI is connected but movement buttons are disabled.

Cause: the saver waits only for physical touch, while USB STATUS correctly marks
Home unavailable. The GUI obeys that flag; reconnecting alone could not wake it.
Implemented policy: an open CDC/DTR connection wakes the physical display and
keeps it awake, even without an acquired motion session. Closing the GUI/DTR lets
the configured inactivity period run again; saver settings are unchanged. This
applies to idle display sleep in menus too, but remote movement is still rejected
in settings, calibration, diagnostics, startup and during Home restoration.
DTR presence is **not** ownership, authorization or a keepalive. All300ms session,
independent motor lease, fault, current, switch, height and persistence gates stay.

Home and saver clears now use8-row bands with foreground USB polling between
bands; Home also polls between control groups. This avoids the old >131ms single
clear during wake. The Home-available bit returns only after restoration; GUI
runtime already re-enables the controls from that status, so no protocol/opcode,
GUI runtime,75ms timeout,95ms cadence or10ms guard change was required.

Offline: all62 firmware suites pass (full run61/62, then the one failed test's
legacy full-screen-draw observer was updated to observe bands; its rerun passes).
New real HMI/controller/NVM timing test opens DTR DURING the saver clear, sends
STATUS until Home is ready, then ACQUIRE/JOG/STOP, remains connected idle beyond
the saver timeout, closes DTR and verifies the saver resumes after a fresh timeout.
Synthetic LCD wire-time/TX model gives maximum STATUS latency8ms; this is not a
hardware measurement or general latency bound. Existing local-touch saver, fault
Reset, modal rejection, ownership/watchdog and motion regressions pass. GUI5/5
checks pass, including actual extracted render method disabling/re-enabling all
movement buttons from Home availability. Qt rendering/event delivery and USB
hardware were not executed by the agent.

Actual ARM GNU14.3.1 -Os/single-partition LTO: FLASH62532/63488 (956 free),
RAM25000/32768 (7768 free); text62028/data504/bss24496. Delta +68 FLASH, no RAM
growth. ARM_BUILD_REPORT.json fingerprints this source. GCC13 not rebuilt.
**This new wake/keep-awake policy is implemented/offline-tested/ARM-built, not yet
hardware-validated.** Next: flash driver, open GUI while saver is already active,
confirm wake and controls, leave connected idle past timeout, then close GUI and
confirm saver resumes. Verify physical touch wake without GUI still works and
modal pages still block remote movement. Previous slow-flash latency limitation
and no automatic movement retry remain unchanged.

## USB foreground timing fix — 2026-12-04

Implemented source `d3d917986be46eecf4d256418b36599ea2bb9fa7`; the following documentation commit
records this delivery. **61/61 offline firmware suites and actual ARM14 build pass;
new USB motion timing fix is NOT yet hardware-validated.** GUI main test revision
`120b14fd0a2df3bd6f5a4cfb66898186a60d8f9d` passes four offline tests; GUI runtime
remains30338ff. Firmware `driver` advances; `main` remains the earlier snapshot.

- Hardware confirmed: enumeration/permissions, detection,600 STATUS polls at95ms,
  earlier20 polls0.55–2.91ms (mean2.09ms), and telemetry during physical touch use.
  GUI JOG still failed75ms after ACQUIRE with no motor movement before this fix;
  occasional idle STATUS timeouts recover. These are user results on prior code.
- Reproduced cause: ACQUIRE ACK precedes a blocking Home repaint (>131ms pixel
  transfer alone). IRQ queues JOG10ms later but foreground cannot acknowledge it
  within75ms; PWM stays OFF. Replace acquire/release full repaint with small
  status patches and poll between them. Retire a completed CDC reply at poll entry
  so a queued command does not need another poll. Buffer still waits for the ZLP.
- Actual ST CDC class tests confirm data + ZLP completion and OUT rearm; no CDC
  class/wrapper changes needed. Prior instant-LCD/flash and fake TX-completion
  mocks hid the scheduling defect. New real HMI/NVM/controller timing tests give
  JOG14ms with injected3ms programming,54ms with extra40ms erase. These are
  synthetic timing scenarios, not measured board bounds or flash/IRQ-stall models.
- Dirty-height preparation still precedes drive and ACK. The synchronous21-word
  journal write/page rollover can independently exceed75ms on slow/error paths
  (HAL timeout1000ms); there is no unconditional75ms firmware response guarantee.
  Tests prove STOP/disconnect during80ms preparation and300ms preparation expiry
  prevent a late start. No early movement ACK, persistence bypass or retry added.
-300ms USB watchdog, independent motor lease, all protections and GUI75ms/95ms/
  10ms timings unchanged. GUI scope is Home only. Raise/Lower stay on the right;
  release/focus loss/minimise cancels held jog/reset, while preset keepalives
  continue when inactive/minimised. Qt handlers are tested without Qt rendering.
- ARM GNU14.3.1 -Os/single-partition LTO: FLASH62464/63488 (1024 free), RAM25000/
  32768 (7768 free), text61960/data504/bss24496.156B less flash than prior delivery;
  no RAM growth. ARM_BUILD_REPORT.json fingerprints this source. The older GCC13
  report remains explicitly historical; GCC13 was not rebuilt for this fix.

Details, timing limitations and bench plan: [USB_TIMING_INVESTIGATION.md](USB_TIMING_INVESTIGATION.md).
Next: pull `driver` in SW_repo, Clean/Build/flash. Repeat STATUS then controlled
GUI jog/release/focus, presets/minimise, local touch, STOP, unplug/watchdog, fault/
reset and stopped persistence; repeat starts across NVM rollover. Do not claim
hardware success until these checks are reported. If timeout persists, capture
opcode/sequence/latency and flashed commit; never automatically retry movement.
Earlier dated sections below are historical evidence, not current test status.

## Latest firmware update: GCC 14 flash fit — 2026-12-04

Implementation source `b10b922ff5890147cfdd821cd00accf3c5966bf5`; the following documentation commit records it.
**Implemented / all 59 offline suites pass / actual ARM builds pass with GCC 14.3.1
and 13.2.1; new font startup has not yet been hardware-validated.** Both motion
modes, all UI glyphs, USB and every existing protection remain included.

### Report and cause

The user imported Desk_controller in CubeIDE 2.2.0 and built at the new SW_repo
path. Compilation/renamed link targets were recognized, but ST's bundled GCC14.3.1
failed with FLASH overflow2168B. The prior verified GCC13.2.1 image had only84B
free. Upstream Arm GNU14.3.1 reproduced overflow2252B (65740B required); the84B
vendor/build-order difference means the upstream build is not an exact copy of the
user's ST distribution. The .su/.cyclo peer-target notices are not the link failure.
Compiler-flag trials did not provide a reliable fit and were not retained.

### Implemented lossless storage change

The original95 printable-ASCII glyphs contain2185 uint16 rows (4370B in flash).
There are only88 distinct row values. The new representation stores a176B row
dictionary and971B run-length/index stream, expanded into the same4370B matrix
by Font_Init at the start of ILI9341_Init. Motor outputs are stopped at this
initialization point. Glyph lookup pointers and rows stay stable afterwards;
Font_Glyph still maps unsupported byte values to '?'. The array is now RAM-backed
and treated as read-only after initialization. Do not draw text before Font_Init;
normal display initialization calls it. No runtime decompression during drawing,
heap allocation, per-glyph cache invalidation or ISR font access was introduced.

Editable source bitmaps are in assets/font11x23.json. Run
`python3 scripts/generate_font.py` after an intentional font change; --check verifies
reproducibility. Core/Src/fonts.c is generated. The original row digest is preserved
in the regression test; changing any pixel requires an explicit new expectation.
No glyph, character, UI option, USB path, encoder/timed logic or NVM migration was
removed. Motion/current/sound/switch code and compiler flags are unchanged.

### Evidence and resources

Tests decode and compare every one of the2185 rows against the original bitmap
digest, check all256 byte lookup inputs, stable pointers, repeated initialization
and host undefined/bounds sanitizers. Existing real polling/DMA/scaled display
transfer tests pass, as do the entire59-suite motor/USB/NVM/UI regressions.

| Toolchain | FLASH used /63488B | FLASH free | Linker RAM used /32768B | RAM free |
| --- | --- | --- | --- | --- |
| Arm GNU14.3.1 |62620B |868B |25000B |7768B |
| Arm GNU13.2.1 |60288B |3200B |25000B |7768B |

GCC14 net FLASH saving3120B versus the reproduced unchanged source; GCC13 saving
3116B versus its63404B prior build. The glyph matrix adds4370B of static RAM;
net linker RAM growth is4368B because of alignment. RAM bss includes the existing
heap/stack reservation; free region space is not a proof of worst-case stack use.
The62KB firmware /2KB persistent-page split is unchanged. Main build report now
records GCC14; ARM_BUILD_REPORT_gcc13.json records the second verified toolchain.

This fixes the reproduced GCC14 build without splitting encoder/timed variants.
Variants remain a possible future size measure, not an implemented requirement.
No board was programmed by the agent. Next: pull, Clean/Build with the user's ST
GCC14 toolchain, flash, confirm text remains visually unchanged and exercise the
existing controls/USB. That ST build and hardware confirmation are still pending;
do not promote offline glyph identity or the prior hardware tests into validation
of this new image. Handover/build fingerprints correspond to committed source.

## Latest project/build update — 2026-12-04

Project/build metadata source: `30b51c695cea13e49ec4a3ee0450508d5d3847c2`. Runtime firmware remains the
USB v1 implementation d043384; no Core/USB/driver source or NVM layout changed.
The active CubeIDE/CubeMX project is now **Desk_controller** (folder SW_repo is fine),
with **Desk_controller.ioc**, Debug/Desk_controller.elf/map/list and one shared
**Desk_controller Debug.launch**. Import the root directory, not the IOC file.

Updated .project, both Debug/Release .cproject builder/refresh/C-language project
references (including leftover StrobeHMI references), IOC project/file metadata,
generated Debug make targets, reproducible ARM output names and IOC test paths.
The generated linker dependency/-T path is now relative, so a checkout at the
user's new SW_repo path does not require the former Touch folder to exist.
-Os, LTO/single partition, MCU, linker script/NVM reservation and runtime settings
are retained. Only the two ProjectManager project-name/file keys differ in IOC;
all pin, peripheral, clock and timer values were explicitly compared unchanged.

The original **Touch Debug.launch** was obsolete: its load list, project/resource
and executable were StrobeHMI, with a Windows log path. Removed it rather than
retaining two ambiguous launchers. **Touch Debug (1).launch** was the current
Touch configuration; it becomes the sole Desk_controller Debug.launch, with its
project, load list, ELF, mapped resource and portable workspace log path updated.
Reset/debugger options are otherwise preserved. Removed stale tracked active
Debug/Touch.elf, Touch.map and Touch.list to avoid mistaking them for renamed
outputs. Fresh Desk_controller outputs are generated by a clean build; the old
binaries were not relabelled. OLD_Debug stays historical.

**Verification:** five targeted offline suites pass: project metadata, board port,
display timing, USB build configuration and timed build configuration. The metadata
check parses XML/embedded launch JSON and checks both build configurations, the
unique launcher and relative linker path. An actual ARM GNU13.2.1 -Os/LTO build
produced Desk_controller.elf: FLASH63404/63488 (84 free), linker RAM20632/32768
(12136 free), text62900/data504/bss20128 — unchanged from the preceding delivery.
The prior full58-suite runtime evidence is carried forward; the whole runtime
suite was not rerun for a project/build rename. No hardware programmed and no
local CubeIDE GUI/import/debug test performed by the agent. The user should Cancel
any pending old-name import, pull in SW_repo, remove an already imported Touch
entry without deleting disk files, import the root as Desk_controller, Clean/Build,
and use the renamed debug launcher. The new project's name does not require a
folder rename or invalidate calibration/settings.

## Repository migration — 2026-12-04

Canonical firmware repository: **FLRHW/Desk_controller_source**. Active development
branch: `driver`; `main` is the published migration snapshot. Both point to the
migration documentation delivery initially; future development continues here.
Hardware remains FLRHW/Desk_controller. Touch is retained as historical work, not
the destination for further desk-controller firmware changes.

History import commit: `40b5ac1300f3ec6cf9dca84c49afa268f374bbaa`; its tree is exactly
Touch/driver `1e81921db8df00b3998c1d2e52843fe0f087045d`. The original139 driver commits,
commit IDs, parents, authors, file bytes and modes are preserved. The separately
hardware-tested `beep` branch is imported unchanged at
`5861c76dbefd9cb67e29d9f80a42484cfbe8c911` (136 reachable commits). The destination's
old initial commit91ffe250 is retained as a second import parent and on legacy
`dev`; its old Desk_controller/ working tree is replaced on main/driver as requested.
The one-off import branch/bundle parts removed themselves after successful import.

The following documentation commit adds this migration record and root README.
Use `git log -1` for the current branch tip; firmware implementation remains
`d043384316630bf55af8a64b6d12dae802b655e5` (USB v1), with the prior documentation
snapshot1e81921. Source/build inputs are unchanged. Firmware project name, target
binary name and Touch.ioc remain Touch intentionally; no CubeIDE rename or NVM
format/address change is part of moving the Git repository.

**Verification:** verified the exported bundle SHA-256, original branch IDs and
complete Git object integrity with git fsck. Compared every source-tree blob/mode;
only the explicitly listed README/migration-document files differ in this delivery.
No firmware code, generated build file, settings, UI or USB protocol changed.
This is a repository/documentation-only move: no new regression/ARM build or
hardware test was run. Carry forward the earlier58-suite/ARM evidence, not a new
hardware-validation claim:63404/63488 FLASH (84 free),20632/32768 linker RAM.
USB enumeration/control remains hardware-pending. Compiler-sensitive flash headroom
and the proposed optional encoder/timed build variants remain unresolved as before.

See [REPOSITORY_MIGRATION.md](REPOSITORY_MIGRATION.md) for branch mapping and local
checkout instructions. GUI work should use this repository's USB_PROTOCOL.md,
PROJECT_HANDOVER.md and SESSION_STATE.md. The earlier Touch draft PR #3 belongs to
the old repository; do not treat it as a PR in this one. Historical sections below
retain old names/commit references as dated evidence rather than current locations.

## Latest delivery: USB remote Home controls (2026-12-02)

Implementation source `d043384316630bf55af8a64b6d12dae802b655e5`; the following documentation commit records it.
**Implemented / offline-tested / actual ARM-linked; no USB hardware validation yet.**
The existing Full Speed CDC port now implements DT v1, defined in USB_PROTOCOL.md.
The board owns motion, profiles, protection, faults, calibration and NVM. The PC
is a semantic remote display/input device; it does not run a second controller.

### Implemented scope

- Fixed16-byte CRC-8 requests /64-byte snapshots. Integer fields, no JSON/parser
  allocation or framebuffer. Stream fragmentation/noise recovery; one outstanding
  command/reply, persistent IN buffer until completion/ZLP. Mailbox overflow stops
  remote ownership rather than executing queued movement. IRQ reception never
  commands a motor or writes flash; the foreground services the protocol.
- Status includes height/estimated/uncertain flags, current validity/mA, encoder
  counts, PWM/state/fault, switches, limits/presets, timed readiness and retained
  motion-envelope/sound-note fault details.24 numeric settings are read-only.
- Awake Home grants a token/ordered control sequence. Held Raise/Lower uses the
  saved board speed/profile; M1–M3 and whole-cm targets use Motor_MoveTo and all
  existing reference, timed-calibration, target/runtime and protection gates.
  The real stopped dirty-marker callback runs before any USB-driven movement;
  quiet stopped-height checkpointing is shared with local controls.
- Accepted keepalive/start/reset requests renew a300ms USB lease; suggested host
  interval100ms. Duplicate/out-of-order sequences and queries never renew it.
  STOP, DTR close, reset/deinit/suspend/disconnect, raw local touch or entering a
  modal UI revoke the session. USB user cancellation uses the existing50ms taper;
  all existing current/ADC/switch/hard-stop priorities remain unchanged. A local
  stop-touch is consumed before permitting new physical-button motion.
- Global STOP remains a user stop, not a separate emergency-stop latch: an actively
  held local jog retains priority and can renew after the taper. Old USB commands
  cannot resume without fresh ownership. Settings/calibration/diagnostics/saver
  reject USB acquisitions; local wake/commissioning is still required.
- Fault Reset is an explicit3s stream of held Reset requests and the existing
  stopped/healthy-sensor acknowledgement. No fault bypass, automatic retry or
  auto-resume. Prohibited movements notify Invalid once per valid control sequence;
  target arrival notifies once; existing sound toggle/ownership/current gates apply.
- USB descriptors now identify FLRHW / Desk Controller; VID/PID/MCU serial unchanged.
  GET_LINE_CODING reports virtual1152008N1. Existing1KB application buffers are
  reduced to64 bytes each (one Full Speed packet); endpoints/class remain CDC.
- The dependency-free Python codec and read-only Linux probe support a future GUI
  repository. `python3 scripts/desk_usb_probe.py /dev/ttyACM0` never acquires motion
  ownership. GUI code itself is outside this repository/task.

### Build / test evidence and limitations

All58 regression suites pass. Added real-controller protocol, real CDC callback,
codec/layout and actual Home/NVM integration tests cover fragmentation/CRC/noise,
sequence/session freshness, both motion modes, preset/timed lockout, physical and
software bounds, dirty-save failure, held reset, disconnect/overflow/backpressure,
local contact consumption and once-only notifications. Existing motion/current/
audio/encoder/timed/switch/NVM/UI regressions are retained.

ARM GNU13.2.1, -Os/LTO/nano: FLASH63404/63488 bytes (**84 free**), linker
RAM20632/32768 (12136 free), text62900/data504/bss20128. Versus133711c8:
+2212 FLASH /-1808 RAM. The size-tested link uses **-flto-partition=one**, recorded
in CubeIDE Debug/Release, generated Debug makefile and the ARM build script.
USB/ADC/TIM2/TIM6 IRQ vectors and CDC class remain in the linked image. Individual
stack frames: hmi_main752B, DeskUSB_Poll136B; these are not a full stack bound.
The calibration NVM2KB region is still excluded from the62KB firmware region.

Flash margin is extremely small and compiler-version sensitive. Encoder-only and
timed-only builds would recover mode-specific code if implemented via shared
compile-time selection, but are **not implemented/selected in this delivery**.
Keep both modes in this first USB version; consider variants before expanding
USB settings/calibration. Do not delete protections/features or consume NVM to fit.

No board programmed, PC enumeration/control/unplug or GUI hardware validation was
performed by the agent. Previous motor/sound/NO-switch/timed calibration evidence
remains as recorded below and is not proof of the new USB path. Bench next: first
read-only probe, then GUI-held jog/release, presets/targets, raw touch stop, heartbeat
loss/unplug/suspend, fault/Reset and reboot persistence in each mode. Reopen the
CubeIDE project, Clean and Build so the new Core source/linker flag are loaded.
Use the tested optimisation flags; a different compiler may overflow this margin.

### Planned parity with the physical UI

The user ideally wants a1:1 GUI but accepts staged implementation. This first
version is Home control/status plus numeric settings reads. Remote setting drafts,
validation/commit, colours/theme/contact toggles, setting current height/stale
reference acceptance and guided calibration are planned. These must remain board
validated/committed, with local/USB ownership rules, rather than being emulated by
PC-side calculations. No opcode currently writes settings or starts calibration.

## Previous delivery: timed calibration navigation and Home status (2026-12-01)

Implementation source `133711c8ce92faa4f8e4e46b710e2d7bca758522`; the following documentation commit records it.
**Implemented / offline-tested / actual ARM-linked; these UI changes are not yet
hardware-validated.** All53 regression suites pass. Arm GNU13.2.1 -Os/LTO/nano:
FLASH61192/63488 bytes (2296 free), linker RAM22440/32768 (10328 free),
text60688/data504/bss21936. Delta from f290e56a: +368 FLASH, no RAM increase.
No board programmed by the agent; USB and motion/safety backend are unchanged.

### Implemented UI fixes

- Home clears and reuses the status region at x70/y2 for MOVING TO M1/M2/M3,
  replacing ESTIMATED or EST UNCERTAIN during preset travel. Preset departure,
  touch-to-stop and normal Home restoration remain unchanged.
- Min/Max height editors now show and enforce learned physical endpoint bounds
  for the active mode (including a provisional timed calibration). Presets use
  the intersection of configured Min/Max and physical travel. Endpoint measurement
  itself remains0..180cm, so an older calibration cannot constrain a new one.
  Above-maximum digits are rejected as entered; below-minimum prefixes remain
  usable, but invalid confirmation is rejected. No settings are silently clamped.
- CALIBRATION ADJUST retains Back/Next and adds CONTINUE, validating the entire
  draft before continuing. These adjustments are part of the calibration draft;
  they are committed only after the verification legs and explicit final Save.
- Final timed REVIEW CALIBRATION shows Ready to save with CANCEL/SAVE buttons;
  Save validates fault/settings state and uses the existing stopped flash commit.
  This replaces Results -> Back -> SAVE VERIFIED PROFILE? -> Proceed. Ordinary
  Results remains read-only with Back. Existing encoder teaching flow is retained.
- The held endpoint touch is consumed before drawing the height keypad, preventing
  a held Lower/Raise finger from becoming a numeric key on the next screen.
- Home names a switch-conflict fault LIMIT SWITCHES rather than MOTOR FAULT.
  Fault detection/reset policy is unchanged; no switch fault is bypassed.

### Newly reported hardware evidence (existing pre-fix firmware)

During guided commissioning, the earlier generic Home motor fault was identified
in diagnostics as LIMIT SWITCHES: RESET. After clearing it, diagnostics showed
NO / GND=STOP, NORMAL, CLEAR, CLEAR. The cause of the original switch-conflict
latch is not established. Both NO physical switches subsequently stopped their
respective calibration legs and prompted for endpoint height. The user completed
the initial positioning/preliminary travel and both VERIFY PROFILE passes with:
Lower99%, Raise99%, ramp1s, decel1cm, minimum PWM20%. Results reported physical
LOW74cm, HIGH84cm, UP eq25077ms, DN eq22189ms, Calibrated. The user explicitly
confirmed74/84cm were intentional. Earlier73/93 values are superseded for this run.
They subsequently reported MOVING TO Mx overlapping ESTIMATED during preset
travel. The precise flashed commit and final save acknowledgement were not given.
This validates the reported guided path and fitted NO endpoints, not intermediate
height accuracy, NC/swapped wiring, power-loss recovery or every safety scenario.

### Verification and next bench checks

New regressions exercise learned-range hints/rejection/persistence in both modes,
all M1/M2/M3 status positions and clearing (including timed ESTIMATED), held contact
release before endpoint entry, and full timed adjustment of all five values followed
by Continue, two verification legs and visible Save. Existing abort, encoder teach,
fault, sound/current, switch, NVM, USB/source and UI regressions also pass.

On hardware: verify the separated Home status, bounds matching entered endpoints,
Continue after corrections, visible final Save, and persistence after reboot.
Confirm sound-fault details and independent sound limit from the preceding delivery;
those new policy changes have not yet received explicit user hardware confirmation.
Check timed intermediate-height accuracy in each direction and after partial moves,
profile-change lockout, interrupted travel/stale estimate and switch bounce/conflict.
Do not infer a calibration/fault root cause from the earlier generic Home label.

## Previous delivery: independent sound limit and sound-fault snapshot (2026-12-01)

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

## Superseded timed-mode design refinement2026-12-01 (draft only)

User specifies profile-first calibration: prompt for Raise/Lower cruise speeds,
ramp-up time and deceleration (distance/minimum PWM) before timed measurements.
Applying a change to any of these invalidates timed calibration, reminds the user
and blocks M1–M3 until successful recalibration. Manual held controls/calibration
remain available; Cancel of an unapplied draft does not invalidate the saved
profile. Persist the invalidation across restart; stale-height acceptance must
not bypass it. No encoder-mode behavior change is proposed by this rule.

TIMED_MODE_PROPOSAL.md incorporates this requirement. Its earlier advisory-only
recalibration for ramp/decel changes is superseded. The initial distance-model
bootstrap remains open; any preliminary pass is provisional and must not silently
omit selected deceleration from the final accepted profile calibration. Timed
mode remains unimplemented. This documentation-only refinement changes no source,
settings record, test/build result or hardware-validation status.

## Previous delivery: prohibited limit actions and timed-mode draft (2026-12-01)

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
implemented. In particular the linear duty/speed approximation and initial distance-model bootstrap need
review/bench validation. The profile-first refinement above supersedes the
earlier suggestion of accepting a calibration pass without selected deceleration. Existing Mode tile remains a preview; no timed estimator/calibration,
new settings schema, encoder-free operation or boot recovery was implemented.

Next: user reviews the proposal; hardware-check the new boundary notification
and outstanding limit switches before later timed-mode commissioning. Use a
separate implementation go-ahead for timed mode. Preserve old encoder operation.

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

## Previous delivery:50ms user and maximum-runtime stops (2026-11-30)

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


## Hardware validation:1ms taper avoids observed brick shutdown (2026-11-30)

After delivery42c32d7 (source e3a0bade), user reports: "that seems to have resolved
it, the psu is not shutting down anymore". New capture image(20261130-191321).png:
500us/div,1MSa/s, CH1 CS1V/div and CH2 supply5V/div, following the same channel
assignment. Main CS rises then visibly decreases before returning low; rail
stays near~20V with switching ripple and a small final rise in the displayed
~6ms window. User observation, rather than that short window alone, establishes
that the brick remained operating in this trial. This is hardware evidence for
the combined620ohm-conversion/1ms ordinary-overcurrent taper update on this setup.
Exact flashed SHA, thresholds/load, repetition count and a PWM trace were not
supplied; do not claim exact1ms duty timing from CS or separate the effects of
the two firmware changes. PWM versus actual winding-current decay differ.

Mark FW-13 as initial hardware-validated for the reported no-brick-trip outcome;
retain37-suite/ARM evidence for implementation timing/safety. Underlying brick
OCP/OVP/internal mechanism remains unidentified; result is consistent with the
stop/load-removal-transient hypothesis, not proof of regeneration specifically.
FW-11 is mitigated in the reported trial; repeat across Raise/Lower, loads/speeds
and fault-reset/retry before calling it universally resolved. Resistor conversion
now matches the fitted620ohm nominally; no independent current-accuracy calibration
was provided. The separate~4V CS rectangular pulse remains present after the
main waveform, consistent with earlier diagnostic signalling; ADC-pin protection
HW-03 is still open. No more firmware changes or test/build/CI rerun for this
hardware-result documentation update.


## Previous delivery:620-ohm conversion and1ms overcurrent taper (2026-11-30)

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


## Same-event long/zoom captures confirm slow supply decay (2026-11-30)

User confirms image(20261130-185557).png and image(20261130-185633).png are
views of the SAME event, not separate tests. CH1 CS1V/div; CH2 supply5V/div;
wide50ms/div and zoom2ms/div. Both acquisitions show10kSa/s (100us between
samples),6kpts; zoom does not acquire additional high-frequency information.

Wide frame shows rail initially~20V, a small rise near cutoff to~21V, then
continuous decline to roughly7V by~0.55s after the event (by-eye estimates, not
calibrated extrema). This visibly supports the user's reported brick shutdown;
residual capacitance feeding remaining loads is consistent with the slow decay.
It cannot identify brick OVP/OCP/internal protection from voltage alone. The zoom
shows the main CS rise toward~2.4-2.5V followed by a short separate~4V pulse.
With fitted620ohm that main signal is~6.0-6.2A nominal; do not convert the later
potential diagnostic pulse into motor current. First firmware fault previously
confirmed OVERCURRENT. Fast peak heights/durations and exact order relative to
PWM off remain unresolved at100us sampling without a PWM trace.

The supply bump preceding slow decay favours investigating stop/load-removal
transients (control-loop overshoot and/or returned winding/motor energy), not a
conclusive mechanism. Next discriminating capture: rail, CS and PWM together at
higher ACTUAL sample rate, with sufficient pretrigger and a short stop-time window;
zooming this10kSa/s record is insufficient. Keep immediate current protection.
No firmware changes, test/build/CI rerun or new hardware fix claimed. FW-12's
820-to620ohm shared conversion correction remains required/not implemented.


## Hardware clarification:620-ohm sense resistor and slow rail collapse (2026-11-30)

User has physically replaced the820-ohm current-sense resistor with620ohm to reduce
analog CS voltage reaching the ADC. This change was already in place for the latest
two-channel capture. Driver fault/diagnostic-voltage protection is explicitly
separate and deferred; changing the sense load does not establish safe diagnostic
voltage at PA0. No hardware repository/schematic change has been made here.

CORRECTION to the preceding capture estimates: nominal I=Vcs*1540/620, so2.5V is
~6.21A, not4.7A. The3.3V nominal full-scale current becomes~8.20A. These remain
sense-ratio estimates, not calibrated current measurements. Firmware source still
has MOTOR_CURRENT_SENSE_OHMS=820; it therefore reports620/820=75.61% of nominal
actual current (24.39% low). A programmed ceiling can correspond to820/620=1.3226
 times its labelled current:5A setting~6.61A actual, and sound's3A nominal cap~3.97A.
Both motion envelopes and sound conversion share this constant. FW-12 tracks the
required conversion update and regression/ARM evidence; it is NOT yet implemented.
Avoid claiming existing displayed currents/ceilings are accurate for the modified
board. Accepted melody waveform duties are unchanged, but measured-current margin
must be rechecked with the corrected conversion.

User also confirms CH2 is collapsing slowly, not flat indefinitely; the short
2ms/div frame hides the decay. Thus absence of a visible steep drop does not mean
the brick remains enabled: output/board capacitance may hold the rail after its
power stage turns off. Exact shutdown timing/protection mode still needs evidence.
User is confident PSU overcurrent is not the cause because the same brick sustained
worse loading before faster firmware cutoff. This is useful comparative hardware
evidence, not a measured OVP/OCP status. Abrupt load-removal overshoot/returned
energy remain the stronger investigative candidates; neither mechanism is proven.
Capture the complete slow decay/recovery and the stop-time voltage rise separately
if needed. Preserve immediate protection stops; no firmware stop delay or diagnostic
clipping bypass was introduced. Documentation-only update; no test/build/CI rerun.


## Repeated brick shutdown: two-channel capture (2026-11-30)

User power-cycled and reproduced the sequence. Uploaded capture
image(20261130-184544).png: CH1 MOT_CS at ADC input,1V/div; CH2 supply,5V/div;
timebase2ms/div,sampling250kSa/s. User explicitly reports the Dell180W/19.5V
brick shut down after this capture; first firmware fault is OVERCURRENT, not
CURRENT SENSE. Nameplate power/voltage implies ~9.2A rated output (actual label
current/model not yet supplied). This is a reproducible reported supply shutdown;
its protection mode/cause remains unconfirmed.

By-eye image readings: blue rail near20V, small dip under startup load, then about
1V rise when the main yellow signal drops. Yellow startup rises to roughly
2.5V (~4.7A nominal K1540/R820 conversion), then falls; a separate short ~4V
rectangular pulse follows. Do not count that pulse as7.5A actual motor current:
CS is multiplexed diagnostics and it resembles earlier off-state signalling.
PWM/INA/INB were not captured, so drive-state classification of that pulse cannot
be established from this image alone. First OVERCURRENT fault supports a finite
current-ceiling trip, rather than initial ADC clipping, on this run.

The blue trace does not show a fall to zero within the displayed ~24ms window.
Thus screenshot alone does not establish shutdown timing, OCP/OVP or returned
energy. Lower inferred running current versus9.2A rating makes sustained overload
less compelling but cannot exclude unobserved fast peaks, sense-ratio error,
other loads or supply current limiting. Abrupt load removal/control-loop overshoot
and motor/winding energy returned to the rail are candidates, not confirmed causes.
Firmware currently forces PWM low and both INA/INB low (all bridge switches off),
not an intentional sustained electrical-braking state. No stop delays, protection
bypasses, braking sequence or driver-reset pulses added on this evidence.

Next: capture CH2 falling at about80% nominal (roughly15-16V),20-50ms/div with
substantial pretrigger (70-80%) so the actual brick collapse and preceding events
are visible; expand timebase if startup lies outside the record. Retain CH1 and,
if practical, add PWM. Identify probe point (driver rail versus brick output),
brick model/current label, configured current envelope and ramp/speed. If needed,
separately capture stop-time voltage peak at faster timebase. Confirm recovery
restores motion. Keep hardware rail-transient/ADC protection work open; finite
software overcurrent stopping worked in this reported run but the supply/stop
interaction is not hardware-validated as safe. Production source remains c01e7fc5;
documentation-only update, no firmware/test/build/CI rerun.


## Follow-up: power brick protection suspected (2026-11-30)

User reports: "looks like it was the power brick. the abrupt stop may have
triggered some protection in it". This supersedes treating FW-11 as an established
firmware reset defect. Suspected external supply protection plausibly explains
both manual and preset no-motion after a successful software Reset, followed by
NO PROGRESS when encoder counts do not advance. The abrupt-stop trigger and supply
protection mechanism are hypotheses; no supply-voltage capture, exact brick model,
recovery procedure or explicit successful retry result was supplied. Do not claim
motor braking/regeneration or brick damage as established causes.

No firmware workaround or driver-reset pulse was added. Keep existing current,
clipping and no-progress protections. Confirm movement returns after recovering
the supply, then measure driver supply voltage during shutdown/retry if recurring.
Record actual recovery/capture results before closing FW-11 conclusively. Earlier
register-seam reset/retry tests remain passing evidence for software sequencing,
not a physical supply model. Production source remains c01e7fc5; this is a
hardware-feedback documentation update, with no test/build/CI rerun.


## Open hardware report: no movement after inrush fault Reset (2026-11-30)

On the latest delivery, user reports initial inrush was stopped; after clearing
that error, a new M1/M2/M3 request did not move and eventually reported NO PROGRESS.
User additionally confirms manual Raise/Lower also fails after Reset. Exact flashed
SHA, original fault text (OVERCURRENT versus CURRENT SENSE), envelope/ramp values
and post-reset PWM/INA/INB captures are not yet supplied. Do not mark this resolved
or infer a proven MCU versus driver-IC cause.

Inspection found the expected controller stop/reset/start and ADC rearm paths.
Added test_fault_restart_backend.py, linking production motor_control.c and full
motor_io.c with instrumented GPIO/TIM2/TIM6/ADC registers. It repeats clipping and
ordinary overcurrent -> stopped healthy reset -> fresh preset -> actual PWM pin/
direction/timer/ADC re-enable -> encoder target completion, three cycles per fault.
The new regression and existing test_fault_reset.py pass. Register seams do not
model VNH7070AS internal fault latches, analog inputs or physical motor/supply.
No production firmware changed, ARM rebuild or CI run for this investigation;
prior source c01e7fc5 and measured59512 FLASH/21944 RAM remain the firmware baseline.
Prior35-suite results still apply to that source; the added regression was run
separately, not a claim of a new full36-suite run.

Next decisive measurement requested: after Reset, hold Raise and capture PWM,
INA and INB. Expected ordinary output is15kHz PWM at configured duty, one IN high
and the other low (which one depends on saved motor reversal). If absent, trace
MCU GPIO/timer/state restoration; if present without motion, inspect driver output,
supply and hardware protection state. ST VNH7070AS Rev5 table9/figures9-10 specify
opposite input polarities for high-side versus low-side fault unlatching. Existing
Reset holds PWM/INA/INB low; a low-side-latch hypothesis requires hardware evidence,
not an unverified claim or an automatic excitation/recovery bypass. Datasheet:
https://www.st.com/resource/en/datasheet/vnh7070as.pdf . No recovery pulse sequence
has been added. Preserve current/clipping/stop/encoder protections while diagnosing.


## Previous delivery: stepped current envelopes and250-us acquisition (2026-11-29)

Implemented source `c01e7fc5470ba708df5c58da044a66a104df549d`; the following documentation commit records it.
All35 host regression suites pass. Actual ARM13.2.1 -Os/hard-float/nano link:
FLASH59512/63488 bytes (3976 free), linker RAM21944/32768 (10824 free),
text59080/data432/bss21512 (heap/stack reservation included). Delta versus the
endpoint-sound image: +1776 FLASH,+72 RAM. No board programming or CI run here.
New acquisition/envelope integration is **implemented/offline-tested/ARM-linked,
hardware-pending**. Earlier user feedback "sounds work" remains valid evidence
for production audio on the previous delivery, not this new protection path.

- TIM6 schedules a software ADC trigger every250us (150MHz/150/250=4kHz).
  ADC1 remains15MHz/247.5 sample cycles/12-bit, ~17.33us plus trigger overhead.
  TIM6 and ADC IRQ priority2; TIM2 sound priority1. Timer-paced IRQ triggering
  preserves atomic acquisition-start drive tags; this is not a DMA/hardware-TRGO
  implementation. Nominal250us cadence has interrupt jitter; IRQ >=50us late,
  previous conversion still pending, ADC overrun or2ms sample staleness stops drive.
  No catch-up bursts. Native-rate sound acquisition is unchanged and exclusive.
- Arm acquisition before the first nonzero PWM, start the first scheduled sample at
  ~250us (~267us completion before IRQ overhead), remove the former10ms preparation exclusion and20ms foreground bursts.
  Four-sample rolling average (~1ms) drives normal current cutoff. Individual
  active samples >=4090 clip immediately unless the explicit Point1 exception
  applies. Current ceilings now stop/latch on an over-limit four-sample average;
  the former40ms persistence delay/twofold policy remains for SOUND ONLY.
  Average resets at stage changes; worst ordinary stage-change allowance is about
  four samples, not40ms. UI reads cached values; no ADC polling during movement.
- Separate Raise/Lower3-stage constant ceilings. Point1: I1/T1 plus development
  clipping toggle; Point2: I2/T2; Point3: existing steady I3. T1/T2 are absolute
  elapsed milliseconds from first actual nonzero PWM,0..5000 in1ms steps,T1<=T2;
  equal times skip a stage. Finite currents0.1..5A in0.1A steps. Point1 alone
  accepts0=UNLIMITED; Point2/3 cannot be unlimited. No interpolation.
- Unlimited bypasses only the programmable Point1 current ceiling; clipping still
  faults unless STARTUP CLIP is separately set to ALLOW (DEV). Confirmation warns
  ADC OVERVOLTAGE UNSAFE. Exceptions require T1>0, expire at T1, remain sampled,
  cannot extend on command renewal and never apply to sound. A permitted clipped
  sample sets a sticky diagnostic until the next motion: Motor Test shows a star
  beside running current and STARTUP CLIPPED when stopped. Saturated values are
  lower bounds, not accurate currents. A finite current ceiling still applies
  with clipping permission. Malformed ADC data/acquisition failure, physical
  switches, release/stop, leases, encoder and other faults are never bypassed.
- Protection/state transitions are serialized so an ADC fault cannot interrupt
  a tick transition and let its remaining writes restart PWM after the stop.
  A conversion spanning shutdown retains its initial active tag. Stopped reset
  health acquisition never steals an in-flight IRQ conversion.
- Settings v18:80-byte DeviceSettings,144-byte records,CRC at128,commit at136,
  13 slots in the same reserved2-KB page. First64 setting bytes retain offsets;
  former run_reserved at50 stores two startup-clip bits. Read v1..17 journal
  records at their original128-byte spacing/CRC112/commit120; initialise both
  durations to0, both startup currents to saved directional steady limits and
  clipping exceptions OFF. Preserve touch/height calibration, saved reference,
  directions, presets, palette, USB and all unrelated settings. Mixed histories
  append after the highest used byte; interrupted appends keep the old record.
  Existing single-page erase/rollover power-loss caveat still applies. Older
  firmware cannot read v18 records; do not assume downgrade preserves settings.

Hardware evidence: user supplied a MOT_CS screenshot at Raise95%, ramp0,10ms/div,
1V/div. By-eye startup peak ~3.8-4V, decays over ~30-40ms toward ~0.4-0.6V.
Exact flashed SHA/load/supply/probe scaling not independently established. The
former20ms bursts/~0.55ms coverage plus startup exclusion can miss this peak;
absence of a fault did not prove that it stayed below ADC range/current limit.
The user explicitly authorises timed startup Unlimited/clipping exceptions for
commissioning, intending to increase ramp-up until they are unnecessary. Software
exceptions do not protect the ADC input against overvoltage or recover clipped
current magnitude. HW-03 now covers active startup as well as shutdown signalling.

Bench next: pull/Clean/Build/flash exact source, verify CubeIDE size. Migrated
settings have no startup allowance: configure both directional envelopes before
high-duty tests or use a ramp that avoids clipping. Confirm first250us sampling,
~1ms cutoff, T1/T2 transitions, development exception expiry/diagnostics, release/
physical stops, fresh held reset, ordinary held/preset/reversal/ramp/height/NVM,
and sounds/USB/LCD under load. Measure timer/ADC IRQ latency and peak stack; host
seams do not establish real timing. See CURRENT_ENVELOPES.md for menu workflow.


## Hardware feedback: production sounds audible (2026-11-29)

After delivery e617451 (source557a98cb), user reports: "sounds work".
Record production audible playback as hardware-confirmed on the user's setup.
Exact flashed SHA, individual events exercised and endpoint positions were not
specified; do not infer that every melody or Min/Max case was separately tested.
Current/ADC safety, physical switches, cancellation/motion priority, timer handoff,
encoder/reference persistence and USB/load interactions still need explicit bench
validation. Existing latched faults remain intentionally silent. No firmware change
or test/build rerun for this documentation-only hardware-result update.

## Previous delivery: operating height limits do not mute sound (2026-11-29)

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

## Superseded: boundary suppression and diagnostics (5ba36ce6)

User reported no tone for invalid M1 entry or arrival at M1, and no fault/Reset.
User then confirmed **M1 equals configured Min height**. This explains both tests:
production already refuses bipolar excitation at a known height boundary. This
explains arrival silence; it also explains invalid-entry silence if the desk was
at that boundary during entry (that position was not independently confirmed).
No notification defect or successful hardware audio playback was established.
Exact numeric settings/flashed SHA were not supplied;74 cm was an example only.
The experimental melody acceptance remains separate from production validation.

Implemented visibility rather than weakening protection:

- UI/Sounds now shows last Event and Result, total completed (Done), cumulative
  off-state Clips and Notes started. Values use Values colour; labels Text. No
  test/play button or new excitation path. Back, outside touches and saver wake
  preserve the diagnostic; viewing after an event does not overwrite its outcome.
- MotorSoundStatus records cause-specific outcomes: HEIGHT LIMIT, LIMIT SWITCH,
  NOT READY, FAULT LATCHED, MOTOR BUSY, TEACHING, HEIGHT SAVE, ENCODER, ADC ERROR,
  ACTIVE CLIP, CURRENT LIMIT, TIMER LATE, UI LEASE, SOUND BUSY, TOUCH STOP, STOPPED,
  QUEUED/PLAYING/DONE. Normal idle Stop calls do not erase a completed/suppressed
  result. Counters reset on boot and refer to all notifications, not one melody.
- Safety predicates, waveform, accepted parameters, ADC acquisition, current and
  motion protection are unchanged. All existing latched faults remain silent.

All33 host suites pass. Added actual HMI reproductions: M1=Min, invalid entry at
that position ->silent/no fault/HEIGHT LIMIT; move down to M1=Min ->same result;
strictly interior target ->three notes and DONE. New status page survives saver
wake without acting on the wake touch. Scheduler tests verify cause codes and
completion/note counts; all previous safety/ADC/ownership regressions pass.
ARM link passes: FLASH57804/63488B (5684 free), RAM21872/32768B (10896 free),
+880 FLASH/+8 linker RAM vs a9e2851. No IOC/pin/clock/NVM or waveform change.
No CI run or board programming. New diagnostic display is hardware-pending.

Next practical check can also be done on the preceding firmware: raise a little
above Min (both physical switches released) and try an invalid value there, or
move to a preset strictly between Min/Max. After flashing this update, repeat the
event and read Settings -> UI -> Sounds. HEIGHT LIMIT is intentional; if an
interior test is silent, report Event/Result/Notes. DONE confirms commanded
playback completed, not measured audibility/current waveform or ADC-pin safety.

## Previous delivery: production motor notifications (b0641214)

Implementation selectively ports beep5861c76d waveform/tables, not its experimental
HMI or bypass. See SOUND_INTEGRATION.md for exact architecture, hardware evidence,
policy and bench checks. Accepted bench parameters: Invalid160/110 Hz55/55 ms4%;
Fault200/130/200/130 Hz150/180/150/180 ms4%; Save1200/1600 Hz55/65 ms10%;
Target900/1200/1600 Hz90/90/180 ms10%;30-ms nominal gaps. Whole-cycle rounding and
250-ms initial off guard/2-ms setup retained. **These acoustic parameters were
hardware-accepted; this new production integration is not hardware-validated.**

- Non-blocking scheduler lives in motor_control.c; waveform in motor_io.c, same
  two-polarity PWM2/20-us minimum blank, no four-state alternative. TIM2 IRQ1,
  ADC1_2 IRQ2, SysTick safety and cooperative HMI servicing. Ordinary motion,
  any touch, stop and emergency take priority; no deferred replay. Full-cycle
  normal end, immediate abort,50-ms foreground lease and note+22-ms IRQ deadline.
- ADC single conversions are tagged atomically at trigger. Native-rate EOC IRQ
  chaining avoids1-ms sampling-grid aliasing. Every active sample/partial block,
  including final/cancel-spanning data, remains protected; off clips are counted
  separately. ADC/IRQ-service timeout2 ms faults. Normal motion retains bounded32-
  sample acquisition. Source/.ioc updated for single mode and IRQ priorities.
- Bipolar audio uses min(saved Raise current,Lower current,3 A), immediate clipping,
  twofold/40-ms overload protection, both physical/filtered limits, known height
  bounds, encoder health/epoch and exclusive TIM2/ADC ownership. Fresh motion
  handoff drains pending data and restores PWM1/15 kHz with250-ms polarity guard.
- Fault policy is deliberately conservative: **all existing latched motor faults
  suppress excitation.** Each new fault is detected once; no reset/latch bypass
  or motor reenergisation to play its melody. Fault table is retained/tested, but
  no present fault has been declared a safe playback condition.
- Numeric invalid attempts/confirmation and invalid Save request Invalid once;
  successful settings Save (including acknowledged unchanged settings), measured
  height or taught-settings Save request Save. Draft OK/automatic checkpoints do
  not beep. Failed/cancelled Save never reports success. Explicit target-crossing
  flag distinguishes reached from touch/fault/physical-stop/timeout cancellation;
  already-there does not beep. Safety gates can legitimately suppress any sound.
- Known height is dirty-marked while stopped before ownership; encoder/reference
  remain live, checkpoints wait until audio/coasting finish. No NVM layout/version
  change. UI/Sounds now shows ON with a status notice. Other UI/USB retained.

Preserved engineering findings:100 Hz/10% caused overcurrent; audible bipolar
operation confirmed to3 kHz; shutdown MOT_CS ~4-V pulses consistent with off-state
diagnostics; six earlier melodies completed once at10% as FINISHED / OFF CLIP after
per-conversion tagging. This does not make a4-V ADC input electrically safe. No
clipping protection or whole shutdown-overlap acquisition block was disabled.
Hardware protection/clamping remains a separate unresolved concern.

All33 host suites pass, including real waveform/ADC IRQ seams, exact note tables,
trigger edges, cancellation/gaps/final conversion, ownership/handoff, continued
encoder reference, prepare/flash failure, unsafe-fault silence and normal motion/
UI/current/limit/reset/NVM regressions. Real ARM13.2.1 -Os link passes:
FLASH56924/63488 (6564 free), linker RAM21864/32768 (10904 free). Delta +3196 FLASH,
+136 linker RAM vs prior driver. Build report source hashes updated; real IRQ/backend
symbols checked. ISR latency, CPU load and nested peak stack remain bench work.
No CI run or board programming here; no claim of production hardware validation.

## Previous delivery: consistent editors, Results layout and saver wake (026da339)

User authorized UI-31..UI-34. All four are implemented and offline/ARM-tested;
hardware validation remains pending.

- Every numeric editor uses Values colour for its figure/empty underscore and
  unit, including the initially selected value. All units follow with one font-cell
  gap. Selected-input replacement behaviour still works; validation, current-height
  and physical endpoint range rules are unchanged. Covers all15 SettingFields.
- LIMIT SWITCHES now has LOWER: and UPPER:. Contact, mapping and live ACTIVE/CLEAR
  values share x107. Reuse bounded tail clearing through x308, so ACTIVE->CLEAR
  does not leave stale text. Labels Text, values Values; no switch logic change.
- Results rows LOW:, HIGH:, Scale:, Active: use Text colour at x8. Value+unit/status
  uses Values colour at x96; row tops38/70/102/134 (32-pixel pitch). Examples:
  73 cm,118 cm,3624.78 cnt/cm,Calibrated. Scale retains two decimals, including
  1000000.00 cnt/cm; storage and control precision unchanged. Alternative state
  is Manual override, matching requested sentence case.
- Results redraws after saver wake by consuming ui_menu_invalidated, preserving
  draft/menu state and Back navigation. Ordinary outside touches do not repaint.
  Audit found the same missing redraw in the draw-once height-calibration intro;
  that screen is fixed too. Other idle-enabled modal loops already use repaint
  invalidation; jogging/diagnostics/fault loops explicitly disable idle as before.
  Wake contact is consumed; it cannot silently activate Back or Next/start teach.

Results meaning: Low/High are taught physical endpoints, Scale is the learned
encoder ratio (even when the active ratio is manually overridden). Active describes
the draft scale source: Calibrated selects the learned ratio; Manual override
selects a manually entered ratio. Settings Save applies the draft. Set current
height changes the coordinate reference, not this scale-source row. Restore cal
selects the learned ratio in the draft; saving a changed ratio invalidates height.
No calibration still shows NO HEIGHT CALIBRATION.

All30 host suites pass. New test_results_wake.py checks all15 numeric editors in
initial/cleared/typed states, unit spacing/colours, colons/x107, exact Results
text/two-decimal precision/maximum width/row pitch/colours/both provenance states.
It also checks two consecutive wake cycles for Results and calibration intro in
both themes and all four savers, including wake touches over Back/Next, invalid
background touches (no extra redraw), no unintended teach/navigation/motor output,
no flash writes and valid Back/Save navigation afterward. Existing motor, current,
lease, release, fault-reset, NVM, preset and height-calibration regressions pass.

Real Cortex-M4 ARM build/link passes: FLASH53728/63488B,9760 free (84.63% used),
28B larger than the previous image. Linker RAM21728/32768 unchanged,11040 free.
ARM_BUILD_REPORT.json references this source. No NVM version/layout, saved settings,
pins/clocks/USB or motor algorithms changed. No CI run or hardware programming here.
The user's apparent frozen-saver observation is consistent with the verified old
missing redraw; exact flashed SHA/MCU-lockup evidence was not supplied. This fix is
offline-validated, not yet hardware-confirmed.

## Previous delivery: unit/value styling and tile positions (bb57ba05)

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

## Previous delivery: direct tiles and requested UI fixes (1d6e1a1e)

Implemented UI-17/18/19 and UI-21:

- M1/M2/M3 editors show inclusive current-draft Min/Max hints, not fixed0..180.
  OK rejects values below Min/above Max; appending a digit above Max is blocked.
  Below-Min prefixes remain typeable so multi-digit valid values can be entered.
  Current-height entry uses configured bounds; physical endpoint teaching retains
  its independent0..180 range even with narrower operating limits.
- Encoder warning retains EDIT WILL CLEAR HEIGHT. BACK returns to Overrides,
  without entering the editor or changing scale/height. PROCEED enters the editor.
  Its BACK cancels locally; changed scale still invalidates height only on Save.
- Layered menus, palette, numeric editors, Directions, notices and calibration
  adjustment no longer clear/redraw for rejected touches, gutters, empty tiles
  or an absent Next button. Repaint only for accepted actions/state changes or
  saver wake. Wake contact is still consumed; safety touch-stop behavior retained.
- THEME toggles DARK/LIGHT directly on its UI tile, previewing the draft immediately.
  SCREENSAVER/TYPE cycles Time travel -> Bounce -> Rain -> Stars -> Time travel.
  Both use existing persisted fields; Save applies, root Cancel discards.
- MODE alternates ENCODER / TIMED PLANNED directly on the Motion control page.
  User explicitly chose a preview while timed control remains unimplemented.
  It is local to the open Settings session, resets to ENCODER on reopening, does
  not mark unsaved settings, does not persist, and never changes motor operation.
  Deleted the obsolete Theme, Type and Mode child-screen handlers.

All28 host suites pass, including new test_direct_tiles.py executing real HMI
navigation, all three preset hints/bounds, current-draft limits, warning Back versus
Proceed/cancel/save, gap/empty/key/palette/Direction touches without screen clears,
Theme cancel/save, full saver-type wrap, Mode preview/no NVM/no dirty marker and
modal saver wake. Existing persistence/teach/menu tests updated for explicit
Proceed and in-place toggles; teach regression verifies endpoint0 accepted when
configured limits are20..150. Existing motion/protection/persistence tests pass.
Real ARM build/link passes: FLASH53476/63488 bytes,10012 free (84.23% used),316
smaller than ASCII baseline; linker RAM21728/32768 unchanged. Current build report
references this source. No NVM version/layout, clocks, pins, USB or motor changes.
No board programming/hardware validation or CI run here.

## Previous delivery: printable ASCII only (d05b2ec9, 2026-11-29)

User authorized the font reduction and explicitly retained USB. Font contains the
95 original glyphs from space (32) through tilde (126), 4370 bytes instead of11776.
Polling, DMA and scaled text share an unsigned-byte lookup with '?' fallback for
control/extended bytes. No NVM, settings, USB, motion or pin changes. Removed the
already-commented alternate font source while replacing the bitmap table.

All27 host suites pass. A new font suite checks the retained original bitmap digest,
exact table size and every lookup input0..255. Actual driver SPI pixel tests check
all non-NUL bytes through each of the three rendering paths and retain bus/timing
checks. Real ARM build/link passes with the same toolchain/flags: FLASH53792/63488,
9696 free; saving7388 vs61180. Linker RAM21728/32768 unchanged. Build report updated;
ARM_BUILD_REPORT_before_ascii.json preserves the original memory audit baseline.
Hardware validation pending: check ordinary labels/numbers/punctuation and scaled
home height after flashing this source. No CI or board programming performed here.
Unsupported bytes render one '?' per byte; this is an ASCII font, not Unicode.

At this earlier font checkpoint UI-17/18/19 remained pending; they are now
implemented above. UI-20 remains explanation/review only. The font checkpoint
implemented only the selected memory optimization.
USB remains enabled. Large live text-buffer rework and obsolete-row cleanup are
optional future optimizations, not implemented.

## Previous delivery: collected UI/runtime refinements (ad4d07f1)

| Request | Current behaviour |
| --- | --- |
| UI-10 Time travel | Replaces Blank/type 0 with 16 outward accelerating star streaks; integer-only, no framebuffer/per-star RAM. Actual ARM memory budget verified. |
| UI-10 timeout 0 | 0 disables saver, leaves UI on; row shows OFF. Otherwise 10–300 s/default 60 s. Wake contact fully consumed. |
| UI-11 titles | COLOURS, THEME, SCREENSAVER TIME/TYPE; no ancestor breadcrumbs. CALIBRATION RESULTS/ADJUST, LOW/HIGH POSITION and RAISE/LOWER POINT 3 retain needed context. |
| UI-12 Overrides | One four-tile page: Encoder top-left, Restore cal top-right, Set current height bottom-left, empty/non-interactive bottom-right. No Next/pagination. |
| UI-12 Encoder badge | Only label+CAL/MAN on tile; active ratio and cnt/cm inside editor. Manual-warning/provenance/draft/Restore behaviour retained. No learned calibration shows NO CAL. |
| UI-13 height unit | Combined Motor test values stayx110, HEIGHT labelx14, cm unitx 286. Value/tail clear endsx 275, preserving 11px gap and unit. |
| FW-09 timeout | Full-travel setting 1–3600 s/default 120 refers to configured Max-Min span. Preset budget proportional to actual count distance with 10% margin, plus ramp time and actual setup/reversal delay. |

All earlier changes retained: combined Motor/encoder test (only title differed),
Home and menu Fault/Reset with continuous 3-s held acknowledgement and health gates,
immediate button disappearance/release consumption, TOUCH TO STOP at y125,
software-limit deceleration, NO/NC and role-swap switches active during teaching,
calibration review heights/limits/presets, cached live values and height persistence.
User palette F816/C81B, independent directions, screensaver themes, touch mapping,
current limits, configured physical/operating travel distinction remain intact.

## Runtime engineering decisions

User confirmed full travel means configured Min/Max span, not calibrated physical
travel, and to add ramp-up/startup/reversal delays. Travel allowance uses decoded
counts so fractional start positions are retained:

`ceil(distance_counts * full_time_seconds *110000 / ((max_cm-min_cm)*scale_centi))`

This is milliseconds with 10% applied once. Add ramp_up_ds*100. Runtime clock starts
once actual direction setup finishes (even at 0 PWM in startup ramp), so actual
setup/reversal wait is excluded from the travel clock/added to total duration.
Ramp is counted once, not added after waiting for nonzero duty. First drive tick
can occur after setup even for a 1-ms rounded-up travel allowance. Budget captured
once per preset under lock. Already-reached targets never energize. Inward
recovery from overtravel uses actual distance. Bound numerator (distance<=2e9),
reject excessive budget>UINT32_MAX/2 instead of wrapping. Manual/diagnostic/teach
holds excluded from preset runtime; independent progress/current/lease/encoder/
wrong-direction/target/physical/software-limit guards unchanged. No automatic retry.
Near presets intentionally get shorter timeout than before; full-time setting
needs to represent the intended duty/load/decel conditions. It is not speed control.

## Persistence

Historical v17 checkpoint (superseded by v18 above):64-byte DeviceSettings/128-byte records/CRC112/15 slots in reserved
2-KB page; offsets and linker regions unchanged. No added fields. v17 stamps OFF/
Time travel and full-span runtime semantics; older positive values and existing
calibration/palette/directions/switch flags remain. Old Blank ID 0 now intentionally
selects Time travel. Default 60 s/default 120 s unchanged. v1–16 migration tested,
including independent constructed16 record and17 OFF round-trip. Downgrading can
ignore newer records; do not assume rollback preserves newer configuration.
No .ioc/pin/clock/PWM-frequency/new compiled source unit changes. No flash in motion.

## Previous-delivery validation and measured memory (before ASCII)

All 26 Python/GCC host suites pass. New test_remaining_ui.py covers actual tile/
editor/title/OFF/unit geometry and save behavior. Runtime tests updated for exact
1/120/3600 full-span cutoffs+10%, configured-vs-physical span, fractional/very short
moves, zero distance, actual full/partial reversal wait, ramp once, overtravel,
tick wrap, manual exclusion and independent current/lease/stall. Saver tests cover
all four animations in both themes, drawing bounds, disabled idle beyond timeout,
raw touch/wake consumption, no flash writes and existing rain coverage. Migrations,
calibration, palette, current/ADC, encoder/PWM, fault reset and prior regressions pass.

Real Cortex-M4 target compilation/link succeeded with Arm GNU Toolchain 13.2.Rel1
(13.2.1), -Os, hard-float, nano/newlib, section GC, same Debug source set and real
62-KB linker script. FLASH 61180/63488B, 2308B free. Linker RAM 21728/32768B, 11040B
free (data428+bss21296 plus 4-byte alignment; reserved heap/stack included).
Time travel adds192 flash bytes against same build with its drawing calls removed;
32-byte const directions and48-byte individual function stack frame, no per-star RAM.
This does not prove whole-program peak stack or hardware behaviour.

`docs/ARM_BUILD_REPORT.json` records compiler, image size, per-source hashes and
linker hash. `scripts/check_firmware_build.py` reproduces the target source build
from a complete checkout into an isolated directory, emitting ELF/map/.su/JSON.
Example (one command):

```sh
python3 scripts/check_firmware_build.py --toolchain-dir /path/to/arm/bin --out /tmp/touch-build
```

The earlier unavailable-ARM-toolchain limitation is superseded by this target
build. CubeIDE 14.3 may produce a different image; verify its own size/link too.
No CI run or board programming here. All new features remain hardware-unvalidated.
Earlier user reports establish basic fitted motor/preset/height persistence and
identify old UI issues; do not infer new cutoff/accuracy/animation validation.

## Latest memory audit (firmware unchanged)

User requested Time travel contribution, all blocks>10% and unused-code review.
Audit references the same implementation ad4d07f1 and ARM_BUILD_REPORT image;
MEMORY_AUDIT.md/JSON records measurements and isolated what-if links. No production
firmware changes, hardware tests or regression/CI rerun for this read-only audit.
Time travel 192 FLASH bytes/0.30%, no per-star static RAM,48-byte function stack;
32-byte const table included in 192. Disjoint FLASH blocks>10% of 63488B: HMI 17399,
font 11776, USB 9993, motor/PWM/current 6588. Shared pooled literals kept separate.
RAM blocks>10% of 32768B: active TFT text buffer 14720, USB state/buffers 4924.
Audit baseline total61180 FLASH/linker RAM21728; latest ASCII totals above supersede FLASH. Threshold is capacity, not
percentage of used bytes; per-screen deletion costs are not inferred from inlining.

Actual isolated comparisons: printable ASCII font+fallback saves 7388 FLASH; USB
initialization/IRQ removed saves 10116 FLASH/4936 data+bss; obsolete row-render paths
save 144 FLASH. ASCII is now applied and regression/ARM-tested as recorded above; the other variants
remain unapplied and not hardware/regression-validated. Do not add savings blindly. Generic display helpers/CDC transmit already GC-discarded, alternate font
commented out. USB enumerates but has no desk command/telemetry consumer. Renderer
buffer is live and requires a code change to shrink safely. USB is explicitly retained. Renderer/row optimizations remain future work requiring
scope/feature decisions and validation; the audit itself changed no firmware.

## Remaining project backlog and limitations

UI-17/18/19, direct tile UI-21 and UI-22..34 are implemented/offline-tested, hardware pending.
UI-20 is a Restore cal explanation/review. See BACKLOG.md for exact scope. Long-term unimplemented work: timed/no-encoder mode/calibration, motor
additional current-limit-specific UI policy, TVS/relay/diode hardware work.
Do not treat these as part of the completed recent-refinement list.

- Physical switches remove drive, not mechanical inertia; no certified protection,
  hardwired inhibit, automatic height reference or end-stop seeking. NO unplugged
  wires look inactive; NC unplugged wires block. Verify saved type/role mapping.
- Software-limit decel needs valid height; explicit teaching bypasses it but retains
  physical switches/current/lease. Wrong scale/reference/sign or missing encoder
  edges can invalidate software height. Off-power movement cannot be observed.
- Nominal current K1540/R620/VDDA3.3V needs comparison; default 0.1A may trip startup.
  Plausible stuck-zero sensing is not detected. PWM is not regulated speed; stall
  guard 1s after ramp can reject very slow/coarse motion or too-low minimum duty.
- Single-page journal rollover is not power-fail atomic. Interrupted movement
  requires height confirmation. Code headroom is2664B in the latest LTO measured build; check
  future compiler/feature changes and RAM/stack, not just source-file size.
- HTML prototype is older; committed firmware and handover are authoritative.

## Next bench steps

First validate the latest50ms user/runtime stopping paths as specified in the
latest-delivery section: both directions, preset touch cancellation, short runtime
expiry, PWM/CS/rail capture, height/checkpoint and reset/retry; retain immediate
hard-stop and1ms-overcurrent checks. Earlier checklists below remain outstanding
where no explicit hardware result is recorded.

First validate the updated endpoint policy: at M1=Min, invalid-value notification
and successful target arrival should play if remaining gates permit. Software
height boundaries no longer suppress sound. Physical contacts/current/ADC/faults
still do. Reproduce the event then open UI -> Sounds for Event/Result/Notes if it
is silent. Verify ordinary outward travel remains blocked at Min/Max and record
exact flashed SHA and hardware observations. This policy supersedes earlier
instructions to move inward merely to hear a notification.

Earlier checks remain applicable:

First follow SOUND_INTEGRATION.md: pull/Clean/Build/flash the exact driver source;
check invalid/save/mid-range target sounds, touch/motion priority, restored15-kHz
PWM, active/off ADC clipping classification and current limits under the native
IRQ chain, encoder/height dirty/checkpoint/reboot, limits and USB/drawing load.
All current latched faults remain silent. Do not force unsafe excitation for a
Fault tone. Record flashed SHA and actual outcomes separately from beep acceptance.

Earlier checks remain applicable:

First verify UI-31..34 on hardware: initial/edited numbers and close units all in
Values colour; LIMIT SWITCHES colons/common x107; Results exact case, two decimals,
regular row pitch/common x96. In Results and height-calibration intro, allow the
saver to start, touch Back/Next positions to wake: the same menu must reappear
without acting on wake contact. Repeat twice, then explicitly navigate Back. Check
both themes and all saver types, unchanged stored settings and normal motion.
Record the exact flashed SHA and observations.

Earlier checks remain applicable:

First verify UI-22..30: close units in all three preset editors, no123 in any colour
picker, complete saver time aligned with Type, unit/status colours with distinct
Text and Values in both themes, live motor height shrinking/growing, contact/
mapping/provenance colours, and both relocated tiles/blank bottom-right slots.
Recheck held fault reset at its new entry and record exact flashed SHA/results.

Earlier checks still applicable:

1. Pull driver, refresh/Clean/Build CubeIDE. Check its own62-KB fit and flash the
   new source; compiler version can change size. Preserve intentional local edits.
2. Change Min/Max in the draft, open each M editor: verify inclusive hints, blocked
   above-Max digits and below-Min rejection on OK. Cancel must preserve settings.
3. Encoder warning BACK returns to Overrides; PROCEED opens editor. Editor Back
   preserves height, saving a changed scale requests measured height as before.
4. Touch just outside tiles, borders/gutters, empty slots, palette/keypad gaps and
   missing Next: no blink/navigation. Valid actions still work. Let a menu sleep;
   wake returns to that menu, consuming wake contact without activating a tile.
5. Theme toggles and previews in place; Type cycles all four and wraps. Check
   root Cancel, Save and reboot persistence. Mode shows TIMED PLANNED in place,
   resets on reopening, and leaves encoder motor control unchanged.
6. Retain outstanding bench checks: switch NO/NC/roles and directional stop/retreat,
   current cutoff/reset health gates, taught calibration/reboot, software-limit
   deceleration/ramp/proportional timeout, live text and saver animations. Record
   exact flashed SHA and actual observations in both handover documents.
