# Current session state

Date: 2026-11-28. Repository: FLRHW/Touch. Branch: `driver`.
Implementation source commit: `ad4d07f1a019a601c62b2791ba13108a0f691559`.
A following documentation commit records this source; `git log -1` gives branch
tip. Parent 34c7572c; previous source 7878d680. Draft PR #3 targets
`port/desk-controller`; do not merge without user instruction.
User explicitly authorized implementing all remaining recent refinements together
and bringing handover/state up to date. Nothing from that collected list remains
planned-only. Long-term backlog remains separate; see BACKLOG.md.

## Implemented in this delivery

| Request | Current behaviour |
| --- | --- |
| UI-10 Time travel | Replaces Blank/type 0 with 16 outward accelerating star streaks; integer-only, no framebuffer/per-star RAM. Actual ARM memory budget verified. |
| UI-10 timeout 0 | 0 disables saver, leaves UI on; row shows OFF. Otherwise 10–300 s/default 60 s. Wake contact fully consumed. |
| UI-11 titles | COLOURS, THEME, SCREENSAVER TIME/TYPE; no ancestor breadcrumbs. CALIBRATION RESULTS/ADJUST, LOW/HIGH POSITION and RAISE/LOWER POINT 3 retain needed context. |
| UI-12 Overrides | One four-tile page: Encoder top-left, Restore cal top-right, Set current height bottom-left, empty/non-interactive bottom-right. No Next/pagination. |
| UI-12 Encoder badge | Only label+CAL/MAN on tile; active ratio and cnt/cm inside editor. Manual-warning/provenance/draft/Restore behaviour retained. No learned calibration shows NO CAL. |
| UI-13 height unit | Combined Motor test values stayx110, HEIGHT labelx14, cm unitx 286. Value/tail clear endsx 275, preserving 11px gap and unit. |
| FW-09 timeout | Full-travel setting 1–3600 s/default 120 refers to configured Max-Min span. Preset budget proportional to actual count distance with 10% margin, plus ramp time and actual setup/reversal delay. |

All earlier changes retained: combined Motor/encoder test (only title differed),
Home and menu Fault/Reset with continuous 3-s held acknowledgement and health gates,
immediate button disappearance/release consumption, TOUCH TO STOP at y125,
software-limit deceleration, NO/NC and role-swap switches active during teaching,
calibration review heights/limits/presets, cached live values and height persistence.
User palette F816/C81B, independent directions, screensaver themes, touch mapping,
current limits, configured physical/operating travel distinction remain intact.

## Runtime engineering decisions

User confirmed full travel means configured Min/Max span, not calibrated physical
travel, and to add ramp-up/startup/reversal delays. Travel allowance uses decoded
counts so fractional start positions are retained:

`ceil(distance_counts * full_time_seconds *110000 / ((max_cm-min_cm)*scale_centi))`

This is milliseconds with 10% applied once. Add ramp_up_ds*100. Runtime clock starts
once actual direction setup finishes (even at 0 PWM in startup ramp), so actual
setup/reversal wait is excluded from the travel clock/added to total duration.
Ramp is counted once, not added after waiting for nonzero duty. First drive tick
can occur after setup even for a 1-ms rounded-up travel allowance. Budget captured
once per preset under lock. Already-reached targets never energize. Inward
recovery from overtravel uses actual distance. Bound numerator (distance<=2e9),
reject excessive budget>UINT32_MAX/2 instead of wrapping. Manual/diagnostic/teach
holds excluded from preset runtime; independent progress/current/lease/encoder/
wrong-direction/target/physical/software-limit guards unchanged. No automatic retry.
Near presets intentionally get shorter timeout than before; full-time setting
needs to represent the intended duty/load/decel conditions. It is not speed control.

## Persistence

Config v17, still 64-byte DeviceSettings/128-byte records/CRC 112/15 slots in reserved
2-KB page; offsets and linker regions unchanged. No added fields. v17 stamps OFF/
Time travel and full-span runtime semantics; older positive values and existing
calibration/palette/directions/switch flags remain. Old Blank ID 0 now intentionally
selects Time travel. Default 60 s/default 120 s unchanged. v1–16 migration tested,
including independent constructed16 record and17 OFF round-trip. Downgrading can
ignore newer records; do not assume rollback preserves newer configuration.
No .ioc/pin/clock/PWM-frequency/new compiled source unit changes. No flash in motion.

## Validation and measured memory

All 26 Python/GCC host suites pass. New test_remaining_ui.py covers actual tile/
editor/title/OFF/unit geometry and save behavior. Runtime tests updated for exact
1/120/3600 full-span cutoffs+10%, configured-vs-physical span, fractional/very short
moves, zero distance, actual full/partial reversal wait, ramp once, overtravel,
tick wrap, manual exclusion and independent current/lease/stall. Saver tests cover
all four animations in both themes, drawing bounds, disabled idle beyond timeout,
raw touch/wake consumption, no flash writes and existing rain coverage. Migrations,
calibration, palette, current/ADC, encoder/PWM, fault reset and prior regressions pass.

Real Cortex-M4 target compilation/link succeeded with Arm GNU Toolchain 13.2.Rel1
(13.2.1), -Os, hard-float, nano/newlib, section GC, same Debug source set and real
62-KB linker script. FLASH 61180/63488B, 2308B free. Linker RAM 21728/32768B, 11040B
free (data428+bss21296 plus 4-byte alignment; reserved heap/stack included).
Time travel adds192 flash bytes against same build with its drawing calls removed;
32-byte const directions and48-byte individual function stack frame, no per-star RAM.
This does not prove whole-program peak stack or hardware behaviour.

`docs/ARM_BUILD_REPORT.json` records compiler, image size, per-source hashes and
linker hash. `scripts/check_firmware_build.py` reproduces the target source build
from a complete checkout into an isolated directory, emitting ELF/map/.su/JSON.
Example (one command):

```sh
python3 scripts/check_firmware_build.py --toolchain-dir /path/to/arm/bin --out /tmp/touch-build
```

The earlier unavailable-ARM-toolchain limitation is superseded by this target
build. CubeIDE 14.3 may produce a different image; verify its own size/link too.
No CI run or board programming here. All new features remain hardware-unvalidated.
Earlier user reports establish basic fitted motor/preset/height persistence and
identify old UI issues; do not infer new cutoff/accuracy/animation validation.

## Latest memory audit (firmware unchanged)

User requested Time travel contribution, all blocks>10% and unused-code review.
Audit references the same implementation ad4d07f1 and ARM_BUILD_REPORT image;
MEMORY_AUDIT.md/JSON records measurements and isolated what-if links. No production
firmware changes, hardware tests or regression/CI rerun for this read-only audit.
Time travel 192 FLASH bytes/0.30%, no per-star static RAM,48-byte function stack;
32-byte const table included in 192. Disjoint FLASH blocks>10% of 63488B: HMI 17399,
font 11776, USB 9993, motor/PWM/current 6588. Shared pooled literals kept separate.
RAM blocks>10% of 32768B: active TFT text buffer 14720, USB state/buffers 4924.
Current total 61180 FLASH/linker RAM 21728 unchanged. Threshold is capacity, not
percentage of used bytes; per-screen deletion costs are not inferred from inlining.

Actual isolated comparisons: printable ASCII font+fallback saves 7388 FLASH; USB
initialization/IRQ removed saves 10116 FLASH/4936 data+bss; obsolete row-render paths
save 144 FLASH. Not applied and not hardware/regression-validated; do not add savings
blindly. Generic display helpers/CDC transmit already GC-discarded, alternate font
commented out. USB enumerates but has no desk command/telemetry consumer. Renderer
buffer is live and requires a code change to shrink safely. Any optimization is
future work requiring scope/feature decisions and validation, not part of this audit.

## Remaining project backlog and limitations

Only long-term unimplemented work remains: envelope Points 1/2 timing/interpolation
(await user current-shape measurements), timed/no-encoder mode/calibration, motor
sounds, additional current-limit-specific UI policy, TVS/relay/diode hardware work.
Do not treat these as part of the completed recent-refinement list.

- Physical switches remove drive, not mechanical inertia; no certified protection,
  hardwired inhibit, automatic height reference or end-stop seeking. NO unplugged
  wires look inactive; NC unplugged wires block. Verify saved type/role mapping.
- Software-limit decel needs valid height; explicit teaching bypasses it but retains
  physical switches/current/lease. Wrong scale/reference/sign or missing encoder
  edges can invalidate software height. Off-power movement cannot be observed.
- Nominal current K1540/R820/VDDA3.3V needs comparison; default 0.1A may trip startup.
  Plausible stuck-zero sensing is not detected. PWM is not regulated speed; stall
  guard 1s after ramp can reject very slow/coarse motion or too-low minimum duty.
- Single-page journal rollover is not power-fail atomic. Interrupted movement
  requires height confirmation. Code headroom is 2308B in measured build; check
  future compiler/feature changes and RAM/stack, not just source-file size.
- HTML prototype is older; committed firmware and handover are authoritative.

## Next bench steps

1. Pull `driver`, refresh/Clean/Build CubeIDE; check its62-KB image fit. Build
   products are generated; preserve any intentional local source edits.
2. Verify single Overrides page/empty tile, CAL/MAN badge, numeric editor/unit,
   Restore and immediate current-height NVM save. Check Motor test HEIGHT/value/cm
   separation while values change. Check concise menu titles and home hint y125.
3. Save screensaver time 0: UI must remain on past old timeout. Save10s, select
   Time travel: verify radial motion across panel, no artifacts, touch wakes once
   without activating controls. Verify saver disable/type after reboot and themes.
4. Set full-travel time from configured Min/Max span. With suitable safe motion,
   check nearby and longer presets, ramp/reversal overhead, target stop and timeout
   fault. Tune from actual duty/load/decel timing; separate progress guard remains.
5. Recheck NO/NC/role mapping stationary and directional cutoff/retreat, current
   sensing/cutoff, reset hold/refusal/release gates and calibration/reboot. Record
   exact flashed SHA and actual outcomes in both handover documents.
