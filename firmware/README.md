# Prebuilt firmware

The release image is `Desk_controller.hex`, in Intel HEX format with embedded
programming addresses. Program it with a compatible tool for STM32G431K8T.
Preserve the settings/calibration page at 0x0800F800–0x0800FFFF when retaining data.

The maintainer builds this file with the verified toolchain, records the source
revision in SOURCE_COMMIT.txt, and records its checksum in SHA256SUMS. The HEX is
also supplied as a release download. Generated object files and CubeIDE Debug
outputs are not the distributable firmware image.

Until the maintainer supplies the HEX, this folder documents the intended
artifact; no locally generated HEX is substituted for the maintainer's build.
