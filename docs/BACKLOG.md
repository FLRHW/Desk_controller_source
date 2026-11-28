# Project backlog

Updated: 2026-11-28. Firmware: FLRHW/Touch (`driver`). Hardware:
FLRHW/Desk_controller. These are requested future changes, not implemented or
validated features. IDs are references, not priorities; no implementation order
has been agreed. Keep this list and the handover documents current as work advances.

| ID | Area | Requested change | Scope / decisions still needed | Status |
| --- | --- | --- | --- | --- |
| UI-01 | Firmware / UI | Revamp settings menu | User agrees to UI, Calibration, Motion control and Height presets as root groups, Diagnostics inside Motion control, a grouping layer inside motion, and separate physical/operating limits. Reviewed hierarchy is now implemented around existing functions, with explicit NOT IMPLEMENTED entries. Design preview remains richer than firmware. See SESSION_STATE.md. | Implemented / offline-tested; hardware pending |
| FW-01 | Firmware / motor protection | Add current envelope | Two independent user-defined Raise/Lower envelopes replace standalone directional limits. Each has point 1 current/time, point 2 current/time and point 3 steady current only. Point 3 maps to existing limits in firmware; Points 1/2 are unfinished. Timing interpretation, interpolation, time bounds/steps, firmware migration and protection interactions remain to agree. Firmware still uses fixed limits. User will measure actual motor current first; defer timing/interpolation decisions and ask again after measurements. | Planned |
| FW-02 | Firmware / motion | Add speed ramp-up | Ramp up time: 0–5 s in 0.1 s steps, applying to every motion start (M1/M2/M3 and held Lower/Raise); zero disables it. Define ramp shape and interaction with minimum PWM, current limits and existing deceleration. Preview field exists; firmware ramp-up is not implemented. | Planned |
| HW-01 | Hardware revision | Add TVS diode across motor terminals | Review motor-terminal transient protection and select TVS type, ratings and placement for the reversible drive. Part and implementation are not yet selected. | Planned |
| HW-02 | Hardware revision / travel limits | Add relays and diodes activated by end-of-travel switches | Define switch/relay/diode wiring and direction-dependent stop/recovery behaviour, including reversing away from a reached limit and relevant failure states. | Planned |
| FW-03 | Firmware / commissioning | Add height calibration | Two-point teach procedure specified on 2026-11-28: jog to the lowest position with Lower/Raise, enter measured height; jog to the highest position with the same controls, enter measured height; derive counts/cm from the encoder-count and height differences. See FW-03 details below. | Planned |
| UI-02 | Firmware / fault handling | Change UI behaviour upon reaching current limit | Agree displayed feedback, motion response, acknowledgement and recovery/retry behaviour. Current firmware stops/latches protection faults. Coordinate recovery with UI-05 (3-second on-screen reset); current-limit-specific feedback and response remain to be agreed. | Planned |
| FW-04 | Firmware / hardware feasibility | Generate beeps using the motor as a speaker | Investigate audible motor excitation through the driver. Define beep events, tone/duration/level and enable/mute behaviour; assess unintended motion, current/heating, driver compatibility and interaction with existing protections before implementation. | Planned |
| UI-03 | Firmware / live display | Update home-screen height during held Lift/Lower | Reported: height does not update while a manual movement button is held. Desired: continuously update encoder-derived height during manual motion without flicker or compromising fresh touch sampling, stop response or command lease. | Implemented / offline-tested; hardware pending |
| UI-04 | Firmware / preset UI | Keep the home screen visible during M1/M2/M3 moves | Reported: a preset switches to a completely different screen. Desired: retain the home layout/live height; additional status such as "Moving to M2" is acceptable. Preserve an immediately available movement-cancel action. | Implemented / offline-tested; hardware pending |
| UI-05 | Firmware / fault recovery | Add a Reset button held for 3 seconds | Reported: fault messages request RESET with no on-screen recovery. Desired: display a Reset button; a continuous 3-second hold resets the fault/control state and permits further movement without needing a power cycle. Implemented for healthy-sensor software motor faults; clock/emergency or unhealthy ADC/encoder refuse reset; keep outputs stopped during reset, retain appropriate settings/reference, and require a fresh movement command rather than resuming the old one. Coordinate with UI-02. | Implemented / offline-tested; hardware pending |
| FW-05 | Firmware / motion settings | Make maximum run time configurable | Reported: run time cannot be configured, limiting deliberately slow travel. Source currently fixes preset run time at 120 s. Add a persisted user setting; agree range, units/default and whether manual motion is included. Review the separate 1-second no-progress guard for intentionally slow movement while retaining independent command/current freshness stops. | Reported / planned |
| FW-06 | Firmware / operating mode | Support operation without an encoder | Use elapsed travel time to estimate height and move to presets, with limit switches as the requested travel-protection mechanism. Calibrate by moving between both extremes and measuring travel time; consider occasional recalibration prompts. See FW-06 details below. | Planned |

## FW-03: two-point height calibration requirements

Specified by the user on 2026-11-28. **Planned only; do not implement yet.**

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

Implementation/design checks to resolve when this item starts:

- Validate `H_high > H_low`, nonzero count travel and valid encoder acquisition;
  define input precision/ranges and scale rounding. Detect inconsistent encoder
  polarity; agree whether to offer its independent reversal in the wizard.
- Use stopped point/count snapshots. If the user adjusts a taught position,
  recapture that point instead of associating its height with an old count.
- Jogging must work before a valid scale exists and must not be trapped by stale
  software height limits. Define commissioning-mode limit handling explicitly;
  retain held-touch/release stop, current protection and hardware travel interlocks.
- Do not replace a working calibration with a cancelled/incomplete/invalid run.
  Define persistence and confirmation of the completed pair. Decide whether these
  physical taught heights also update the configurable Min/Max height settings;
  that behaviour was not specified by the user and must not be assumed.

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
and MOTOR_PRESET_MAX_MS fixed at 120000. The separate no-progress timeout is
1000 ms; it is not the same as maximum run time. These are backlog entries, not
implemented fixes. The requested reset is control/fault-state recovery, not an
assumption that a full MCU reboot or automatic movement restart is required.

## Existing features and boundaries

The current code already has separate raise/lower current shutdown thresholds,
manual height entry, decoded encoder scale, persisted stopped height, preset
moves, distance-based deceleration and minimum approach PWM. These do not mark
the requested envelope, guided calibration, acceleration or revised fault UI as
completed. Existing protection behaviour remains in force until explicitly changed.

Hardware items belong to the next revision of FLRHW/Desk_controller. Recording
them here does not mean its schematic, PCB or fitted board has been modified.
Track associated hardware commits and bench results here when that work starts.

For current implementation and evidence, see [PROJECT_HANDOVER.md](PROJECT_HANDOVER.md)
and [SESSION_STATE.md](SESSION_STATE.md). When starting an item, expand its agreed
requirements and acceptance checks; distinguish design, implementation, offline
testing and hardware validation rather than treating a backlog entry as a design.
