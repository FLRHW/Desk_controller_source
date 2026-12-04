# Linked firmware memory audit

Date: 2026-11-28. Branch: `driver`. Audited implementation:
`ad4d07f1a019a601c62b2791ba13108a0f691559` (delivered tip fb27ac19).
Original compiler/build matches ARM_BUILD_REPORT_before_ascii.json: Arm GNU13.2.1, Cortex-M4 hard-float,
-Os, per-function/data sections and linker garbage collection. This is an audit;
no production firmware, pins, settings, NVM or hardware were changed.

Update2026-11-29: printable ASCII is now implemented in d05b2ec9; ASCII-checkpoint image53792
FLASH (9696 free), saving7388; RAM unchanged. All27 host suites and ARM link pass,
hardware pending. USB explicitly retained. The tables and variants below remain
historical audit measurements for ad4d07f1, not a new attribution of the ASCII image.
Direct-tile checkpoint used53476 FLASH (10012 free); unit/value-layout checkpoint
used53700 FLASH (9788 free); editor/Results/wake checkpoint used53728 FLASH
(9760 free). Initial production sound integration used56924 FLASH/21864 RAM. Sound status
checkpoint used57804 FLASH. Endpoint policy used57736 FLASH/21872 linker RAM. Envelope/acquisition
checkpoint used59512 FLASH/21944 RAM. 620ohm/taper checkpoint used59968 FLASH/21960 RAM. Previous50ms user/runtime
stop build used60924 FLASH (2564 free),21968 linker RAM (10800 free). Latest Sounds
toggle build f21dc660 uses59936 FLASH (3552 free),21904 RAM (10864 free):988 FLASH/64 RAM
saved net. Counter collection removal alone saves296 FLASH/64 RAM versus the same
source with host diagnostic instrumentation enabled. These
historical audit tables remain unchanged.
See SESSION_STATE.md and current ARM_BUILD_REPORT.json for implementation evidence.

Latest2026-11-30 source `46025bff98064a86f520310bc193ded1c92618fa` (envelope trip snapshot,
Reset highlight and8-A ceiling):60612 FLASH (2876 free),21928 RAM (10840 free),
+676 FLASH/+24 RAM versus Sounds-toggle image. Actual ARM link and41 suites pass;
new UI/evidence still hardware-pending. Historical feature-attribution tables below
are unchanged; they are not a fresh per-feature attribution of this image.

Latest2026-12-01 source `001854ddb16ddab494d9a223fac344bbc6bf3032` (prohibited outward-limit
notification):60724 FLASH (2764 free),21936 RAM (10832 free),+112 FLASH/+8 RAM
versus the envelope snapshot image. Actual ARM link and41 regression suites pass.
Timed-mode proposal is documentation only, and its eventual fit remains unproven.

Timed-mode delivery source `afd0728cffee71f31e5246b1b56865544b75c58d` uses60164 FLASH (3324 free),
22440 linker RAM (10328 free), text59660/data504/bss21936, with-Os **and LTO**.
The earlier60724-byte image was non-LTO; do not attribute the net difference to
individual features. The first timed implementation exceeded FLASH without LTO;
compiler/linker flags now match across CubeIDE and the reproducible build. USB
and all existing functions retained. Actual49-suite/ARM validation passes;
LTO/timed hardware behaviour and aggregate stack high-water remain pending.
Largest compiler-reported individual frame736B (hmi_main), not whole-call depth.

Source `f290e56a772109ef0ccb978065ceaa2090e1027e` adds independent Sound limit and sound-fault
snapshot:60824 FLASH (2664 free),22440 linker RAM (10328 free),text60320/data504/
bss21936 under the same-Os/LTO build. Delta:+660 FLASH, no RAM increase; snapshot
fields reuse padding and NVM byte42 reuses reserved storage (record size unchanged).
All51 suites and actual ARM link pass; hardware follow-up pending.

## Time travel

Removing only its drawing calls and letting the unused helper be discarded reduces
FLASH from 61180 to 60988 bytes: 192 bytes, or 0.30% of the usable 63488-byte program
region. Its 32-byte read-only direction table is already inside that delta; do not
add it again. No per-star static RAM/framebuffer. Individual helper stack frame 48
bytes; caller/interrupt peak stack is additional, not represented by this one frame.

## Every non-overlapping functional block over 10% of usable program flash

Percentages use 62 KiB=63488 bytes, excluding the 2-KiB persistent-storage page.
Actual image 61180 bytes; 2308 free. Blocks below include code/private constants/data
initializers, with cross-object merged strings kept separately to avoid double
counting. These are whole functional blocks, not independent deletion costs for
each menu/screen. Compiler inlining and shared code prevent exact per-screen
marginal allocation from a symbol table alone.

| Functional block | Flash bytes | % of 63488 | Scope |
| --- | ---: | ---: | --- |
| HMI/UI | 17399 | 27.41% | Home, settings, keypad, calibration/diagnostic screens, themes, screensavers; font excluded |
| Font bitmap | 11776 | 18.55% | 256 glyphs x 23 rows x 2 bytes, font11x 23 |
| USB virtual COM | 9993 | 15.74% | USB middleware/class, application callbacks/descriptors, PCD and low-level USB drivers |
| Motor/PWM/current backend | 6588 | 10.38% | motor_control.c and motor_io.c; encoder acquisition excluded |

No other individual disjoint functional block crosses10%. Other/shared totals
15424 bytes, spread among shared literals/alignment3358, touch/NVM calibration2006,
TFT driver1880, settings model1656, encoder1302, MCU startup/support and libraries.
Shared literals cannot honestly be assigned entirely to the object to which the
GNU map happens to attach the merged output string pool. Naively summing every
map input string range overcounts the linked image.

These components are active, not proven removable. In particular the motor backend
contains cutoff/lease/reversal/target/limit/fault logic. Its table size is not a
recommendation to remove protection. Font/UI costs and USB functionality are more
appropriate places to inspect before changing motor protection.

## RAM components over 10%

RAM denominator 32 KiB=32768 bytes. Linker allocation 21728, leaving11040; size's
data+bss 21724 omits 4 bytes of linker alignment. Linker heap/stack reserve 1536 bytes
is inside that allocation; actual peak stack needs a separate analysis/measurement.

| Functional block | RAM bytes | % of 32768 | Explanation |
| --- | ---: | ---: | --- |
| TFT text-render buffer | 14720 | 44.92% | areabuff[23*320*2], actively used by whole-string rendering |
| USB runtime/buffers | 4924 | 15.03% | RX/TX, USB/PCD/CDC state, static class storage and string descriptor |

No other disjoint RAM component exceeds10%. The big text buffer is live, not
unused. Reducing its declaration alone would overflow existing whole-string pixel
writes. A renderer change to scanlines/individual glyphs could reduce it greatly;
SPI/DMA ownership, rendering/flicker and worst-case string geometry need testing.
No such renderer change was made in this audit.

## Unused source and retained-but-unused capability

1. **Already eliminated:** the discarded-section map contains ILI9341_DrawStringD,
   ILI9341_DrawStringDot, drawD, eraseTrace/drawTrace, CDC_Transmit_FS, and many unused
   HAL/LL functions. They contribute zero linked code bytes. Removing these source
   definitions can tidy the project but does not reclaim their nominal object size.
   The alternate font16x 24 table is commented out and not compiled; also zero cost.
   Debug sections are not programmed flash, regardless of ELF file size.
2. **Unused glyph coverage retained:** all 256 font11x 23 glyphs are kept because
   drawing dynamically indexes one table. Current UI/static text and generated
   numeric fields use ASCII; control/extended glyphs are not used by those paths.
   Printable ASCII 32..126 needs 95*46=4370 raw bytes instead of 11776 (7406 reduction).
   A comparison build with guarded '?' fallback measured 7388 bytes net FLASH saved
   after lookup overhead:53792-byte image, RAM unchanged. This changes the general
   glyph repertoire; it is a candidate optimization, not an applied/hardware-tested fix.
3. **USB serial enabled without application commands/telemetry:** main initializes
   USB, and USB_LP_IRQHandler calls PCD. Those live roots retain the stack. CDC
   receive only rearms reception; no desk command parser/data consumer. Application
   transmit has no caller and is already discarded. USB enumeration/virtual COM is
   still real functionality. An isolated build removing initialization and the
   PCD IRQ call measured 10116 FLASH bytes and 4936 data+bss bytes saved (the small
   difference from block attribution comes from shared/support/alignment changes).
   Image 51064 bytes, data+bss 16788. Removing USB should be an explicit product
   decision with .ioc/IRQ/clock and host-enumeration checks, not an automatic cleanup.
4. **Retained table-unreachable UI branches:** current row-style menus contain
   fields/type only, but old row handling for Current height/Restore/unimplemented
   items remains in the generic renderer. Current versions of these items use
   tiles. A comparison removing the old row paths measured 144 FLASH bytes saved
   (image 61036), RAM unchanged. Small genuine cleanup candidate; future row actions
   would need the corresponding renderer contract. Production source unchanged.

Comparison builds were separately linked against the same real 62-KB script and
original other objects. They were not flashed or treated as fully tested variants;
no host regression suite/CI rerun for this documentation-only audit. Savings from
separate variants should not be blindly added, because code/string sharing and
alignment can change when combined. MEMORY_AUDIT.json records attribution/variants.

Calibration/Home UI delivery2026-12-01 source `133711c8ce92faa4f8e4e46b710e2d7bca758522`:61192 FLASH
(2296 free),22440 linker RAM (10328 free), text60688/data504/bss21936.
Actual ARM -Os/LTO link and53 regression suites pass. Delta+368 FLASH/no RAM
versus f290e56a; historical per-feature tables are not re-attributed.

USB Home delivery2026-12-02 source `d043384316630bf55af8a64b6d12dae802b655e5`:63404 FLASH (84 free),
20632 linker RAM (12136 free), text62900/data504/bss20128. Actual ARM GNU13.2.1
-Os/single-partition LTO link and58 regression suites pass. Delta+2212 FLASH/-1808
RAM versus133711c8; buffers shrink from1KB each to64B each. New protocol state and
LTO layout also contribute; this is not isolated feature attribution.
The reproducible script and CubeIDE link use -flto-partition=one. Both modes remain.
Margin is compiler-sensitive; optional mode-specific builds are discussed, not
implemented. No NVM region or safety feature was removed to achieve this fit.

GCC14 fit delivery2026-12-04 source `b10b922ff5890147cfdd821cd00accf3c5966bf5`:
font rows are losslessly dictionary/RLE encoded (176B+971B) and expanded into
4370B RAM once in display initialization. All original95 glyphs/2185 rows remain
bit-exact. Net FLASH savings3120B on GNU14 (65740 ->62620),3116B on GNU13
(63404 ->60288). Net linker RAM+4368B to25000B (7768 free). GNU14 free FLASH868B;
GNU13 free3200B. All59 suites and both actual ARM builds pass; hardware pending.
No controller/USB/protection feature removed and no compiler-flag trial retained.
The user ST14 source build failed by2168B, upstream14 baseline by2252B; compiler
variant/build-order difference noted rather than claiming exact ST replication.
