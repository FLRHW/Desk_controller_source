# Desk_controller hardware port

Branch `driver` adds the first manual motor-output stage; see
[MOTOR_BRINGUP.md](MOTOR_BRINGUP.md) for implementation status and scope probes.

This branch ports the 320 x 240 ILI9341 UI to
[FLRHW/Desk_controller](https://github.com/FLRHW/Desk_controller), revision 1.1.0,
hardware commit `70f861a12ad334034ca384e208dea1e6696210c9`.
Assignments were checked against `Microcontroller.kicad_sch` and the U2 pads in
`Desk_controller.kicad_pcb`. It includes the ILI9341 timing fixes from
`fix/ili9341-spi-timing`.

## Wiring

The MCU remains STM32G431K8T with a 20 MHz HSE crystal. The PLL runs the system
and APB2 at 150 MHz. SPI1 remains mode 0, 8-bit, MSB first, DIV16 (9.375 MHz).

| Board signal | MCU pin | Configuration |
| --- | --- | --- |
| DISP_SCK | PA5 | SPI1 SCK |
| DISP_MISO | PA6 | SPI1 MISO |
| DISP_MOSI | PA7 | SPI1 MOSI |
| DISP_CS | PA8 | Output, initially high |
| DISP_DC | PA4 | Output, initially low |
| DISP_RST | PB0 | Output, initially high; pulsed by display initialization |
| TCH_CS | PA3 | Output, initially high |
| TCH_IRQ | PA2 | Input |
| MOT_CS | PA0 | ADC1 channel 1, measured current diagnostic |
| SEL0 | PA1 | Sense-leg selection; low stopped/lowering, high raising |
| PWM | PA15 | TIM2 CH1 AF1, 15 kHz; driven-low GPIO when stopped |
| INa / INb | PB5 / PB4 | Direction outputs, both low when stopped |
| BOT_filt / TOP_filt | PA9 / PA10 | Inputs |
| ENCa_filt / ENCb_filt | PB6 / PB7 | TIM4 CH1/CH2 AF2, hardware quadrature x4 |
| USB DM / DP | PA11 / PA12 | Existing USB CDC peripheral |
| SWDIO / SWCLK / SWO | PA13 / PA14 / PB3 | Debug interface |

Display reset has its own GPIO port; it no longer shares a port with CS.
The display driver's pin aliases use `main.h` to avoid a second wiring table.
`Touch.ioc` uses the same assignments and startup levels.

## Behavior and testing

On first boot, the UI presents five crosses in sequence. Hold each cross
steadily until prompted to release. The first three touches determine an affine
mapping; the final corner and center touches must be within 12 pixels of their
targets. Unstable readings, repeated points and failed checks prompt a retry.
The mapping handles swapped/reversed axes and the display's mounting rotation.

After calibration, the normal UI appears and button borders use the chosen highlight colour while
touched. The gear opens the layered settings UI: Height presets (top-left), UI
(top-right), Motion control (bottom-left), Calibration (bottom-right). Shared
tiles are 150 x 64 pixels. Motion has two four-tile pages; see
[docs/SESSION_STATE.md](docs/SESSION_STATE.md) for exact paths. Next wraps actual
pages; single-page screens omit 1/1. An asterisk marks unsaved changes. Submenu
Back preserves the draft; root Cancel discards; Save from any menu validates,
persists and returns home. Numeric OK accepts a field, Back cancels it. Touch
calibration is a separate immediate action, preserving saved numeric settings.
Unfinished entries say PLANNED/NOT IMPLEMENTED and do not enable new behavior.

Point 3 under each directional Envelope is the previous current limit. Points
1/2 are inactive; there is no new inrush allowance or timing curve.

| Setting | Allowed values | Initial value |
| --- | --- | --- |
| Raise / lower current limits (independent) | 0.1–5.0 A, steps of 0.1 A | 0.1 A |
| Screensaver | 0=disabled; otherwise 10–300 s; Time travel, bouncing box, drifting rain or stars | 60 s / Time travel |
| UI colours | Independent boxes, text, highlights and values; 12-colour palette; Light/Dark mode | Grey / white / green / green; Dark |
| Encoder scale | 0.10–1,000,000.00 decoded counts/cm, steps of 0.01 | NOT SET |
| Minimum / maximum height | Whole centimetres, 0–180; maximum greater than minimum | 0 / 180 cm |
| Lower / raise speed | 0–100% independently, steps of 1% | 50 / 50% |
| Decel distance (presets only) | 0.0–180.0 cm, steps of 0.1 cm; 0 disables | 0.0 cm (off) |
| Min PWM (approach floor) | 0–100%, steps of 1%; capped at the selected cruise duty | 0% (off) |
| Maximum run time (presets only) | 1–3600 s, whole seconds | 120 s |
| M1 / M2 / M3 height | Whole centimetres within the configured height limits | 70 / 100 / 120 cm |

Keystrokes that would exceed a field's numeric limit or exceed its decimal
precision are rejected immediately, leaving the displayed value unchanged. For
example, typing `9000` into a height field stops at `90`. Partial decimals such
as `0.` remain editable so `0.1` can be entered. Cross-field checks still run
when saving the complete settings draft.

All numeric menu rows right-align their numeric values to the same column, with
a full character space before the shared unit column. The longest unit, cnt/cm,
has six pixels of clearance before the button border. Encoder scale is under Motion control page 2 -> Calibration overrides.
The scale is the number of decoded encoder increments per centimetre of actual
travel, including encoder resolution, gearing and the drive mechanism. The UI
abbreviates the unit as cnt/cm. It is stored as an exact integer of hundredths
with a separate configured flag. The wide range allows coarse sensors and
high-resolution geared encoders; the lower bound is not an accuracy target.

For example, [this geared encoder](https://www.pololu.com/product/4756) yields
8400 decoded counts per gearbox-output turn. With a hypothetical 4 mm lead
screw, that would give 8400 / 0.4 = 21000 counts/cm. Compute
counts/revolution using the actual decoding mode; do not multiply a specified
x4 CPR figure by four a second time. Hardware encoder acquisition and a live diagnostic are now available; see
[ENCODER_BRINGUP.md](ENCODER_BRINGUP.md).
Future count/height arithmetic must use 64-bit intermediates when applying the
hundredths scale; maximum travel can represent 180 million decoded counts.

Old revolutions/cm cannot be converted without encoder resolution and gearing.
On upgrade, versions 1–4 retain calibration and their other settings, but ENC
SCALE shows NOT SET. Enter and save the real counts/cm for relative diagnostic travel and before
future height-based control is enabled. The editor's initial 1.00 is only an editing placeholder and
is not marked configured until accepted and saved. Manual hold-to-run is unchanged.

UI -> COLOURS opens four tiles: BOXES top-left, TEXT top-right, HIGHLIGHTS
bottom-left, VALUES bottom-right. THEME is a separate UI entry for DARK/LIGHT,
with local Back/OK. Each role offers 12 unlabelled swatches on one screen, three
rows of four with 70x44 targets. Rows: magenta/red/orange/yellow;
green/cyan/blue/violet; black/dark grey/light grey/white. Palette OK accepts the
role into the shared draft, Back restores it. Menu Back keeps draft changes;
Save persists and root Cancel restores
the saved theme. Dark mode uses a black background; light mode uses white with
the exact, full-strength selected colours. No colour channels are darkened or
inverted. White text becomes black in light mode,
and black foreground adapts to white in dark mode so neutral controls remain
visible. Swatches always show their original colour. Faults stay red; calibration
crosses are yellow on dark and blue on light. Animated screensavers
always use a black background and the full-strength saved BOXES colour.
Fresh defaults are grey outlines,
white text and green highlights/values. OK and SAVE use the normal BOXES outline
colour when idle; HIGHLIGHTS marks selected swatches/types and pressed controls.

The greys are tuned lighter for the fitted panel: dark grey RGB565 0x8410
(approximately RGB 132/130/132), light grey 0xD6BA (214/215/214). Orange 0xFD40
(255/170/0) shifts toward yellow. The red swatch uses 0xF802 (255/0/16): a small
blue bias to counter the reported orange appearance of pure red on this panel.
Violet uses 0xC01F (197/0/255), increasing red relative to the previous
132/0/255 so it separates more clearly from the adjacent pure blue.
This is a palette adjustment; panel gamma, orientation and fault-red constants
are unchanged. The colour array in Core/Src/device_settings.c now follows the
screen directly: indices 0–3 are the first row, 4–7 the second row and 8–11 the
last row. Each entry has a colour name and row/column comment for manual edits.
There is no separate display-order lookup. Older saved IDs are translated on
load so existing colour selections retain their shades.

Display initialization explicitly loads RGBSET (0x2D) with all 128 conversion
entries after COLMOD=0x55: 32 red levels, 64 green levels and 32 blue levels.
Red/blue expand five bits to six by replicating the MSB; green maps directly.
The ILI9341 datasheet lists this LUT as random after power-on/hardware reset
(section 8.2.23, page 115), so leaving it unprogrammed is an initialization gap.
This removes reliance on those contents; whether it explains this panel's weak
intermediate red still needs a hardware check. No palette entries are changed
by this fix. Tests inspect the command, all data bytes and the following
MADCTL/display-on sequence, including the near-full red levels in D81F–F81F.

Rectangle outlines and arrows preserve the pixels behind them. Earlier driver
routines overwrote rectangle interiors and arrow surroundings with black,
which broke the white background despite correct theme/text arguments. Actual
SPI-stream pixel tests now cover white and black backgrounds, preserved content,
both arrows, all three text paths and degenerate rectangle thicknesses.

UI -> SCREENSAVER opens Type (first) and Time (second). Type uses one four-tile page. Time uses the normal keypad (whole
seconds, 0=OFF or 10–300); type offers TIME TRAVEL, BOUNCE, RAIN and STARS. Each picker uses
BACK/OK for its local draft; menu SAVE persists the changes and CANCEL discards
them. The saved timeout applies on the main screen and in menus, colour/type
pickers and numeric editors. Any raw touch resets inactivity, even if a stable
screen coordinate cannot be read. Calibration is exempt while its targets run.
On timeout, blank clears the LCD to black (the backlight remains on); animations
move small shapes in the selected accent colour. RAIN spreads falling drops
with dim trails across the full screen, drifting horizontally to vary the columns
used over time. Existing saved SWEEP selections automatically use RAIN. Touch anywhere to wake. The
whole wake contact is consumed, including a long hold, before restoring the
previous screen with pending edits intact. No control is triggered by waking.
The timer uses wrap-safe tick differences; animations update at most every 80 ms,
with touch polling every 10 ms. Idling/waking alone do not write flash; a pending
stopped-height checkpoint can be committed once coasting has settled.

When changing limits, adjust any presets that would fall outside them before
pressing SAVE. Invalid combinations are reported without changing saved data.
Save errors keep the draft open for retry or cancellation.

Holding LIFT or LOWER now commands hardware PWM using the independently saved
raise/lower speed percentages. Releasing, leaving the button or losing a valid
touch sample stops output. Direction reversal has a stopped interval and PWM
starts after direction setup. A SysTick command lease also stops stale commands.
See MOTOR_BRINGUP.md for timing, faults, current sensing and direction setup.

Page 9 MOTOR TEST combines manual output holds and live encoder values; the
page-8 DIRECTIONS replaces the encoder-only entry. See ENCODER_BRINGUP.md.

Raise/lower current thresholds are now enforced in both manual views and preset
moves. M1/M2/M3 drive to their saved heights after a measured absolute reference
is entered by tapping SET HEIGHT on the main screen. The readout is live encoder
height, not the former static preview. Soft height limits apply once referenced.
The stopped height is saved to NVM and restored after normal power-up. Encoder
ZERO/scale/sign changes require a new reference. A dirty marker records unfinished
movement; interrupted moves require height confirmation after reboot. Physical switch role/polarity interlocks are implemented; automatic homing remains
unimplemented. See MOTOR_BRINGUP.md for cutoff timing and limitations.
The former ADC setup on PA1–PA3,
USART on PB6/PB7, and PA0 status-LED writes were removed because those pins have
different functions on this board.

Calibration and settings share bank 1, page 31 (`0x0800F800`–`0x0800FFFF`), the last
2 KB page of the STM32G431K8's flash. The linker limits firmware to the preceding
62 KB, including load images for initialized RAM data. Do not replace this
linker reservation when regenerating project files. Versioned records include
dimensions, orientation, CRC and a final commit marker. Saves append a combined
record to one of 15 slots and erase the page only when it fills. Incomplete
appends are ignored in favor of the previous valid record; when none exists,
startup enters calibration. The previous firmware's 64-byte calibration record
is still read, so this upgrade does not require recalibration. Version-1 records
copy the shared current limit to both directions. Version-2 records default the
colour to grey, and versions 1–3 default the screensaver to 60 seconds / blank.
Version-4 records retain the screensaver configuration too. Versions 1–4 all
load the new encoder scale as NOT SET; the old revolutions/cm value is never
reinterpreted as counts/cm. Version 5 reuses the old reserved byte for the
configured flag, without changing the record size. Version 6 adds independent
text, highlight and value colours in previously unused padding. Versions 1–5
retain their old accent for boxes and text, with green highlights and values;
version-5 counts/cm and its configured flag are preserved. Version 7 uses the former reserved byte for Light/Dark mode, defaulting older
records to Dark, and migrates replaced palette entries to nearby hues (mint/lime
to green, silver to grey, gold to yellow). Other palette IDs keep their role,
independent of the new visual order. Version 8 reduces the palette to twelve
reference colours, mapping removed shades to nearby retained colours while
preserving the Light/Dark bit and all other settings. Version 9 renumbers the
palette IDs to match swatch positions and the source array. Records from versions
1–8 translate all four colour roles into this order, preserving shades, mode,
calibration and other settings. Version 10 appends independent motor/encoder
reversal flags, defaulting all older versions to Normal while retaining all other
configuration. Version 11 appends stopped height and saved/dirty metadata,
defaulting older versions to unknown height while retaining all existing fields.
Version 12 adds deceleration distance, defaulting versions 1–11 to off without
changing their saved height, directions or other settings. New saves use version17 in the same128-byte slots. Version15 extended settings to
64 bytes, version16 reused role/contact flags, version17 adds OFF/Time travel and
proportional runtime semantics. Version14 added persisted full-travel reference time
(1–3600 s, default 120); settings grow to 52 bytes with the old 48-byte prefix preserved. Version 13 uses a former reserved byte for Min PWM;
versions 1–12 default it to zero while retaining height, deceleration and settings. Normal boot only reads flash;
referencing and stopped-height checkpoints now also append records. Settings changes and
recalibration preserve each other.
If a calibration save fails, its mapping remains usable in RAM until reset.

To recalibrate, tap the gear and select SCREEN CALIBRATION. For recovery from an
incorrect mapping, hold any part of the screen during startup for two seconds,
then release and follow the targets. A full-chip erase also removes calibration;
selective firmware programming can preserve it. The record is tied to the
current display orientation, so changing that orientation triggers calibration.

The XPT2046 uses 1.172 MHz SPI (DIV128), with explicit CS guard time and correct
12-bit sample alignment. Display writes restore DIV16 (9.375 MHz).

Switch to this branch in your local Touch checkout, refresh the project in
CubeIDE, clean and rebuild, then flash the newly built ELF using the existing
STM32G431 debug configuration. Code regeneration is not required to test it.
The display module's hardware jumpers must route its signals as drawn in
`Display.kicad_sch`.

Run the host checks with Python 3 and GCC:

```sh
python3 tests/test_encoder.py
python3 tests/test_limit_switches.py
python3 tests/test_switch_hmi.py
python3 tests/test_motor_encoder_hmi.py
python3 tests/test_motor_control.py
python3 tests/test_motor_hmi.py
python3 tests/test_board_port.py
python3 tests/test_display_timing.py
python3 tests/test_touch_calibration.py
python3 tests/test_settings.py
python3 tests/test_screensaver.py
```

The host tests cover GPIO startup, SPI ordering/decoding, affine mappings,
calibration screen flow, persistence, interrupted record writes, flash errors,
button feedback, menu/keypad navigation, numeric constraints, Save/Cancel,
legacy-record migration, quadrature counting/rollover/rate, relative travel,
live diagnostics with motor inhibition, idle timing and touch reset, all four screensavers,
wake-contact suppression, editor/menu restoration, journal rollover and linker overflow protection.
Syntax checks use the repository's STM32 headers. A full ARM build and physical
settings-menu tests have not been run here. On the board, test editing and
cancelling settings, then save values and power-cycle to check persistence.
Existing calibration should be retained. Confirm PWM/direction signals remain
low in menus, during calibration and while idle; follow MOTOR_BRINGUP.md for
manual command tests.


## Direction setup and measured current (driver branch)

Motion control page 1 -> DIRECTIONS opens the independent direction settings. Its two
large rows independently toggle MOTOR and ENCODER between NORMAL and REVERSED.
OK accepts the local draft; BACK discards it. The parent menu SAVE persists and
applies both flags; CANCEL discards the draft. Motion remains stopped in settings.
Motor reversal maps logical Raise/Lower to opposite physical INa/INb polarities,
retaining the logical speed setting, state labels, sense-leg selection and
250-ms reversal guard. Encoder reversal changes future decoded deltas/rate/sign,
without jumping accumulated counts. Combined Motor test provides held jog; Limit switches diagnostics is read-only. Manual scale remains under Calibration overrides.

MOTOR TEST shows CURRENT in the former cnt/s row; COUNT, REL cm, A/B/X4,
output/encoder status and all large controls remain. Current is an ADC measurement
estimate, shown in amps with two decimal places. OFF means no active driven
current measurement, NO DATA covers unavailable/settling/failed acquisition, and
CS LIMIT means at least one sample approached the ADC rail. Saturation can be
an out-of-range sense signal or a driver diagnostic; it is not classified as a
specific motor fault. No plausible current number is fabricated for these states.

U3 CS goes through R10 (2.2 kohm series) to PA0; R11 (820 ohm) is its burden.
ADC1 channel 1 runs at 15 MHz, 12-bit, 247.5-cycle sampling, continuous conversion.
MotorIO_CurrentInit owns its setup (as the TIM2/TIM4 backends own their setup);
Touch.ioc describes the same resources for regeneration. A foreground read takes
32 fresh samples (~0.55 ms), with a 2-ms total wait timeout and a 10-ms start/leg
settling allowance. Current sensing does not mask interrupts or renew motor
commands. A stop/direction/duty change during acquisition invalidates that result.

Conversion uses nominal VDDA=3.3 V and VNH7070AS Iout/Isense K=1540. This is not a
calibrated meter: K varies with current, device, temperature and supply; the ST
sense table is specified at 7–18 V whereas this board's rail is labelled S19V5.
Compare against an independent current measurement at the actual supply/load
before relying on protection thresholds. Software raise/lower settings now act
as latching shutdown thresholds using this same nominal estimate, not calibrated
current regulation. Clipping or missing/stale sensing also stops the motor.
The nominal 0.1-A default may trip at startup; deliberately set each threshold
for the measured motor/load rather than silently raising defaults.


## Preset deceleration

Open Motion control / Speed profile / Deceleration / Distance. It affects preset
target approaches and referenced manual/diagnostic approaches to configured bounds. With D=5 cm, a 20-to-50-cm move
holds the configured duty through 45 cm, then ramps linearly toward MIN PWM; at 50 cm stop. With 50% programmed PWM
and a 20% minimum, duty is 50% through 45 cm, then 44/38/32/26% at
46/47/48/49 cm, and zero at the target.
Moves shorter than D start decelerating immediately over their whole distance.
D=0 preserves the previous constant-duty behavior. Accept with OK, then menu SAVE.

This is a position-linear PWM ramp, not feedback-regulated physical speed.
Minimum PWM is beside Distance under Deceleration, range 0–100% in 1% steps.
The effective floor is min(MIN PWM, logical raise/lower cruise duty), so a higher
floor never boosts a lower programmed speed. Zero preserves the previous ramp.
Manual/diagnostic holds now use startup ramp and referenced software-bound
approach; zero speed remains stop. Whole-percent duty rounds upward; target/stop/fault always switches output
off regardless of the floor. Choose the minimum from actual motor/load tests;
a floor below the necessary torque still triggers the 1-s no-progress stop.
Encoder resolution and mechanical coast still limit smoothness/final accuracy.

Latest menu refinement: Motion page 1 now places Current envelope bottom-left and
Mode bottom-right. Current sensing diagnostic is removed; measured amps remain
in Motor test. The encoder override reads ENCODER / MAN or CAL plus ratio on separate lines. CAL identifies actual learned
height calibration. Row text is vertically centred; screensaver type
shares the Time number's right edge. A successful Reset hold hides the button
before release, while release/new-command gating remains in effect.


## Current limit-switch support (2026-11-28)

BOT_filt PA9 / TOP_filt PA10 already GPIO inputs, external 10k pull-ups/RC;
no .ioc/pin/clock change required. NO closes GND at stop, NC opens GND at stop.
Directions now four tiles: Motor/Encoder/Limit swap/Switch type. Default normal/NO;
roles and polarity independent, persisted v16 in former reserved bytes 34/35.
Controller stops toward asserted switch each 1-ms tick, including setup, presets,
unreferenced holds and height teaching, while allowing retreat. Both active blocks
both. Stable20-ms release and release/new command prevent bounce-held restart.
Diagnostics / Limit switches is live motor-stopped. No auto-homing/height assignment
or relay/diode hardware change. NO disconnected contacts cannot inhibit movement;
NC disconnected contacts appear active. Check mapping/polarity stationary first.
Calibration flicker/review details, moved Current height and envelope swap are
implemented/offline-tested. See docs/SESSION_STATE.md for current evidence and
bench steps; earlier bring-up sections are historical where superseded.


Latest diagnostics refinement: one combined Motor test (former Encoder entry was
identical apart from title), top-right Diagnostics tile empty. Fault / Reset now
has a guarded 3-second held reset using the same eligibility as Home, immediate
button removal on success and release/fresh-command gating. Preset home hint
TOUCH TO STOP moves y130->125. No pins, .ioc, clocks or NVM-format changes.
25 host suites/header syntax pass; target build and bench verification pending.


## All collected UI/runtime refinements completed (2026-11-28)

Time travel/type 0 replaces Blank; time 0=OFF, positive 10–300 s. One four-tile Overrides
page, CAL/MAN-only Encoder tile with ratio/unit inside editor, current height bottom-
left. COLOURS/SCREENSAVER TIME and other concise titles. Motor test keeps numeric
x110 and cmx286, value tail bounded before unit. Proportional preset budget uses
configured Max-Min, actual count distance,10% margin and added ramp/setup/reversal.
Config v17 preserves64-byte layout/records/CRC and existing settings; former type 0
intentionally animates now. No pins/.ioc/clocks changes.

Actual Arm GNU 13.2.1 -Os link succeeds at 61180/63488 flash bytes and 21728/32768
linker RAM bytes. 26 host suites pass; report in docs/ARM_BUILD_REPORT.json and
reproducible isolated build script in scripts/check_firmware_build.py. Earlier
no-ARM-build notes are historical. CubeIDE 14.3 image may differ: verify its link
size and then bench-test. No new hardware validation claimed.

## Independent watchdog (2026-12-06)

IWDG is software-started in USER CODE before clock/peripheral waits, with early
OFF GPIO setup. CMSIS/LL module: Core/Src/watchdog.c; no generated HAL IWDG init.
Keep this source and the main/SysTick/ui_delay hooks when regenerating the project.
Existing IOC mapping and nominal LSI32000Hz are unchanged. See docs/WATCHDOG.md
for2s timing, reset notice and debug-freeze policy; docs/RELEASE_VALIDATION.md
contains the pending motor/USB/watchdog hardware tests.
