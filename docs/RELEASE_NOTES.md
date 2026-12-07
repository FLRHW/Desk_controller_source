# Desk Controller — first release

Firmware for the STM32G431K8T / VNH7070AS desk-controller rev 1.1.0 board,
with a touchscreen interface and optional Linux desktop control over USB.

## Features

- Manual Raise/Lower and three programmable height presets, with live height
  and motor-current feedback. Release stops manual movement; touching the display
  stops automatic travel.
- Guided touchscreen and two-point encoder height calibration, calibration
  results, independent working height limits and saved presets/settings/height.
- Separate raise/lower speeds and three-stage current envelopes, ramp-up time,
  distance-based deceleration, minimum PWM and configurable preset run time.
- Encoder direction and no-progress protection for presets and manual jogs;
  Motor Test bypasses direction/progress and software height limits for diagnosis,
  while retaining physical end switches and other protections.
- End-switch polarity/mapping, directional stopping and retreat, current/ADC
  supervision, fault details and a held three-second reset without movement restart.
- Independent watchdog, safe output initialization and interrupted-position warning.
- Four configurable colour roles, light/dark themes, four animated screensavers,
  and configurable motor-generated notifications for prohibited actions,
  settings saves and target arrival.
- USB desktop controls for manual movement, presets, status, Stop and fault reset.
  Firmware remains responsible for all movement and protection decisions.

## Installation

Program the supplied Intel HEX with STM32CubeProgrammer or another compatible
programming tool. HEX includes its memory addresses. The last 2 KiB at
`0x0800F800–0x0800FFFF` store settings/calibration; avoid a full-chip erase if
retaining those records. See the [README](../README.md) for build and first-setup
instructions, and the [architecture guide](FIRMWARE_ARCHITECTURE.md) for how it works.

## Current boundaries

- **Timed positioning is under development.** It includes guided profile
  calibration and recalibration lockout, but estimated-height accuracy varies
  with the mechanism and load. Encoder positioning is the primary operating mode.
- The desktop GUI provides movement controls and status. Configuration and
  calibration are performed on the physical display.
- The single-page settings journal is not fully power-fail atomic: power loss
  during its erase/rollover can lose settings and calibration.

## Validation

The complete ARM build and 69 automated firmware regression suites pass. User
hardware tests confirm preset wrong-direction stops for reversed encoder and
motor settings, and preset no-progress stops when either encoder channel is
removed. Wrong-direction and no-progress faults on manual jogs are also
hardware-confirmed. Motor Test encoder-check bypass is hardware-confirmed. Its software-height bypass and updated HEIGHT LIMITS OFF layout are also
hardware-confirmed. The supplied maintainer-built ELF and HEX have matching
programmed bytes and verified checksums; see the firmware directory for provenance.

Detailed results and remaining cases are recorded in
[release validation](RELEASE_VALIDATION.md).
