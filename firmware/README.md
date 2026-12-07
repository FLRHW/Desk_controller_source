# Prebuilt firmware

`Desk_controller.hex` is the Intel HEX programming image for STM32G431K8T.
`Desk_controller.elf` is the matching executable with debugging information.
Program with a compatible tool. Preserve the settings/calibration page at
0x0800F800–0x0800FFFF when retaining data; avoid full-chip erase.

See `SOURCE_COMMIT.txt` for build provenance and `SHA256SUMS` for verification.
The HEX and ELF have matching programmed bytes. Generated objects and other
intermediate CubeIDE Debug outputs are not distributable firmware artifacts.
