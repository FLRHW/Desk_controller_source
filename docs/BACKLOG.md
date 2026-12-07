# Project backlog

Updated: 2026-12-06. Firmware: FLRHW/Desk_controller_source (`driver`). Hardware:
FLRHW/Desk_controller. Statuses distinguish implemented/offline-tested work from pending requests;
new features are not hardware-validated unless explicitly recorded. IDs are references, not priorities; no implementation order
has been agreed. Keep this list and the handover documents current as work advances.

| ID | Area | Requested change | Scope / decisions still needed | Status |
| --- | --- | --- | --- | --- |
| FW-25 | Firmware / manual-motion diagnostics | Detect and warn about encoder/motor direction mismatch during manual Raise/Lower | User2026-12-07: reversed encoder setting allows physical Raise while displayed height decreases; similar manual mismatch with reversed motor configuration. Presets already stop WRONG DIRECTION in both hardware trials. Decide warning-only versus stop/latch, displacement threshold and calibration/unreferenced-motion policy before implementation. | Requested / pending design; no manual mismatch warning implemented |
| FW-23 | Firmware / sound settings | Raise selectable sound-current maximum to8A | Independent0.1..8.0 A in0.1-A steps; preserve saved/default limit. User confirms8-A setting availability. Now under UI -> Sounds -> Max current (88d8eb76). | Implemented /66 suites + ARM14;8-A availability hardware-confirmed, new menu pending |
| FW-24 | Firmware / sound settings | Shared sound duty and Sounds submenu | Shared1..50% in1% steps, default4%; UI -> Sounds has ON/OFF, Max current and Duty, unused fourth position. Preserve old20%/8A record; v22 unchanged. User confirms20% sounds/persistence. 88d8eb76. | Implemented /66 suites + ARM14;20% persistence and30% five-repeat hardware PASS;40/50% PSU trips retained as setup-specific bench history, not a release limitation |
| FW-19 | Firmware / recovery | Independent hardware watchdog | Two-second nominal IWDG, early OFF GPIO/start before clock waits, foreground plus completed safety-tick refresh, local reset acknowledgement and unchanged position/session protections. See WATCHDOG.md and RELEASE_VALIDATION.md. | Implemented /65 offline suites + ARM14 build; user hardware PASS: halt/reset/notice, low pins and normal operation; remaining cases in RELEASE_VALIDATION.md |
| FW-20 | Firmware / robustness | Bounded peripheral wait audit | Replace indefinite SPI/ADC/clock waits with bounded failure/stop paths where appropriate; IWDG currently provides last-resort recovery. User requested explanation; not implemented in this delivery. | Planned |
| FW-21 | Firmware / persistence | Power-loss recovery policy | Re-reference/recalibrate height after interrupted movement is acceptable. Dirty-marker policy retained; separate single-page rollover loss of settings/calibration remains documented. No two-page redesign or NVM change now. | Existing recovery retained; user hardware PASS2026-12-06: interrupted power gives CHECK HEIGHT and no movement resumes |
| FW-22 | Firmware / timed mode | User-approved automatic timed recalibration | Future explicit Start/acceptance before supervised traversal to both physical end switches, with stop/cancel/fault handling and result review/save. No autonomous motion on boot/reset. Profile/sequence details to agree before implementation. Existing guided method retained. | Backlog / low priority |
| VAL-01 | Firmware + GUI / release | Motor protection and USB/GUI bench validation | User approved proceeding with former priorities4 and6. Offline regressions rerun; RELEASE_VALIDATION.md supplies W/P/U test IDs, expected results and honest pending hardware fields. Board measurements/user observations still required. | Prepared / hardware checks pending |
| UI-39 | Firmware / screensaver colour | Draw screensavers using configured Values colour | Implemented e4347a01: all four animations use Values; preserve black-to-white visibility fallback/tails/wake/timing. | Implemented /66 host suites + ARM14; user hardware PASS2026-12-06: intended Values colour |
| UI-38 | Firmware / timed UI | Physical bounds, explicit calibration save, preset status overlap | Min/Max hints and validation use active learned endpoints; endpoint entry independent of old calibration. Continue validates all adjustments; final timed review has Cancel/Save. Home status replaces ESTIMATED during preset travel; switch fault named explicitly. Source133711c8;53 suites and ARM link pass. | Implemented / offline-tested; new UI hardware pending |
| BUILD-02 | Firmware / memory | Fit the full image with GCC 14.3.1 | User ST build overflowed2168B; upstream ARM build reproduced2252B. Lossless font row dictionary/RLE expanded once into RAM fixes fit with both modes/USB retained. Current GCC14 FLASH62932B,556 free; RAM25008B.66 suites and ARM14 build pass; prior ARM13 results are historical; hardware pending. | Implemented / offline and ARM verified |
| REPO-02 | Project / build metadata | Rename project Desk_controller and consolidate debug launcher | Renamed project/IOC/build outputs, repaired StrobeHMI workspace references and relative linker path; current Touch Debug (1) launcher retained under new name, obsolete Strobe launcher/stale active Touch binaries removed. Five targeted suites and actual ARM link pass, memory unchanged; local CubeIDE check pending. | Implemented / offline and ARM verified |
| REPO-01 | Repository / continuity | Move desk firmware from Touch | Imported complete driver and beep histories; main/driver working tree uses current firmware at root. Canonical links and handover/state updated; source/build inputs unchanged. Original destination revision retained in history/legacy dev. | Complete / Git integrity and tree equivalence verified |
| USB-01 | Firmware / PC remote | Home controls/status over USB | DT v1 fixed binary CDC; Home-only sessions,300ms keepalive lease, local priority, existing board motion/NVM/protection logic; settings read-only. Codec and read-only probe included.62 suites/actual ARM14 build; user reports GUI jog/presets work after the ACQUIRE repaint fix. DTR wake/keep-awake fixes saver-disabled controls; that new behavior needs bench testing. | Implemented / offline-tested; saver fix hardware pending |
| USB-02 | Firmware + separate PC GUI |1:1 settings/calibration parity | GUI is in FLRHW/Desk_controller_GUI and developed in the same conversation. Current GUI scope is Home only; broader parity is optional future work. Add explicit board-side settings draft/validate/commit and guided-calibration actions in stages; setting reference, theme/palette/contact options also remain local-only for now. No PC-side duplicate motion logic. | Planned |
| BUILD-01 | Firmware / memory | Optional encoder-only and timed-only variants | User offered variants if needed; no selection/implementation yet. Shared sources/build-time mode selection would reclaim mode-specific logic/teach UI. The pre-font GCC13 build had84B free and GCC14 overflowed. Current full image has640B free on GCC14; evaluate variants before further growth. Keep both variants tested if introduced; mode changes would require reflashing. | Discussed / planned decision |
| UI-01 | Firmware / UI | Revamp settings menu | User agrees to UI, Calibration, Motion control and Height presets as root groups, Diagnostics inside Motion control, a grouping layer inside motion, and separate physical/operating limits. Reviewed hierarchy is now implemented around existing functions, with explicit NOT IMPLEMENTED entries. Design preview remains richer than firmware. See SESSION_STATE.md. | Implemented / offline-tested; hardware pending |
| FW-01 | Firmware / motor protection | Add current envelope | Independent Raise/Lower3-stage constant ceilings; user-defined I1/T1,I2/T2,I3,0..5000ms absolute times; Point1 Unlimited and separate explicit clipping permission.250us timer-paced acquisition,4-sample cutoff, no old40ms ordinary delay. v18 migration preserves old settings with exceptions OFF. See CURRENT_ENVELOPES.md. | Implemented /35 suites + ARM-linked; user reports envelope tested/validated2026-12-06 |
| FW-02 | Firmware / motion | Add speed ramp-up | Ramp up time: 0–5 s in 0.1 s steps, applying to every motion start (M1/M2/M3 and held Lower/Raise); zero disables it. Implemented linear zero-to-cruise PWM, min(time ramp, preset decel), no startup floor, current/lease retained; progress timer starts after deliberate ramp. Default off. | Implemented / offline-tested; hardware pending |
| HW-01 | Hardware revision | Add TVS diode across motor terminals | Review motor-terminal transient protection and select TVS type, ratings and placement for the reversible drive. Part and implementation are not yet selected. | Planned |
| HW-02 | Hardware revision / travel limits | Add relays and diodes activated by end-of-travel switches | Define switch/relay/diode wiring and direction-dependent stop/recovery behaviour, including reversing away from a reached limit and relevant failure states. | Planned |
| FW-03 | Firmware / commissioning | Add height calibration | Two-point teach procedure specified on 2026-11-28: jog to the lowest position with Lower/Raise, enter measured height; jog to the highest position with the same controls, enter measured height; derive counts/cm from the encoder-count and height differences. Review preserves valid limits/presets and requires explicit corrections. Physical travel/learned scale/active source persisted separately. See FW-03 details below. | Implemented / offline-tested; hardware pending |
| UI-02 | Firmware / fault handling | Change UI behaviour upon reaching current limit | Agree displayed feedback, motion response, acknowledgement and recovery/retry behaviour. Current firmware stops/latches protection faults. Coordinate recovery with UI-05 (3-second on-screen reset); current-limit-specific feedback and response remain to be agreed. | Planned |
| FW-04 | Firmware / motor notifications | Generate beeps using the motor as a speaker | Selectively integrated accepted Invalid/Fault/Save/Target tables from beep5861c76d. Non-blocking PWM2 waveform, native tagged ADC IRQ, ownership/current/limits/encoder/reference gates. Operating Min/Max do not gate audio (FW-10); normal travel limits remain. All latched motor faults suppress excitation; unused Fault motif/request removed in e4347a01, wire ID1 reserved. Persistent ON/OFF tile added in f21dc660; old diagnostic page/counters removed from production. See SOUND_INTEGRATION.md. | Bench parameters accepted / production audible playback user-confirmed;33 suites + ARM-linked; detailed safety/event bench checks pending |
| UI-03 | Firmware / live display | Update home-screen height during held Lift/Lower | Reported: height does not update while a manual movement button is held. Desired: continuously update encoder-derived height during manual motion without flicker or compromising fresh touch sampling, stop response or command lease. | Implemented / offline-tested; hardware pending |
| UI-04 | Firmware / preset UI | Keep the home screen visible during M1/M2/M3 moves | Reported: a preset switches to a completely different screen. Desired: retain the home layout/live height; additional status such as "Moving to M2" is acceptable. Preserve an immediately available movement-cancel action. | Implemented / offline-tested; hardware pending |
| UI-05 | Firmware / fault recovery | Add a Reset button held for 3 seconds | Reported: fault messages request RESET with no on-screen recovery. Desired: display a Reset button; a continuous 3-second hold resets the fault/control state and permits further movement without needing a power cycle. Implemented for healthy-sensor software motor faults; clock/emergency or unhealthy ADC/encoder refuse reset; keep outputs stopped during reset, retain appropriate settings/reference, and require a fresh movement command rather than resuming the old one. Coordinate with UI-02. | Implemented / offline-tested; hardware pending |
| FW-05 | Firmware / motion settings | Make maximum run time configurable | Implemented full-span reference time for presets, 1–3600 s in whole seconds, default 120; user selected scope. Persisted in v14; older settings default to 120. Tick cutoff and manual exclusion tested. v17 applies proportional budget/margin/overhead (FW-09); independent progress guard remains. | Implemented / offline-tested; user hardware PASS2026-12-06: reduced maximum causes run-time fault |
| FW-06 | Firmware / operating mode | Support operation without an encoder | Implemented in afd0728c: saved mode, profile-first held calibration, two preliminary/two full-profile legs, directional duty integrals, estimated presets, stale-position consent and persistent profile lockout. TIMED_MODE_PROPOSAL.md is now the guide. First release is explicitly under development (TIMED (DEV) / GUI under development); accuracy validation is low priority. Automatic recalibration is FW-22 backlog work. | Implemented /49 suites + ARM-linked; hardware pending |
| UI-06 | Firmware / calibration display | Remove value flicker during height calibration | Cached unchanged values; changed glyphs paint backgrounds without pre-clear; review page only redraws after actions. User report was on earlier firmware. | Implemented / offline-tested; hardware pending |
| UI-07 | Firmware / calibration review | Show entered endpoint heights alongside counts/cm | Review now shows Low/High, counts/cm, configured Min/Max and all presets plus validation result. Original73cm/75cm case remains unconfirmed; no separate validator defect found. | Implemented / offline-tested; hardware pending |
| FW-07 | Firmware / motion | Decelerate near configured height limits | Implemented: apply existing distance-based linear deceleration and minimum approach PWM near Min height when lowering and Max height when raising, including held controls, not only M1–M3 moves. Stop at the configured bound despite the PWM floor; release/touch stops now use FW-14; hard faults remain immediate; overcurrent uses FW-13. Move-away commands must not be slowed by the limit behind them. Combine with startup ramp and preset-target deceleration using the most restrictive duty. Requires a valid height reference; do not invent position or change teaching's explicit software-bound bypass. | Implemented / offline-tested; hardware pending |
| UI-08 | Firmware / menu | Move Current height to Calibration overrides | Set current height is on the Overrides bottom-left tile; original independent NVM reference action preserved. Results is bottom-left; the unused calibration tile stays blank. Set current height remains under Overrides. | Implemented / offline-tested; hardware pending |
| UI-09 | Firmware / menu | Swap directional current envelope tiles | Implemented: Lower envelope top-left, Raise envelope top-right; preserve each direction's Point 3 settings and existing protection mapping. | Implemented / offline-tested; hardware pending |
| FW-08 | Firmware / travel protection | Limit-switch support | PA9 BOT/PA10 TOP, directional stop/retreat, first-sample assertion and 20ms stable release, no bounce-held restart; active during teaching/presets/unreferenced motion. Directions has independent role swap and NO/NC contact toggle. Live diagnostics and v16 migration; external relay/diode hardware still pending. | Implemented / offline-tested; hardware pending |
| UI-10 | Firmware / screensaver | Time travel and OFF timeout | Blank/type 0 replaced with integer radial star streaks; former ID 0 retained intentionally.0 disables, otherwise 10–300 s/default 60 s. ARM flash 61180/63488B; animation delta 192B, no framebuffer/per-star RAM. Wake consumption retained. | Implemented / offline-tested + ARM-linked; hardware pending |
| UI-11 | Firmware / menu titles | Consolidate screen names | COLOURS, THEME, SCREENSAVER TIME/TYPE; CALIBRATION RESULTS/ADJUST, LOW/HIGH POSITION, RAISE/LOWER POINT 3 preserve context without ancestor prefixes. | Implemented / offline-tested; hardware pending |
| FW-09 | Firmware / motion supervision | Proportional preset runtime | Full-time 1–3600 s/default 120 refers to configured Max-Min. Actual count-distance ratio*full time*1.10 rounded up to ms, plus ramp once; clock starts after actual setup/reversal. Per-move budget latched; separate guards retained, no manual timeout added. Short/fractional/overtravel/reversal/ramp/wrap tests pass. | Implemented / offline-tested; runtime fault occurrence hardware-confirmed2026-12-06, proportional timing not separately measured |
| UI-12 | Firmware / calibration overrides | One four-tile page | Encoder/Restore cal top row, Set current height bottom-left, blank bottom-right. Encoder tile CAL/MAN only; numeric cnt/cm in editor. NO CAL when no learned record. No pagination; reference/draft/Restore semantics retained. | Implemented / offline-tested; hardware pending |
| UI-13 | Firmware / Motor test | Height-unit overlap | Numeric start stays x110; HEIGHT labelx14, cmx286. Height value/tail bounded at x275 so refresh cannot erase unit; negative/unknown values tested. | Implemented / offline-tested; hardware pending |
| UI-14 | Firmware / diagnostics | Consolidate Motor and Encoder tests | Only title differed in source. One Motor test retains motor/current/height/PWM and encoder counts/A/B/x4/status, passive observation and held Lower/Raise. Former Encoder tile empty; other diagnostic positions retained. | Implemented / offline-tested; hardware pending |
| UI-15 | Firmware / fault acknowledgement | Reset inside Fault / Reset diagnostic | Continuous3-s valid held button, same health gates as Home, immediate hide on success, consume release and require fresh command. Failed reset stays available with RESET BLOCKED. No fault shows status/Back only. | Implemented / offline-tested; hardware pending |
| UI-16 | Firmware / home layout | Raise TOUCH TO STOP hint 5 pixels | Preset home hint y130->125; manual stop and preset touch-cancel behavior unchanged. | Implemented / offline-tested; hardware pending |
| MEM-01 | Firmware / font | Keep printable ASCII only | 95 original glyphs32..126 plus safe question-mark fallback in all renderers. Saves7388 FLASH, USB explicitly retained. ARM image53792/63488; RAM unchanged. | Implemented /27 host suites + ARM-linked; hardware pending |
| UI-17 | Firmware / preset editor | Display configured height limits for M1/M2/M3 | Replace fixed displayed 0–180 cm with actual configured Min/Max height, inclusive; verify all three editors after changing limits and keep displayed range consistent with validation. | Implemented /28 host suites + ARM-linked; hardware pending |
| UI-18 | Firmware / encoder override | Correct warning navigation | Keep EDIT WILL CLEAR HEIGHT. BACK returns exactly one menu level without entering editor or changing calibration/height; separate PROCEED enters override editor. Preserve existing draft/save semantics and consume touch release. | Implemented /28 host suites + ARM-linked; hardware pending |
| UI-19 | Firmware / touch UI | Eliminate blink on touches outside tiles | Investigate background and near-edge touches, hit-testing and unnecessary redraws. Touch outside actionable tile must not cause visible blink, navigation or tile feedback; retain valid tile feedback and safety-critical touch-to-stop/wake behavior. | Implemented /28 host suites + ARM-linked; hardware pending |
| UI-21 | Firmware / direct settings tiles | Cycle Theme, Saver Type and Mode in place | Theme/Type retain draft Save/Cancel behaviour. Mode is now a real saved Encoder/Timed toggle, superseding the former preview; timed commissioning and position reference required. | Implemented /49 suites + ARM-linked; timed hardware pending |
| UI-20 | Firmware / calibration overrides | Clarify RESTORE CAL behavior | Verify implementation against handover: restore learned encoder scale into draft (CAL rather than MAN), not touch calibration or absolute height; changed scale on Save clears height, requiring measured current height. NO CAL when no learned calibration. User asks what it does; no behavior change requested. | Review / explanation only |
| UI-22 | Firmware / UI | Preset editor unit spacing | M1/M2/M3 height editors: place cm close to the entered number with a readable single-space gap (e.g. 105 cm), rather than a fixed distant unit column; accommodate changing digit counts. | Implemented /29 host suites + ARM-linked; hardware pending |
| UI-23 | Firmware / UI | Colour picker sample removal | Remove the persistent top-right 123 sample from every UI colour-selection screen, regardless of which object/role is selected. | Implemented /29 host suites + ARM-linked; hardware pending |
| UI-24 | Firmware / UI | Screensaver time value and unit | Draw the entire time value plus unit (e.g. 60 s) in Values colour; right-align the complete string at the current numeric-only right edge (x232), matching the Type value above. Preserve 0/OFF semantics. | Implemented /29 host suites + ARM-linked; hardware pending |
| UI-25 | Firmware / UI | Height-limit unit colour | In Height limits, draw cm in Values colour alongside the numeric Min/Max values; preserve label Text colour and existing geometry unless required for legibility. | Implemented /29 host suites + ARM-linked; hardware pending |
| UI-26 | Firmware / UI | Motor test value styling | Move HEIGHT cm close to its number and use Values colour for the unit. Keep PWM in Text colour; draw the rest of that status line (e.g. OFF 0% ENC IDLE) in Values colour. Preserve live updates and prevent overlap/stale trailing glyphs. | Implemented /29 host suites + ARM-linked; hardware pending |
| UI-27 | Firmware / UI | Limit-switch diagnostic value colour | Use Values colour for the contact-behaviour description (e.g. NO . GND=STOP) and mapping value (e.g. NORMAL), including their alternative states; labels remain Text colour. No switch logic change. | Implemented /29 host suites + ARM-linked; hardware pending |
| UI-28 | Firmware / UI | Diagnostics tile placement | Move Fault / Reset to top-right. Keep Motor test top-left and Limit switches bottom-left; bottom-right becomes blank/non-interactive. Preserve held reset behaviour. | Implemented /29 host suites + ARM-linked; hardware pending |
| UI-29 | Firmware / UI | Calibration tile placement | Move Results to bottom-left. Keep Height top-left and Touch screen top-right; bottom-right becomes blank/non-interactive. | Implemented /29 host suites + ARM-linked; hardware pending |
| UI-30 | Firmware / UI | Calibration Results provenance colour | Draw CALIBRATED in Values colour within Results (the ACTIVE label remains Text colour); preserve provenance semantics. | Implemented /29 host suites + ARM-linked; hardware pending |
| UI-31 | Firmware / UI | Numeric editor colour/spacing consistency | In every numeric-entry screen, draw both the entered figure and its unit in Values colour (including initially selected/replacement text); place the unit after a readable single-space gap. Cover M1/M2/M3, Screensaver time, Lower/Raise speed, Min/Max height and all other figure-entry screens, including scale/current/decel/ramp/runtime/current-height/teaching entry. Keep selected-input replacement semantics, validation and button feedback unchanged. | Implemented /30 host suites + ARM-linked; hardware pending |
| UI-32 | Firmware / UI | Limit-switch labels and value alignment | Add missing colons: LOWER: and UPPER:, consistent with CONTACT: and MAPPING:. Align the left edge of CLEAR/ACTIVE with NORMAL/SWAPPED and the contact-behaviour values (currently x107). Preserve Text labels and Values-coloured results; no switch logic changes. | Implemented /30 host suites + ARM-linked; hardware pending |
| UI-33 | Firmware / UI | Calibration Results layout | Use LOW: 73 cm; HIGH: 118 cm; Scale: 3624.78 cnt/cm; Active: Calibrated (example values). Consistent row spacing, common left edge for figures/status, labels including colon in Text colour and figures/status/units in Values colour. Retain two-decimal counts/cm display (e.g. 3624.78), stored 0.01 precision and existing motor calculations; user clarified the integer example was a typo. Active can also show Manual override; preserve no-calibration notice. Explain learned-versus-active scale distinction. | Implemented /30 host suites + ARM-linked; hardware pending |
| UI-34 | Firmware / screensaver wake | Restore Calibration Results after screensaver | Hardware report: saver runs while Results is open; wake touch leaves an apparently frozen saver frame. Old source drew Results once before its input loop and ignored wake invalidation. Implemented wake redraw in Results and height-calibration intro, consuming wake contact without invalid-touch blink or draft/navigation loss. Repeated two-cycle wake tests in both screens/all savers/both themes pass, with no accidental Back/Next or flash writes. | Implemented /30 host suites + ARM-linked; hardware pending |
| UI-35 | Firmware / sound diagnostics | Explain silent notifications | Original M1=Min silence was explained by the former software-height gate; user superseded that gate in FW-10. The reason/counter diagnostic was subsequently removed in f21dc660 at user request; UI/Sounds is now a persistent ON/OFF toggle. Historical tests displayed Event/Result and cumulative Done/Clips/Notes. HMI tests reproduce both boundary cases and successful interior playback/status wake; protection unchanged. Exact flashed SHA not supplied; audible production playback/new status still hardware-pending. | Implemented /33 suites + ARM-linked; hardware pending |
| FW-10 | Firmware / sound eligibility | Allow notifications at operating Min/Max | User reports accepted motifs do not move the motor and Min is conservative. Remove software-height audio suppression; retain actual physical switch/current/ADC/encoder/fault/ownership gates. Normal outward travel/deceleration/limits unchanged. HMI confirms Invalid/Target DONE at M1=Min; scheduler checks both endpoints and blocked outward travel. | Implemented /33 suites + ARM-linked; hardware pending |

| FW-11 | Hardware investigation | Brick shutdown around inrush cutoff | With delivery42c32d7 user reports PSU no longer shuts down;500us/div,1MSa/s CS/rail capture shows decreasing CS before OFF and rail remaining near20V in frame. Combined620ohm/taper update mitigates reported trial. Protection mechanism unproven; repeat directions/load/reset-retry. | Mitigated in reported hardware trial / broader validation pending |
| FW-12 | Firmware / hardware matching | Update current conversion for fitted620ohm resistor | Shared motion/display/sound conversion now620ohm; raw1000 ->2002mA. Existing amp settings unchanged, correcting old24.4% underread/~32.3% excess physical thresholds. No NVM change. Diagnostic ADC-pin protection remains HW-03. | Implemented /37 suites + ARM-linked; hardware pending |
| FW-13 | Firmware / current cutoff | Fixed1ms linear PWM decrease on ordinary overcurrent | Immediate fault latch, then75/50/25/0% of initial duty in250us steps. Continue ADC; preload-safe PWM updates. Explicit hard Stop/emergency/limits/clip/acquisition faults abort immediately; user release preserves the shorter1ms taper.2ms missed-IRQ backstop. Sound protection stays immediate. User reports brick no longer trips on updated firmware; exact PWM timing not independently captured. | Implemented /37 suites + ARM-linked; no-brick-trip result and user-declared taper timing PASS2026-12-06 |
| FW-14 | Firmware / stop behaviour |50ms PWM taper for release/touch/runtime | Raise/Lower release (including test/teaching jog), preset touch cancellation and maximum-runtime expiry taper in200x250us steps. Repeated polls do not restart; runtime latches immediately; ADC/encoder/height/target guards retained. Overcurrent escalates to1ms from reduced duty; hard faults remain immediate. UI waits for physical OFF before flash. No new NVM fields. | Implemented /39 suites + ARM-linked; user reports taper timings fine2026-12-06 |
| FW-15 | Firmware / current settings | Raise configurable maximum to8 A | Both Raise/Lower envelope points and steady-state limits:0.1-A steps, ceiling8.0 A instead of5.0 A. Implemented after user go-ahead in46025bff; all six parser/editor/validation paths and flash round-trip tested. Saved/default limits unchanged; sound cap remains3 A. | Implemented /41 suites + ARM-linked;8-A availability hardware-confirmed2026-12-01; threshold accuracy pending |
| UI-36 | Firmware / reset feedback | Highlight held Fault / Reset button | User observed no highlight during3-second reset hold. Now uses Highlights colour while validly held; clears on early release/drag-off/invalid contact. Reset/hide immediately at3 seconds on success, preserve blocked-reset and existing safety gates. | Reset highlight hardware-confirmed2026-12-01; interruption/health-gate edge cases remain offline-tested |
| FW-16 | Firmware / fault diagnostics | Envelope trip snapshot | Retain direction, point, elapsed ms, triggering4-sample mean and selected ceiling for ordinary overcurrent. ADC clipping shows ADC CLIP instead of a numeric estimate. Fault / Reset displays snapshot, retains after Reset until next fault/reboot; not a persisted waveform recorder. | Implemented /41 suites + ARM-linked; hardware pending |
| FW-17 | Firmware / sound feedback | Prohibited outward movement at configured height bounds | Held Raise at/above Max or Lower at/below Min plays Invalid once after30ms stable release, respects Sounds OFF and audio gates. Common manual path; teaching excluded. New press may notify again. | Implemented /41 suites + ARM-linked; hardware pending |
| FW-18 | Firmware / sound protection | Separate single sound current ceiling | Independent0.1–8.0 A setting, default3 A (extended e4347a01), in Current envelope; Sounds remains toggle. Replaces shared Point3 gate. v21 migration preserves motion/timed data. | Implemented /51 suites + ARM-linked; new8-A ceiling hardware pending |
| UI-37 | Firmware / fault evidence | Show sound overcurrent source/details | User saw melody then OVERCURRENT with blank detail rows at Min. Audio trips lacked motion snapshots; now capture melody/note, note elapsed, triggering mean/limit or ADC CLIP/NO DATA; retain across Reset. | Report reproduced offline /51 suites + ARM-linked; hardware pending |

## Timed mode delivery2026-12-01

FW-06 is implemented in afd0728c, with49 passing suites and an actual ARM LTO link.
Profile-first held calibration, initial model/complete-profile verification,
separate directional integrals, saved estimate/stale warning and mandatory profile
recalibration lockout are production code. Working switches and intermediate
height accuracy still need hardware validation. USB retained. See current
handover/state and TIMED_MODE_PROPOSAL.md for actual flow and v20 migration.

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

## Hardware feedback and timed draft2026-12-01

User confirms8-A setting availability and Reset highlighting; envelope seems to
work in observed operation, without a full per-stage electrical/timing validation.
Physical limit switches remain explicitly untested. Timed mode decisions/proposed
workflow are in [TIMED_MODE_PROPOSAL.md](TIMED_MODE_PROPOSAL.md): draft only,
not firmware. Fixed calibrated cruise speeds must still retain ramp/deceleration;
interrupted motion offers stale saved height with warning rather than forcing homing.

## FW-03: two-point height calibration requirements

Specified and subsequently authorized by the user on 2026-11-28. **Implemented and
offline-tested; hardware validation pending.** Current decisions below supersede
the original open questions.

1. Prompt the user to move to the **lowest limit position**, providing both
   **Lower** and **Raise** controls so the position can be adjusted either way.
   This is user-positioned teaching, not an automatic drive into an end stop.
2. Once satisfied, the user enters the measured height for that position,
   `H_low`. With movement stopped, capture the corresponding encoder count,
   `C_low`, when the position/height is confirmed.
3. Prompt the user to move to the **highest position**, again providing Lower
   and Raise controls and continuously tracking encoder counts between points.
4. Once satisfied, the user enters the measured height, `H_high`; capture the
   corresponding stopped encoder count, `C_high`, on confirmation.
5. Calculate the encoder-to-height scale from the two measurements:

   `counts_per_cm = abs(C_high - C_low) / (H_high - H_low)`

   For subsequent height conversion, the signed two-point relationship is:

   `height_cm = H_low + (count - C_low) * (H_high - H_low) / (C_high - C_low)`

   Use the existing decoded x4 encoder counts consistently; do not multiply
   their difference by four again. Retain the sign for polarity verification.
   Confirm/store the calculated scale and resulting absolute height reference
   so commissioning does not require manually calculating counts/cm.

Implemented decisions:

- Whole-cm endpoints 0–180, high>low, increasing signed decoded counts and same
  healthy epoch. Round counts/cm to0.01, within 0.10–1,000,000.00. Negative count
  delta is rejected; cancel and change Encoder direction rather than auto-flip.
- Endpoint must remain still 300 ms, unchanged through height entry and Next.
- Explicit held teaching bypasses software bounds; current/lease/release protection
  retained. No automatic end-stop seeking or firmware limit-switch support added.
- Keep valid existing operating height limits/presets, require correction of invalid
  ones using review ADJUST. Physical taught travel is stored independently.
- Cancel/fault retains learned calibration; old height invalidated before jog.
  Save commits learned data first with unknown height, then a count-anchored
  stopped high-height reference/checkpoint. Existing single-page rollover caveat.
- Results and CAL/MAN/Restore implemented. Manual override preserves learned scale;
  changed active scale invalidates height on Save.

## FW-06: encoder-free timed-height operating mode

Requested on2026-11-28; implemented2026-12-01 in afd0728c. **49 suites + ARM-linked; hardware pending.**
The latest handover and TIMED_MODE_PROPOSAL.md supersede the original planning
notes below; the model remains an approximation pending bench measurements.

- Firmware must be usable with no encoder fitted. Height/preset movement uses
  elapsed movement time rather than encoder counts; limit switches provide the
  requested end-of-travel protection. Coordinate switch/relay/diode hardware
  with HW-02 rather than treating inferred time as a physical end stop.
- Calibration moves between the lower and upper extremes while measuring travel
  time. Associate that travel with the physical height span; consider recording
  separate raising/lowering times. Guided held controls are now selected; see TIMED_MODE_PROPOSAL.md for the
  proposed endpoint/traverse sequence, still awaiting review.
- Estimate intermediate height and time needed for a target from that calibration.
  Review effects of speed settings, ramp-up/deceleration, load and supply changes
  on the timing model and its uncertainty; calibration at one duty is not assumed
  valid for all motion profiles.
- Consider occasional prompts to repeat full-travel calibration. Trigger/interval,
  how an endpoint re-establishes the reference, and saved timing/reference data
  remain to be agreed.
- Define mode selection and encoder-loss behaviour explicitly. Review mode-specific
  progress checks (the current 1-s encoder-progress guard cannot be used unchanged)
  and how existing current/command-freshness safeguards coexist with the requested
  limit-switch-based protection. This backlog entry does not disable any safeguards.

The UI must accommodate encoder-based and timed height calibration; see
[UI_MENU_PROPOSAL.md](UI_MENU_PROPOSAL.md). Decide that structure before firmware work.

## Issue evidence and scope

The four issues above were reported by the user on 2026-11-28 on the latest
revision; the exact flashed commit was not supplied. Inspection of the current
firmware baseline confirms stopped-only main-height refresh, a separate preset
screen, reset-required protection messages without an on-screen reset control,
and originally a fixed 120000-ms preset runtime (now configurable; see FW-05). The separate no-progress timeout is
1000 ms; it is not the same as maximum run time. Their status is recorded in the table; live height, retained home, on-screen
reset and configurable runtime have since been implemented/offline-tested. The requested reset is control/fault-state recovery, not an
assumption that a full MCU reboot or automatic movement restart is required.

## Existing features and boundaries

The current code already has separate raise/lower current shutdown thresholds,
manual height entry, decoded encoder scale, persisted stopped height, preset
moves, distance-based deceleration and minimum approach PWM. Guided calibration, linear startup ramp and held fault reset are now
implemented/offline-tested. Full stepped current envelopes are implemented/offline-tested; hardware validation pending. Existing protection behaviour remains in force until explicitly changed.

Hardware items belong to the next revision of FLRHW/Desk_controller. Recording
them here does not mean its schematic, PCB or fitted board has been modified.
Track associated hardware commits and bench results here when that work starts.

For current implementation and evidence, see [PROJECT_HANDOVER.md](PROJECT_HANDOVER.md)
and [SESSION_STATE.md](SESSION_STATE.md). When starting an item, expand its agreed
requirements and acceptance checks; distinguish design, implementation, offline
testing and hardware validation rather than treating a backlog entry as a design.

## UI-22..UI-30 implementation evidence (2026-11-29)

Implemented in bb57ba05; see SESSION_STATE.md for exact geometry/colours and
ARM_BUILD_REPORT.json for linked size. All29 host suites pass, including actual
colour/position assertions in both themes, variable-length live height refresh,
new/old tile hit targets and existing fault reset/slow-draw lease regressions.
Motor fault text remains red; ordinary PWM detail uses Values. Hardware validation
pending; these are no longer merely collected next-update requests.

## UI-31..UI-34 implementation evidence (2026-11-29)

Implemented in026da339. All30 host suites pass and actual ARM link fits53728 FLASH
(9760 free),21728 linker RAM. Results retains two-decimal learned scale, aligned
labels/values and sentence-case source badge. Shared editors uniformly use Values
colour and close units. Results and calibration intro now redraw after wake;
invalid touches do not repaint. Hardware validation pending. See SESSION_STATE.md
for exact geometry, provenance meaning, repeated-wake tests and bench checks.

## Production sound and hardware findings (2026-11-29)

FW-04 integration source b0641214 selectively ports beep5861c76d; no full branch
merge. All33 suites and ARM link pass; production hardware validation pending.
Accepted duty4% for Invalid/Fault,10% Save/Target;30-ms gaps and cycle rounding.
Existing motor faults remain latched and silent; a safe-fault excitation policy or
independent buzzer would require separate engineering, not a reset bypass.
Current envelope Points1/2 and timed operation are now implemented/offline-tested;
new timed behaviour remains hardware-pending.

| ID | Area | Requested change | Scope / decisions still needed | Status |
| --- | --- | --- | --- | --- |
| HW-03 | Hardware / ADC protection | Address ~4-V shutdown MOT_CS input | Shutdown scope evidence is consistent with off-state diagnostics; later95% Raise/ramp0 startup trace also appears to exceed3.3V (~3.8-4V by eye). Timed startup clipping permission changes software response only; native per-conversion tagging records off clips but cannot make PA0 overvoltage safe. Review input protection/clamping/current-sense accuracy and driver diagnostic behaviour. Earlier40-V reading was a probe attenuation error. | Unresolved hardware concern; no circuit change |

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

