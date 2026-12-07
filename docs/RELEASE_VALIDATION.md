# First-release bench validation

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

Created 2026-12-06. Firmware `driver`, GUI `main`; exact source commits and offline
results are in SESSION_STATE.md. This checklist is prepared, **not executed on
hardware by the agent**. Record the flashed firmware and running GUI commit,
mode/settings, load, observation and scope timing for each result. A prior basic
success is not evidence for all fault/recovery cases. Do not retry movement
commands automatically.





## Approved Motor Test layout — 2026-12-07

8950254a implements the approved header and two-column readings.69 host suites and
ARM build pass; FLASH63296/63488B,192free. Header is HEIGHT LIMITS OFF in Values;
A/B/ENC labels are Text, readings Values, no colons/X4, PWM values start at x110.
New layout and prior diagnostic height-boundary fix still require board checks.

## Motor Test boundary fix — 2026-12-07

New d12755cb fixes software-height rejection/approach/stop-cap interference in
Motor Test and moves the overwritten warning to footer ENC/HEIGHT OFF.68 suites
and ARM build PASS; FLASH63484/63488B,4free. New fixes are hardware-pending.

## Jog supervision update — 2026-12-07

New e6e42174 Home/USB encoder direction and progress faults are implemented and
68-suite/ARM-built, with96bytes flash free, not hardware-tested yet. Motor Test
explicitly bypasses those two inferences (ENC CHECK OFF), retaining other guards.
The following rows distinguish prior preset hardware results from new jog tests.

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

## Release preparation — 2026-12-06

The release-preparation rerun passes66/66 host suites and the actual Arm GNU14.3.1
build: FLASH62932/63488B, RAM25008/32768B. Runtime source is unchanged. This
checklist contains user-reported hardware results; remaining Not run rows are
not silently promoted to PASS. See RELEASE_NOTES.md for the first-release scope
and RELEASE_CANDIDATE.json for provenance. No tag, merge or release published.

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

## Start here: normal watchdog operation

1. Pull firmware driver, Clean/Build in CubeIDE, flash and reconnect USB. The IWDG
   starts before crystal/peripheral waits, after forcing motor control pins low.
   Nominal timeout is2s; datasheet LSI range implies about1.882–2.170s. Existing
  50ms motor command and300ms USB leases are unchanged.
2. With the motor stopped, exercise Home, menus, colour editor, diagnostics,
   screensaver and normal calibration screens for several minutes. No unexpected
   reset is expected. Waiting for a user is normal healthy foreground execution.
3. Perform a short manual jog/release and one preset under the usual protections.
   Record whether the board remains stable and height/current continue updating.
4. Watchdog expiry is a recovery reset, not a controlled50ms user-stop taper.
   Verify motor-control pins remain OFF through reset and initialization before
   testing reset with motor power present. The MCU cannot taper a stopped CPU.

No special motor-driving USB test command or production fault-injection menu was
added. The watch/reset rows below need a controlled bench/debug setup; begin
with motor power removed. IWDG is deliberately NOT frozen by ordinary DEBUG builds.
Halting the core for longer than its timeout should therefore reset it unless the
debugger itself changes freeze settings. WATCHDOG_DEBUG_FREEZE is an explicit
bench-only compile flag, never a production default. If it is used, restore the
normal build afterwards. Do not mistake frozen-debug operation for a watchdog test.

## IWDG and reset tests

| ID | Test | Required observation | Result |
| --- | --- | --- | --- |
| W1 | Halt core with motor power disconnected and default watchdog freeze disabled | MCU resets; WATCHDOG RESET / CHECK BEFORE MOVING appears. No automatic motion or USB owner. | User PASS for halt/reset and display notice after updating local source to0f5909e; screenshot freeze0/PR3/RLR1999. User also confirms Home/menu respond after recovery. User confirms scoped PWM/INA/INB/SEL0 remain low during the instructed reset/startup test. Exact reset timing and USB ownership remain unverified. |
| W2 | Controlled foreground stall with safety interrupts continuing | IWDG still resets; ISR progress alone never refreshes it. | Not run |
| W3 | Controlled interrupt/safety-tick stall | IWDG resets; repeated foreground calls without new safety progress cannot refresh it. | Not run |
| W4 | Normal startup, menu waits, long calibration waits, saver and flash save/rollover | No nuisance reset. Measure longest non-cooperative interval; host simulations are not a timing bound. | User PASS on updated IWDG firmware for requested normal-use/screensaver wake check: responsive, no unexpected watchdog notice. Subsequent normal powered-operation check: user reports UI and movements behave normally. Long calibration waits, flash rollover and interval timing unverified. |
| W5 | Reset while a move has a committed dirty marker | Motor stays OFF on boot; no preset or old USB request resumes. Encoder height is unreferenced; timed mode retains its existing explicit stale-estimate consent, never silent trust. | User PASS2026-12-06 for interrupted power: no movement resumes on reconnection and CHECK HEIGHT appears. Watchdog-specific dirty-move reset and mode-specific reference/consent recovery not separately exercised. |
| W6 | Reset while stopped with a clean height checkpoint | Clean reference can restore, but WATCHDOG RESET still needs local acknowledgement before Home/USB acquisition. Fresh command required. | Not run |

User accepts the need to re-reference/recalibrate height after power loss during
movement. That does not make the single-page NVM journal power-fail atomic: loss
during a rollover erase can also lose stored settings/calibration. Record settings
before deliberate power-interruption tests. No new storage format/page allocation
is included in this version. If settings/calibration are lost, re-commission them.

## Motor protection checks (previous priority4)

Prefer low speed, clear travel and temporary low current thresholds to test
current cutoffs; do not deliberately drive against mechanical stops to create a
fault. Restore normal settings after each check. Use the usual immediate Stop/
release for ordinary bench movement; do not bypass a fault to continue a test.

| ID | Test | Required observation | Result |
| --- | --- | --- | --- |
| P1 | Each physical switch during manual movement, preset and calibration | Stops toward the asserted endpoint; retreat is possible. First assertion stops; bounce/release cannot restart a still-held command. | User confirms movement stops when limit switch is reached and movement away is allowed. User also confirms releasing the switch while movement is held does not restart the motor; release/fresh press of movement is required. Exact switch/direction coverage, contact-bounce timing, preset and calibration matrix not separately verified. |
| P2 | Independent switch role swap and NO/NC behaviour | LOWER/UPPER diagnostics and permitted retreat match physical wiring in both mappings. Opening an NC circuit asserts its endpoint. A broken NO wire cannot be inferred as an asserted switch. | Not run |
| P3 | Raise/lower envelope P1, P2, P3 using low test limits | Intended ceiling/phase trips, fault detail shows correct direction/point/time/current, correct1ms ordinary-overcurrent cutoff. Check actual current against displayed value. | User explicitly reports current envelope tested and validated2026-12-06. This new delivery changes audio settings only; no new electrical captures supplied. |
| P4 | Preset wrong direction and missing encoder channels | Fault stops movement and shows reset. | User PASS: reversed encoder/motor settings produce WRONG DIRECTION; removing ENCB before/during a preset gives NO PROGRESS; same behaviour reported for ENCA. Exact distance/latency and full wiring-fault matrix not measured. |
| P4a | Home/USB jog wrong direction and missing counts | WRONG DIRECTION/NO PROGRESS, outputs stop, Home reset appears; healthy held reset never resumes. | User PASS2026-12-07: both faults now take effect on jog. Input source, separate directions, timing/reset sequence not specified; do not infer full Home/USB matrix. Host tests cover those paths. |
| P4b | Motor Test diagnostic exception | Allow wrong sign/missing counts and software-height overtravel; physical switches/current/leases remain active; Back restores normal bounds and encoder checks; header/readings remain readable. | User PASS for direction/progress bypass. User found software-boundary deadlock and overwritten top indicator; fixed d12755cb with controller/real-HMI/timer host tests. New boundary fix, approved layout8950254a and detailed exit matrix hardware-pending. |
| P5 | Configured Min/Max, M1–M3 and distance deceleration | Bounds enforced, approach slows, minimum PWM floor does not permit overtravel, no movement toward an already reached bound. | Basic GUI jog/presets reported working; full matrix not run |
| P6 | Short preset timeout with deliberately small full-travel runtime | Proportional budget/overhead applies; runtime fault stops with50ms taper and remains independent of progress/current protection. Manual max-runtime behaviour is unchanged. | User PASS2026-12-06: shortening configured maximum causes run-time fault. Prior taper timing report remains PASS; exact proportional allowance and runtime-fault reset sequence were not measured/reported in this check. |
| P7 | Healthy fault reset versus held/invalid/uncorrected inputs |3s on-screen reset highlights and disappears on successful acknowledgement; no automatic restart. Failed health checks stay stopped. | Local reset/highlight previously reported working. GUI user PASS: early release leaves fault latched; full3s hold clears a healthy fault with no movement restart. Fault type, unhealthy-sensor refusal and full input/drag-off matrix not separately verified. |
| P8 | Release during ramp, steady travel and deceleration; abrupt faults | Ordinary release uses50ms taper from the applied duty, including below minimum PWM. Hard fault takes priority. Scope cutoff and check PSU remains available. | User reports taper timings fine2026-12-06. No new captures/timing numbers supplied; retain this as user hardware validation. |

## USB/GUI checks (previous priority6)

| ID | Test | Required observation | Result |
| --- | --- | --- | --- |
| U1 | Idle STATUS and live telemetry during local touchscreen use | Correct height/current validity/presets/state; record any timeout with opcode/sequence, firmware/GUI commits and activity. |600 consecutive95ms STATUS polls and basic live telemetry previously passed |
| U2 | Held GUI Raise/Lower, release, focus loss/minimise | Accepted manual motion stops on release/focus loss. No queued/automatic movement retry. | User PASS: manual Raise/Lower stops on release and loss of focus. Held-mouse jog minimise not exercised: user cannot minimise while maintaining that press. Hide/minimise handler remains offline-tested, not hardware-failed; queued-command cases not separately verified. |
| U3 | GUI M1–M3, focus loss/minimise, explicit STOP and GUI close | Presets continue while inactive/minimised; explicit STOP/close stops. Arrival melody plays once; cleanup waits for sound. | User PASS: M1-M3 continues on loss of focus; GUI Stop works; closing GUI stops movement and reopening does not restart it. User also confirms preset travel continues while minimised. User confirms preset arrival melody plays once (GUI sound cleanup hardware PASS). |
| U4 | Stop keepalives with connection still open, then unplug/suspend | Stale session cannot renew/resume. USB expiry300ms invokes normal user stop; allow its50ms taper. Physical link loss also revokes control. Reconnect requires fresh acquisition. | User PASS for preset stop on cable removal and no resumption on reconnect. Previous GUI required restart (reopening restores controls); new GUI3b19f73/513b15f hardware PASS: status/controls recover automatically and motion stays stopped until a fresh command. User also reports desk stops after the requested GUI SIGSTOP (USB kept connected), supporting keepalive-loss stop. User confirms after SIGCONT: movement stays stopped, status/controls recover and a fresh command works. Exact300ms expiry/50ms taper timing and host suspend remain unverified. |
| U5 | Local raw touch during GUI-controlled movement | Stops remote motion; whole stop contact is consumed before permitting a fresh local command. | User PASS: physical touch stops GUI preset travel; held Raise/Lower contact stays stopped; releasing and pressing again permits local movement. No stop latency measured. |
| U6 | GUI acquisition while settings, calibration, diagnostic motor tests or watchdog recovery are open | Remains unavailable; read-only status cannot grant motion ownership or acknowledge the local watchdog notice. | User PASS for requested board menu test: GUI movement unavailable in menu, restored on returning Home. Exact pages not specified; diagnostic motor test and watchdog recovery acquisition not separately verified. |
| U7 | Open GUI while saver is already running; connected idle; then close GUI | Display wakes, controls return only when Home is ready; DTR keeps display awake, closing restarts saver timeout. | User PASS2026-12-06: GUI interrupts/wakes active screensaver. Closing GUI and subsequent saver-timeout behaviour not separately reported. |
| U8 | Lower at Min / Raise at Max, sound ON/OFF and explicit STOP during melody | Outward motion is refused; Invalid once if permitted. No early automatic cleanup cancels sound; explicit STOP still cancels immediately. | User confirms GUI Lower at Min plays the prohibited-action sound. Raise at Max, sound OFF, repeat count and explicit STOP during melody not separately verified. |
| U9 | Repeated ACQUIRE/start/stop and starts spanning NVM journal rollover | No repeat of ownership-redraw JOG timeout; dirty marker precedes drive. Measure actual flash latency against GUI75ms deadline. Aborted/uncertain delivery never retries automatically. | Timing fix basic movement confirmed; rollover/latency matrix not run |
| U10 | KDE launcher, running icon and pinning | Correct desk icon; one matching taskbar application entry; normal live operation after menu launch. | Installer/Qt offscreen tested; KDE presentation not run |

Existing firmware uses a one-slot command mailbox and retains replies through the
CDC data/ZLP completion. Preserve the one-outstanding-request rule. Do not extend
its300ms lease or add motion retries to mask a timing issue. GUI idle STATUS can
recover independently; errors during uncertain movement cancel/close instead.

## Additional persistence observation — 2026-12-06

User confirms saved height returns without movement after the requested normal
power cycle with motor stopped and about1second allowed for checkpointing.
Record clean stopped-height persistence as user-reported hardware PASS. This is
not W6's watchdog-specific clean checkpoint/notice test, dirty interrupted-move
recovery, or power interruption during journal rollover.

## First-release boundary

Encoder operation is the primary validation target. Timed mode remains usable
but marked TIMED (DEV) / under development: calibration, profile lockout and
protections remain active; load-dependent accuracy/accumulated drift tests are
low priority for this release. Later automatic timed recalibration is backlog
work: explicit user acceptance before moving to both physical endpoint switches,
full supervision, stop/cancel and review/save. No autonomous traversal on boot,
a fault reset or watchdog reset is implemented.

## Sound and screensaver validation scope

Current shared-duty range is1..50%, with0.1..8.0 A independent sound current.
User confirms20% operation and reboot persistence,8-A selection availability,
30% five-repeat operation, Values-coloured screensaver and GUI wake. Offline
suites cover menu navigation, save/cancel, old-record migration, full duty range,
waveform/current safety and all saver colour roles. Menu layout, every migration
path and every sound-duty combination are not claimed individually hardware-tested.
Defaults remain4%/3A; existing protection gates remain enabled.

## Setup-specific sound bench history

The user's PSU can trip at40% and50% sound duty;30% completed five repetitions.
Per user decision this is specific to that hardware combination and is not a
release limitation or blocker. Detailed findings remain in PROJECT_HANDOVER.md
and SESSION_STATE.md. No firmware change or test rerun is made for this note.
