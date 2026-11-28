# Project backlog

Updated: 2026-11-28. Firmware: FLRHW/Touch (`driver`). Hardware:
FLRHW/Desk_controller. Statuses distinguish implemented/offline-tested work from pending requests;
new features are not hardware-validated unless explicitly recorded. IDs are references, not priorities; no implementation order
has been agreed. Keep this list and the handover documents current as work advances.

| ID | Area | Requested change | Scope / decisions still needed | Status |
| --- | --- | --- | --- | --- |
| UI-01 | Firmware / UI | Revamp settings menu | User agrees to UI, Calibration, Motion control and Height presets as root groups, Diagnostics inside Motion control, a grouping layer inside motion, and separate physical/operating limits. Reviewed hierarchy is now implemented around existing functions, with explicit NOT IMPLEMENTED entries. Design preview remains richer than firmware. See SESSION_STATE.md. | Implemented / offline-tested; hardware pending |
| FW-01 | Firmware / motor protection | Add current envelope | Two independent user-defined Raise/Lower envelopes replace standalone directional limits. Each has point 1 current/time, point 2 current/time and point 3 steady current only. Point 3 maps to existing limits in firmware; Points 1/2 are unfinished. Timing interpretation, interpolation, time bounds/steps, firmware migration and protection interactions remain to agree. Firmware still uses fixed limits. User will measure actual motor current first; defer timing/interpolation decisions and ask again after measurements. | Planned |
| FW-02 | Firmware / motion | Add speed ramp-up | Ramp up time: 0–5 s in 0.1 s steps, applying to every motion start (M1/M2/M3 and held Lower/Raise); zero disables it. Implemented linear zero-to-cruise PWM, min(time ramp, preset decel), no startup floor, current/lease retained; progress timer starts after deliberate ramp. Default off. | Implemented / offline-tested; hardware pending |
| HW-01 | Hardware revision | Add TVS diode across motor terminals | Review motor-terminal transient protection and select TVS type, ratings and placement for the reversible drive. Part and implementation are not yet selected. | Planned |
| HW-02 | Hardware revision / travel limits | Add relays and diodes activated by end-of-travel switches | Define switch/relay/diode wiring and direction-dependent stop/recovery behaviour, including reversing away from a reached limit and relevant failure states. | Planned |
| FW-03 | Firmware / commissioning | Add height calibration | Two-point teach procedure specified on 2026-11-28: jog to the lowest position with Lower/Raise, enter measured height; jog to the highest position with the same controls, enter measured height; derive counts/cm from the encoder-count and height differences. Review preserves valid limits/presets and requires explicit corrections. Physical travel/learned scale/active source persisted separately. See FW-03 details below. | Implemented / offline-tested; hardware pending |
| UI-02 | Firmware / fault handling | Change UI behaviour upon reaching current limit | Agree displayed feedback, motion response, acknowledgement and recovery/retry behaviour. Current firmware stops/latches protection faults. Coordinate recovery with UI-05 (3-second on-screen reset); current-limit-specific feedback and response remain to be agreed. | Planned |
| FW-04 | Firmware / hardware feasibility | Generate beeps using the motor as a speaker | Investigate audible motor excitation through the driver. Define beep events, tone/duration/level and enable/mute behaviour; assess unintended motion, current/heating, driver compatibility and interaction with existing protections before implementation. | Planned |
| UI-03 | Firmware / live display | Update home-screen height during held Lift/Lower | Reported: height does not update while a manual movement button is held. Desired: continuously update encoder-derived height during manual motion without flicker or compromising fresh touch sampling, stop response or command lease. | Implemented / offline-tested; hardware pending |
| UI-04 | Firmware / preset UI | Keep the home screen visible during M1/M2/M3 moves | Reported: a preset switches to a completely different screen. Desired: retain the home layout/live height; additional status such as "Moving to M2" is acceptable. Preserve an immediately available movement-cancel action. | Implemented / offline-tested; hardware pending |
| UI-05 | Firmware / fault recovery | Add a Reset button held for 3 seconds | Reported: fault messages request RESET with no on-screen recovery. Desired: display a Reset button; a continuous 3-second hold resets the fault/control state and permits further movement without needing a power cycle. Implemented for healthy-sensor software motor faults; clock/emergency or unhealthy ADC/encoder refuse reset; keep outputs stopped during reset, retain appropriate settings/reference, and require a fresh movement command rather than resuming the old one. Coordinate with UI-02. | Implemented / offline-tested; hardware pending |
| FW-05 | Firmware / motion settings | Make maximum run time configurable | Implemented preset-only, 1–3600 s in whole seconds, default 120; user selected scope. Persisted in v14; older settings default to 120. Tick cutoff and manual exclusion tested. Independent 1-s no-progress guard unchanged. | Implemented / offline-tested; hardware pending |
| FW-06 | Firmware / operating mode | Support operation without an encoder | Use elapsed travel time to estimate height and move to presets, with limit switches as the requested travel-protection mechanism. Calibrate by moving between both extremes and measuring travel time; consider occasional recalibration prompts. See FW-06 details below. | Planned |
| UI-06 | Firmware / calibration display | Remove value flicker during height calibration | Cached unchanged values; changed glyphs paint backgrounds without pre-clear; review page only redraws after actions. User report was on earlier firmware. | Implemented / offline-tested; hardware pending |
| UI-07 | Firmware / calibration review | Show entered endpoint heights alongside counts/cm | Review now shows Low/High, counts/cm, configured Min/Max and all presets plus validation result. Original73cm/75cm case remains unconfirmed; no separate validator defect found. | Implemented / offline-tested; hardware pending |
| FW-07 | Firmware / motion | Decelerate near configured height limits | Implemented: apply existing distance-based linear deceleration and minimum approach PWM near Min height when lowering and Max height when raising, including held controls, not only M1–M3 moves. Stop at the configured bound despite the PWM floor; release/fault stops remain immediate. Move-away commands must not be slowed by the limit behind them. Combine with startup ramp and preset-target deceleration using the most restrictive duty. Requires a valid height reference; do not invent position or change teaching's explicit software-bound bypass. | Implemented / offline-tested; hardware pending |
| UI-08 | Firmware / menu | Move Current height to Calibration overrides | Set current height is on Overrides page2; original independent NVM reference action preserved. Calibration bottom-left empty, Results stays bottom-right. | Implemented / offline-tested; hardware pending |
| UI-09 | Firmware / menu | Swap directional current envelope tiles | Implemented: Lower envelope top-left, Raise envelope top-right; preserve each direction's Point 3 settings and existing protection mapping. | Implemented / offline-tested; hardware pending |
| FW-08 | Firmware / travel protection | Limit-switch support | PA9 BOT/PA10 TOP, directional stop/retreat, first-sample assertion and 20ms stable release, no bounce-held restart; active during teaching/presets/unreferenced motion. Directions has independent role swap and NO/NC contact toggle. Live diagnostics and v16 migration; external relay/diode hardware still pending. | Implemented / offline-tested; hardware pending |

| UI-10 | Firmware / screensaver | Replace Blank with Time travel; allow disabled timeout | Next revision, if actual target flash/RAM budget permits, replace Blank choice with a Time travel animation. Check linked image against 62-KB code region and RAM/stack headroom; do not assume host tests establish memory fit. Visual details remain to specify. User clarified timeout0 means DISABLE screensaver (UI stays on), not blank immediately. Retain normal10–300s settings and default60s unless subsequently changed; wake contact remains consumed. Review saved Blank ID/migration when replacing its animation. | Planned |

| UI-11 | Firmware / menu titles | Consolidate screen title convention | Next revision: use concise current-screen titles rather than inconsistent parent breadcrumbs. Explicitly UI / COLOURS -> COLOURS (UI COLOURS also acceptable), SAVER TIME -> SCREENSAVER TIME. Review remaining headings consistently while retaining direction/point context and calibration step cues where necessary. | Planned |
| FW-09 | Firmware / motion supervision | Proportional preset maximum runtime | User confirmed full travel = configured Max height minus Min height, not taught physical span. Allowed preset runtime = configured full-travel time * actual requested distance / configured height span *1.10, plus ramp-up and startup/actual reversal delays. Apply 10% to proportional travel allowance; add delay allowances separately without double-counting elapsed time. Preserve preset-only scope, independent current/lease/encoder/progress/limit guards and fault reset; compute with bounded integer arithmetic and suitable subsecond precision. Check short moves, zero-distance, direction/reversal, coasting outside bounds and slow/decelerated travel. Current constant-time behavior remains until implemented. | Planned |

| UI-12 | Firmware / calibration overrides | Consolidate Overrides to one four-tile page | Next revision: Encoder top-left, Restore cal top-right, Set current height bottom-left, bottom-right empty/non-interactive. No pagination. Encoder tile displays label and CAL/MAN only; omit numeric ratio and cnt/cm unit from tile to avoid overflow. Show active numeric counts/cm and unit inside the Encoder editor; preserve manual-edit warning, provenance, restoration, measured-height action and shared draft/save semantics. | Planned |

| UI-13 | Firmware / test readout | Separate height value and cm unit | User reports Encoder test height value overwrites cm; values are correctly positioned and must stay at current x110. Move cm to a separate column to the right of the height value, with spacing and room for SET HEIGHT/negative values. Now applies to the consolidated Motor test. Source confirms HEIGHT cm at x14 reaches x113 with 11px glyphs and overlaps x110 value start. Reserve unit column from value drawing/tail clearing so refresh cannot erase cm. | Reported on hardware; fix planned |
| UI-14 | Firmware / diagnostics | Consolidate Motor and Encoder tests | Only title differed in source. One Motor test retains motor/current/height/PWM and encoder counts/A/B/x4/status, passive observation and held Lower/Raise. Former Encoder tile empty; other diagnostic positions retained. | Implemented / offline-tested; hardware pending |
| UI-15 | Firmware / fault acknowledgement | Reset inside Fault / Reset diagnostic | Continuous3-s valid held button, same health gates as Home, immediate hide on success, consume release and require fresh command. Failed reset stays available with RESET BLOCKED. No fault shows status/Back only. | Implemented / offline-tested; hardware pending |
| UI-16 | Firmware / home layout | Raise TOUCH TO STOP hint 5 pixels | Preset home hint y130->125; manual stop and preset touch-cancel behavior unchanged. | Implemented / offline-tested; hardware pending |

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

Requested on 2026-11-28. **Future development only; not implemented.**

- Firmware must be usable with no encoder fitted. Height/preset movement uses
  elapsed movement time rather than encoder counts; limit switches provide the
  requested end-of-travel protection. Coordinate switch/relay/diode hardware
  with HW-02 rather than treating inferred time as a physical end stop.
- Calibration moves between the lower and upper extremes while measuring travel
  time. Associate that travel with the physical height span; consider recording
  separate raising/lowering times. Exact guided/automatic traversal controls and
  endpoint-height entry are to be designed, not assumed to match FW-03.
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
implemented/offline-tested. Full current envelopes remain pending. Existing protection behaviour remains in force until explicitly changed.

Hardware items belong to the next revision of FLRHW/Desk_controller. Recording
them here does not mean its schematic, PCB or fitted board has been modified.
Track associated hardware commits and bench results here when that work starts.

For current implementation and evidence, see [PROJECT_HANDOVER.md](PROJECT_HANDOVER.md)
and [SESSION_STATE.md](SESSION_STATE.md). When starting an item, expand its agreed
requirements and acceptance checks; distinguish design, implementation, offline
testing and hardware validation rather than treating a backlog entry as a design.
