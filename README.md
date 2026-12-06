# Desk controller firmware

STM32G431K8T firmware for the [desk controller hardware](https://github.com/FLRHW/Desk_controller),
with an ILI9341 touch display, motor control, encoder and timed positioning,
current/limit-switch protection, persistent calibration/settings and USB control.

This is the canonical source repository. Development continues on **driver**;
**main** contains the migration snapshot. The complete firmware history was moved
from FLRHW/Touch on 4 December 2026. The experimental **beep** branch is retained for
reference; **dev** contains the obsolete initial project.

## Build and program

Clone the current development branch:

```sh
git clone --branch driver https://github.com/FLRHW/Desk_controller_source.git
cd Desk_controller_source
```

Import the existing STM32CubeIDE project from this repository root. Its project
name is **Desk_controller**, its configuration is **Desk_controller.ioc**, and the
built image is **Debug/Desk_controller.elf**. Spaces are avoided for build-tool
compatibility. There is one shared launcher: **Desk_controller Debug.launch**.

For the local checkout at
`/mnt/Data/01_Engineering/01_Projects/16_Desk_controller/SW_repo`, select that
**folder** in File -> Import -> General -> Existing Projects into Workspace.
The directory chooser asks for the root directory, not the IOC file. Click Open,
select Desk_controller, leave Copy projects into workspace unchecked, and Finish.
If the old Touch project is already imported, remove it from the workspace using
Delete with Delete project contents on disk **unchecked**, then import again.
The folder name may remain SW_repo; it is separate from the Eclipse project name.

After updating, reopen the project, **Clean**, **Build**, then program the board.
Keep `-Os`, `-flto` and the linker flag `-flto-partition=one` enabled. Verified
ARM builds of the complete firmware use:

| Toolchain | Firmware flash | Flash free | Linker RAM |
| --- | --- | --- | --- |
| Arm GNU 14.3.1 | 62932 / 63488 bytes | 556 bytes | 25008 / 32768 bytes |


The font is stored losslessly compressed in flash and expanded once into RAM
at display startup; all original characters/pixels remain. This resolves the
reported GCC 14 flash overflow. The ST-bundled compiler may give a slightly
different size, so confirm the local clean build. The separate 2 KB persistent
memory region must remain excluded from the firmware image.

For the reproducible isolated ARM build:

```sh
python3 scripts/check_firmware_build.py --toolchain-dir /path/to/arm-none-eabi/bin
```

## USB / future PC GUI

The board owns movement, safety, calibration and persistence. USB CDC provides
status, held Raise/Lower, presets, target-height moves, Stop and held fault reset;
numeric settings are currently read-only. Full settings/calibration GUI parity
is planned. The GUI belongs in a separate repository.

- [USB protocol and GUI integration guide](docs/USB_PROTOCOL.md)
- Python codec: `scripts/desk_usb_protocol.py` (standard library only)
- Read-only Linux probe, which does not acquire control or move the motor:

```sh
python3 scripts/desk_usb_probe.py /dev/ttyACM0
```

## Engineering status

- [Architecture and engineering decisions](docs/PROJECT_HANDOVER.md)
- [Current implementation, validation and next steps](docs/SESSION_STATE.md)
- [Firmware and hardware backlog](docs/BACKLOG.md)
- [Repository migration / updating an existing checkout](docs/REPOSITORY_MIGRATION.md)

All66 firmware regression suites and an actual GCC14.3.1 ARM build pass.
GCC13 figures are historical; it was not rebuilt for this delivery. Core GUI
control/recovery and watchdog bench results are recorded in SESSION_STATE.md;
new Sounds submenu and duty above20% require hardware confirmation.

## Font source

The editable original bitmaps are in `assets/font11x23.json`. Run
`python3 scripts/generate_font.py` to regenerate the packed C table, or append
`--check` to verify it. `ILI9341_Init` expands the table before any text drawing.

The firmware includes an independent hardware watchdog with supervised refresh
and a local recovery notice after expiry. See [watchdog design](docs/WATCHDOG.md)
and [release bench checks](docs/RELEASE_VALIDATION.md). Timed operation is marked
under development for the first release; automatic endpoint recalibration is
future work. Watchdog halt/reset, recovery and normal operation have user hardware
confirmation; the release guide distinguishes remaining cases.

## Sound and screensaver settings

UI -> Sounds contains ON/OFF, Max current (0.1–8.0 A; default3.0 A) and Duty
(1–50%,1% steps; shared default4%). Duty applies to prohibited-action,
settings-saved and target-arrival melodies. Existing saved duty/current are retained.
Screensavers use the configured Values colour. Existing settings/calibration
are preserved when upgrading; older records without a shared duty initialize to4%.
