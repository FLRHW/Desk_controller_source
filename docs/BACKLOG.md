# Project backlog

Updated: 2026-11-28. Firmware: FLRHW/Touch (`driver`). Hardware:
FLRHW/Desk_controller. These are requested future changes, not implemented or
validated features. IDs are references, not priorities; no implementation order
has been agreed. Keep this list and the handover documents current as work advances.

| ID | Area | Requested change | Scope / decisions still needed | Status |
| --- | --- | --- | --- | --- |
| UI-01 | Firmware / UI | Revamp settings menu | Redesign navigation, grouping and layout while retaining readable values and large touch areas. Agree the new flow before implementation. | Planned |
| FW-01 | Firmware / motor protection | Add current envelope | Define the envelope/profile, how it is configured or acquired, and its intended monitoring/protection behaviour. | Planned |
| FW-02 | Firmware / motion | Add speed ramp-up | Add configurable acceleration from standstill toward programmed raise/lower duty. Define ramp shape, parameters and interaction with minimum PWM, current limits and existing deceleration. | Planned |
| HW-01 | Hardware revision | Add TVS diode across motor terminals | Review motor-terminal transient protection and select TVS type, ratings and placement for the reversible drive. Part and implementation are not yet selected. | Planned |
| HW-02 | Hardware revision / travel limits | Add relays and diodes activated by end-of-travel switches | Define switch/relay/diode wiring and direction-dependent stop/recovery behaviour, including reversing away from a reached limit and relevant failure states. | Planned |
| FW-03 | Firmware / commissioning | Add height calibration | Define a guided calibration procedure and reference/encoder-scale handling beyond the existing manual Set Height and counts/cm entries; agree what is persisted. | Planned |
| UI-02 | Firmware / fault handling | Change UI behaviour upon reaching current limit | Agree displayed feedback, motion response, acknowledgement and recovery/retry behaviour. Current firmware stops/latches protection faults. Coordinate recovery with UI-05 (3-second on-screen reset); current-limit-specific feedback and response remain to be agreed. | Planned |
| FW-04 | Firmware / hardware feasibility | Generate beeps using the motor as a speaker | Investigate audible motor excitation through the driver. Define beep events, tone/duration/level and enable/mute behaviour; assess unintended motion, current/heating, driver compatibility and interaction with existing protections before implementation. | Planned |
| UI-03 | Firmware / live display | Update home-screen height during held Lift/Lower | Reported: height does not update while a manual movement button is held. Desired: continuously update encoder-derived height during manual motion without flicker or compromising fresh touch sampling, stop response or command lease. | Reported / planned |
| UI-04 | Firmware / preset UI | Keep the home screen visible during M1/M2/M3 moves | Reported: a preset switches to a completely different screen. Desired: retain the home layout/live height; additional status such as "Moving to M2" is acceptable. Preserve an immediately available movement-cancel action. | Reported / planned |
| UI-05 | Firmware / fault recovery | Add a Reset button held for 3 seconds | Reported: fault messages request RESET with no on-screen recovery. Desired: display a Reset button; a continuous 3-second hold resets the fault/control state and permits further movement without needing a power cycle. Define eligible faults and checks for persistent causes; keep outputs stopped during reset, retain appropriate settings/reference, and require a fresh movement command rather than resuming the old one. Coordinate with UI-02. | Reported / planned |
| FW-05 | Firmware / motion settings | Make maximum run time configurable | Reported: run time cannot be configured, limiting deliberately slow travel. Source currently fixes preset run time at 120 s. Add a persisted user setting; agree range, units/default and whether manual motion is included. Review the separate 1-second no-progress guard for intentionally slow movement while retaining independent command/current freshness stops. | Reported / planned |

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
