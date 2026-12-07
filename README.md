# Desk Controller

Touchscreen firmware for an adjustable desk, built around an **STM32G431K8T**,
**VNH7070AS motor driver** and **ILI9341 resistive-touch display**.
Control the desk from its display or the companion
[Linux desktop GUI](https://github.com/FLRHW/Desk_controller_GUI).

Hardware schematics and PCB files are in
[Desk_controller](https://github.com/FLRHW/Desk_controller).
This firmware targets the existing rev 1.1.0 board.

Read [Desk controller firmware – architecture and design](docs/FIRMWARE_ARCHITECTURE.md)
for a high-level explanation of the execution model, motion control, safety,
calibration, persistence and USB interface.

## Features

- Hold **Raise** or **Lower** for manual movement; release to stop.
- Tap **M1**, **M2** or **M3** to move automatically to a saved height.
  Touch the display during automatic travel to stop it.
- Live height, movement state and motor-current feedback.
- Two-point encoder height calibration, separate working height limits, and
  persistent presets, settings and stopped height.
- Separate raise/lower speeds and three-stage current envelopes, adjustable
  ramp-up time, distance-based deceleration and minimum PWM.
- Limit-switch supervision, independent motor/encoder direction settings,
  configurable switch polarity/mapping, current protection and travel supervision.
- On-screen fault details and a **hold for 3 seconds** reset. Clearing a fault
  does not restart movement.
- Light/dark themes, separate colours for boxes/text/highlights/values,
  four animated screensavers and motor-generated audible notifications.
- Independent hardware watchdog and position-check warning after an interrupted move.

**Timed positioning is under development.** It supports guided endpoint/profile
calibration and estimated height without an encoder. Changes to its calibrated
speed profile require recalibration before preset travel can be used again.
Encoder positioning is the primary first-release operating mode.

## Build and flash

Release preparation is on **driver**. It has not yet been merged to **main**
or published as a tagged release.

```sh
git clone --branch driver https://github.com/FLRHW/Desk_controller_source.git
cd Desk_controller_source
```

1. In STM32CubeIDE, select **File → Import → General → Existing Projects into
   Workspace** and choose this repository's root folder. Leave **Copy projects
   into workspace** unchecked.
2. Select **Desk_controller**, then **Finish**. The CubeMX configuration is
   `Desk_controller.ioc`; the shared debug launcher is `Desk_controller Debug.launch`.
3. **Refresh**, **Clean**, then **Build** the project. Keep `-Os`, `-flto` and
   `-flto-partition=one` enabled: flash capacity is tight.
4. Program `Debug/Desk_controller.elf` using ST-LINK.

The linker reserves the final **2 KiB** of flash for settings and calibration.
Avoid a full-chip erase when retaining those records. Current firmware migrates
supported older settings records; downgrading to older firmware may not preserve
compatibility with the current record format.

For an isolated command-line build using Arm GNU Toolchain:

```sh
python3 scripts/check_firmware_build.py --toolchain-dir /path/to/arm-none-eabi/bin
```

The verified Arm GNU 14.3.1 build uses:

| Memory | Used | Available | Free |
| --- | ---: | ---: | ---: |
| Firmware flash | 62,932 bytes | 63,488 bytes | 556 bytes |
| RAM, including linker heap/stack reservation | 25,008 bytes | 32,768 bytes | 7,760 bytes |

Compiler versions may produce different sizes. Build outputs from another machine
should not replace your local clean build.

## First setup and everyday use

On an uncalibrated display, follow the crosshair prompts to calibrate touch.
Then open **Settings**:

| Section | Main options |
| --- | --- |
| Height presets | M1, M2, M3 |
| UI | Colours, Theme, Screensaver, Sounds |
| Motion control | Speed profile, Directions, Current envelope, Mode, Height limits, Max run time, Calibration overrides, Diagnostics |
| Calibration | Height, Touch screen, Results |

Set directions and switch behaviour for your wiring before normal travel.
Use **Calibration → Height** to teach the lower and upper positions and enter
their measured heights. Review the results, configure **Height limits** within
physical travel, and set M1–M3 within those working limits.

A settings-title asterisk indicates unsaved changes. Use the settings **Save**
action to commit them; confirming a numeric editor alone does not save the draft.

**UI → Sounds** provides ON/OFF, a separate current limit of **0.1–8.0 A**, and
one shared duty setting of **1–50%** for prohibited-action, settings-saved and
arrival notifications. Defaults are **3.0 A / 4%**. A latched fault suppresses sound.
Screensavers use the configured **Values** colour; timeout **0** disables them.

If **CHECK HEIGHT** appears after interrupted movement, establish the correct
height before further positioning. Movement never resumes automatically after
power restoration or fault reset. Reset an active fault only after its cause
has been removed.

## Desktop control over USB

The companion GUI reproduces the Home controls; configuration and calibration
remain on the board. The controller owns all motion and protection logic.

- Manual GUI movement stops on release or window focus loss.
- Preset travel continues while the GUI loses focus or is minimised.
- Stop, GUI closure, USB disconnection or communication-watchdog expiry stop
  remote movement. Reconnection restores status/control without resuming a move.
- Opening the GUI wakes the screensaver. Board settings/calibration screens
  prevent remote movement until the board returns to Home.

Follow the [GUI setup instructions](https://github.com/FLRHW/Desk_controller_GUI#readme).
The firmware exposes USB CDC; its numeric settings interface is currently read-only.
For a read-only status probe that cannot start movement:

```sh
python3 scripts/desk_usb_probe.py /dev/ttyACM0
```

See the [USB protocol](docs/USB_PROTOCOL.md) for integration details.

## Validation and current boundaries

The firmware passes **66 host regression suites** and a complete ARM build.
User bench validation covers normal manual/preset operation, current envelopes,
stop tapers, end switches and retreat, fault reset, watchdog recovery, persistence,
USB/GUI interruption and reconnection, sounds and screensaver behaviour.

Timed-mode accuracy remains under development. Deliberately reversed motor and
encoder configurations have been hardware-tested: preset travel stops with a
wrong-direction fault. Manual jogs do not currently issue a direction-mismatch
warning. Encoder-loss fault injection remains deferred on hardware; its software
protections remain enabled and covered by offline tests.

Settings use a single flash-page journal. Power loss during page erase/rollover
can lose settings and calibration; the journal is not fully power-fail atomic.

For the exact scope of tested and deferred cases, see
[release validation](docs/RELEASE_VALIDATION.md). Planned menu entries are marked
**Planned** and do not perform the corresponding operation.
