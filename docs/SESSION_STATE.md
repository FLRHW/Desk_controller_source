# Current session state

Date: 2026-11-28. Repository: FLRHW/Touch. Branch: `driver`.
Implementation source commit: `5f0c9e54a34d39c9417db6bf8d667d7fe35f71c3`.
The subsequent documentation commit records this source; use `git log -1` for
its tip. Previous firmware baseline was a63764f8/e5a5f6d. Draft PR #3 targets
`port/desk-controller`. Do not merge without the user's instruction.

## Implemented in this delivery

User approved the new UI with existing functions and clearly unfinished entries,
using only each current envelope's Point 3 as the old steady current limit. They
then requested on-screen fault reset in this delivery too.

Root tiles: Height presets top-left, UI top-right, Motion control bottom-left,
Calibration bottom-right. Shared tile size is 150 by 64, at x=4/166 and y=34/110.

- Height presets: M1/M2 across top, M3 bottom-left. Numeric height editors unchanged.
- UI: Colours/Theme across top, Screensaver/Sounds across bottom.
- Colours: Boxes/Text across top, Highlights/Values across bottom; existing 12
  swatches and user's F816/C81B palette retained. Palette Back cancels local preview.
- Screensaver: Type first, Time second; Type displays Blank/Bounce/Rain/Stars on
  one four-box page, with existing Back/OK and saved 10–300-second timeout.
- Calibration: Height/Touch screen across top, Current height/Results across bottom.
  Touch calibration and current-height reference work; height teach/results are planned.
- Motion page 1: Speed profile, Directions, Mode, Envelope (reading order).
- Motion page 2: Height limits, Maximum run time, Calibration overrides, Diagnostics.
- Speed profile: Lower speed/Raise speed across top, Ramp up time/Deceleration below.
  Deceleration: Distance/Minimum PWM across top. Existing ranges and behavior retained.
- Directions: only motor and encoder toggles; Mode is separate. Encoder remains
  active; Timed says NOT IMPLEMENTED and cannot change the active control mode.
- Envelope: Raise/Lower; each opens Point 1/Point 2 across top, Point 3 bottom-left.
  Points 1/2 say PLANNED and open NOT IMPLEMENTED. Point 3 opens Steady current,
  mapped to raise_current_da/lower_current_da (0.1–5 A in 0.1-A steps). It remains
  active from motion start, using the previous cutoff logic. No curve/inrush delay.
- Height limits: existing min/max numeric fields. No physical calibration bounds
  are invented. Calibration overrides retains manual encoder scale, with a notice
  that editing invalidates height; learned-calibration Restore is not implemented.
- Diagnostics: Motor test, Encoder inputs, Current sensing, Limit switches,
  Fault / Reset. Motor test is Lower left/Raise right, Back only; current, counts,
  absolute referenced height, inputs and status remain live. It uses saved settings.
  Encoder diagnostic is read-only; old ZERO/SCALE footer is removed. Current sensing
  explains that running amps are available in Motor test; limit switches are planned.
- Next cycles true pages and child Back preserves parent page/draft. No 1/1;
  unsaved * remains. Root Cancel discards the draft. Save at any menu validates,
  merges latest stopped-height metadata, persists, applies, and returns home.
- Home remains visible during presets, with MOVING TO Mx and TOUCH TO STOP. Any
  raw touch cancels and is consumed through release. Manual height refreshes every
  200 ms, using the cached redraw; manual holds do not show TOUCH TO STOP.

## On-screen fault reset

Home shows a RESET - HOLD 3s button and concise motor-fault reason. A continuous
valid contact in the button for 3000 ms calls Motor_ResetFault, then consumes the
entire contact through release. Short/interrupted/invalid-coordinate holds do not
accumulate. No previous manual or preset command resumes; require a fresh press.

Motor_ResetFault stops outputs, checks fresh unclipped ADC data and healthy encoder,
then clears an eligible software fault in the stopped state. Clock/emergency faults
and persistent sensor trouble refuse reset. Count/sign/reference are not zeroed;
wrong-direction/invalid reference still requires current-height confirmation.
Previous physical direction and stop time remain, preserving reversal dead time.
Current limit, freshness, lease, progress and target guards continue to apply.
Flash checkpoint/save errors are separate and are not reset by this button.

## Persistence and unchanged safety behavior

No DeviceSettings, .ioc, clocks/pins or flash-layout changes. Version 13 stays
48 bytes, records 128 bytes/CRC at 112; final 2 KB at 0x0800F800 reserved, 62 KB
maximum firmware image. Existing settings, touch calibration and clean stopped
height restore remain. New labels reuse existing field IDs; Points 1/2 have no
stored fields in this version. Settings drafts merge current height metadata
before Save; scale/sign changes invalidate reference as previously implemented.

15-kHz PWM on TIM2 PA15, PB5/PB4 direction, PA1 sense selection; TIM4 PB6/PB7
encoder x4; SysTick 1 ms; TFT SPI 9.375 MHz/touch 1.172 MHz. Current is nominal
VNH7070 K=1540, R11=820 ohms, VDDA=3300 mV. Same >limit for 40 ms / >=2x first valid
sample cutoff; 100-ms current freshness and 50-ms command/service lease. Preset
stall guard 1 s, max run time 120 s; no timing/envelope/ramp-up policy changes.
Physical limit-switch inhibit, active braking and automatic homing remain absent.

## Verification and hardware status

All 18 Python/GCC host suites passed after the final source changes. Includes real
menu/keypad/NVM/palette/directions, both Point-3 settings, save/cancel/retry,
placeholder inhibition, reversal/invalid-touch/slow-LCD lease handling, preset
home retention, height checkpoint/power-loss behavior, current/ADC, deceleration,
encoder, display timing/pixels, screensavers and touch calibration. New suites:
`tests/test_layered_hmi.py` and `tests/test_fault_reset.py`. Storage migrations and
interruption/rollover tests remain; old flat-menu event scripts were replaced.

GCC syntax-only against STM32/CMSIS/LL headers passed using host atomic-intrinsic
stubs; this is not an ARM build. Host linker guard tests confirm the reserved
flash region constraint, not the actual target firmware size. No ARM compiler
is installed here. Target compilation/link and actual 62-KB fit MUST be checked
in CubeIDE before programming; no new ELF/BIN is supplied. No CI was triggered.

Earlier user hardware validation: touch/calibration/settings, manual motor
Raise/Lower, encoder sign, M2/M3 and stopped-height persistence worked. This new
menu/home/reset delivery, measured current cutoff, exact preset accuracy and
minimum-PWM/deceleration details are not hardware-validated. Do not infer newer
validation from earlier bench results.

## Unfinished functions and open decisions

| Function | Pending details |
| --- | --- |
| Current envelopes Points 1/2 | User will measure motor current first. Defer time semantics, interpolation, range/step, transition to steady current and interaction with cutoff until those measurements. Only Point 3 is used now. |
| Ramp up time | Agreed 0–5 s / 0.1-s steps, all motion starts. Shape, minimum PWM/start torque and overlap with short-move deceleration remain to decide. |
| Height calibration/results | Two-point low/high jog + measured heights is specified. Define completion/cancel, validation and how taught physical bounds affect user height limits. |
| Timed mode/calibration | No encoder; direction-specific full-travel timing, load/speed/ramp effects, limit switches, reference/recalibration policy remain to decide. |
| Motor sounds | Event list, tones/duration/level, enable/mute and avoiding movement/heating. |
| Configurable maximum run time | Range/units/default, manual vs preset scope and deliberately slow motion versus the separate stall guard. Still fixed at 120 s. |
| Learned calibration overrides/Restore | Persist learned vs active scale/travel/times, restoration and reference invalidation policy. Manual scale edit already works. |
| Limit switches/protection | Wiring/polarity, missing/faulty switches, direction-dependent inhibit/recovery; relay/diode and TVS hardware backlog remains. |
| Current-limit-specific UI response | Reset now exists; any additional response/retry/reversal policy still needs agreement. No automatic retry is added. |

Fault reset, manual live height and home-preserving presets are implemented and
offline-tested now; they are no longer planned-only entries. Keep backlog/handover
in sync with subsequent hardware results.

## Next bench steps

1. Pull `driver`, refresh CubeIDE, Clean/Build. Check link errors and FLASH usage
   against the 62-KB code region. Build outputs are not source edits to reapply.
2. Exercise all tile positions, page 2/Back retention, * indication, numeric entry,
   local Back/root Cancel/Save and reboot persistence. Existing calibration/colours
   and saved heights should survive (no schema change). Planned entries must not
   enable motion or create fake settings.
3. Verify Point 3 Raise/Lower independently matches old cutoff behavior; Points
   1/2 must be unavailable. Validate sense current with independent instrumentation.
4. Verify home stays visible for M1/M2/M3, live height during held Raise/Lower and
   touch-to-stop hint only on presets. Check release/drag/invalid-touch stop.
5. With safe bench conditions, verify Reset at <3 s fails, interrupted holds fail,
   a full hold acknowledges an eligible fault, the held contact cannot restart,
   and a fresh command is required. Persistent sensing/encoder trouble must refuse
   reset. Correct the cause before re-commanding; do not force stalls for testing.
6. Record actual hardware outcomes here and in PROJECT_HANDOVER.md. Resume envelope
   design only after the user's current-shape measurements; do not ask timing now.
