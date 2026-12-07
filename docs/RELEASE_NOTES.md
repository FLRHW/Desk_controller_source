# First firmware release — review draft

Prepared 6 December 2026 for the existing STM32G431K8T / VNH7070AS desk-controller
rev 1.1.0 board. This is a first-release feature summary, not a comparison with
an earlier public release. No version/tag has been assigned and no release has
been published. README review and merge to main remain pending.

## Included

- Touchscreen Home with live height, manual Raise/Lower and three saved-height
  presets. Manual release and touch-to-stop cancel movement without restarting it.
- Guided touch and two-point encoder height calibration, calibrated results,
  independent working height limits, persistent settings/presets/stopped height.
- Direction-specific cruise speeds and current envelopes, ramp up, approach
  deceleration/minimum PWM, configurable proportional preset run-time supervision.
- Limit-switch polarity and mapping, retreat away from an active end switch,
  current/ADC/encoder supervision, retained fault details and held on-screen reset.
- Independent watchdog with safe output initialization and local reset notice.
- Four configurable colour roles, light/dark themes, four animated screensavers
  using Values colour, and separate sound enable/current/shared-duty settings.
- Once-per-event prohibited-action, settings-saved and preset-arrival melodies.
- USB CDC Home remote interface and companion Linux GUI: held jogs, presets,
  telemetry, Stop and held fault reset, with session watchdog and reconnection.
  Motion and protection decisions remain on the board.

The README links the current [architecture and design guide](FIRMWARE_ARCHITECTURE.md),
covering the firmware execution model and engineering decisions.

## Validation

Release preparation reran all **66 firmware host regression suites** successfully
and built the complete target with **Arm GNU 14.3.1**, -Os and single-partition LTO.
FLASH: **62,932 / 63,488 bytes**; RAM including linker heap/stack reservation:
**25,008 / 32,768 bytes**. The stored ARM build report matches this rerun exactly.
No executable source changed during release preparation; runtime implementation
is88d8eb763006fa97a0fd675f3b7965b5f457e15f. Candidate provenance and checksums
are in RELEASE_CANDIDATE.json; hardware observations are in RELEASE_VALIDATION.md.

User bench passes cover normal manual/preset operation; current envelopes and
stop tapers; limit-switch stopping, retreat and fresh-command behavior; held
fault reset; watchdog reset/notice and normal operation; stopped-height persistence
and interrupted-power no-resume/CHECK HEIGHT; GUI release/focus/Stop/disconnect/
keepalive-loss/reconnect; once-only arrival and prohibited-action sounds; Values
screensaver colour and GUI wake. The matrix records narrower cases still untested;
this is not a claim that every fault combination has been exercised.

## Current boundaries

- **Timed positioning remains under development.** Guided calibration, profile
  verification and recalibration lockout exist; accuracy/drift across loads are
  not release-qualified. Automatic accepted endpoint traversal is future work.
- Preset wrong-direction detection is hardware-confirmed for reversed encoder
  and motor configurations (7 December). Manual jogs do not yet warn on that
  mismatch; an enhancement is backlogged. Encoder-loss hardware injection remains
  deferred. Offline tests pass; existing protections remain enabled.
- Single-page flash-journal erase/rollover is not power-fail atomic. Interrupted
  erase can lose settings/calibration. Ordinary dirty-position recovery does
  not make the whole journal atomic.
- The GUI covers Home controls. Remote settings writes and calibration are not
  implemented. Physical commissioning/recovery remains available on the display.
- Entries marked Planned remain unfinished. See BACKLOG.md for future work.

## Installation and upgrade

Follow the repository README to import Desk_controller into STM32CubeIDE,
Clean/Build and flash Debug/Desk_controller.elf using ST-LINK. The last2KiB at
0x0800F800–0x0800FFFF hold settings/calibration and are excluded from the image.
Avoid a full-chip erase when preserving them. Supported older settings migrate;
older firmware may not understand the current v22 record, so downgrade is not
promised to preserve settings.

A prepared candidate package contains ELF, HEX, BIN, map, build/test evidence,
checksums and programming instructions. It is a review artifact, not a published
or versioned release. BIN programming base is0x08000000. Verify the candidate
manifest/checksums before use; do not program a map/report or erase reserved data.

Before publication: review README, merge the prepared driver PR, choose a version,
then verify/package the final main revision and attach its matching assets.
A merge that changes executable inputs requires a new build and relevant tests.
