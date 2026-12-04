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
build. USB operation on hardware remains unvalidated. The repository move and subsequent project-name cleanup do not change motor, UI,
USB or NVM behaviour. The renamed ARM build passes with the same memory use;
CubeIDE import/debug on the user workstation is still to be confirmed.
