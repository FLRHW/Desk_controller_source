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

Import the existing STM32CubeIDE project from this repository root. Its project,
IOC and output names are still **Touch**; this avoids a firmware/build-system
rename during the repository migration. If your workspace already contains the
old Touch project, update that checkout's remote instead of importing a duplicate
project name; see the migration instructions below.

After updating, reopen the project, **Clean**, **Build**, then program the board.
Keep `-Os`, `-flto` and the linker flag `-flto-partition=one` enabled. The last
ARM GNU 13.2.1 build used 63404 of 63488 firmware flash bytes: only 84 bytes remain.
Another compiler/version may need further size work. The separate 2 KB persistent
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

The carried-forward USB delivery passed 58 regression suites and an actual ARM
build. USB operation on hardware remains unvalidated. The repository move changes
only documentation and repository location; it is not a new firmware revision or
hardware-validation result.
