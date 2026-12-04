# USB timing investigation — 2026-12-04

Baseline firmware driver181d4f4 (runtime b10b922), GUI main78057ab
(runtime30338ff). Firmware and GUI now share development in one conversation,
but remain separate repositories. Hardware FLRHW/Desk_controller is read-only.

## Reported hardware evidence

USB enumeration/permissions and detection work.20 STATUS requests took0.55–2.91ms
(mean2.09ms);600 STATUS requests at95ms spacing passed through the real GUI backend.
Height, presets, motion and current reflected physical-touchscreen operation.
Occasional idle STATUS timeouts recover. ACQUIRE appears successful, followed by
JOG timeout75ms with no motion; example sequence327. GUI sends one request at a
time, with at least10ms after each reply. These observations precede this fix.

## Reproduced foreground starvation

ACQUIRE sets ownership and starts its ACK before returning to hmi_main.
The ownership-change path then called draw_ready_screen, repainting all Home.
USB interrupts can deliver the ACK and queue JOG while that synchronous SPI drawing
continues, but only DeskUSB_Poll in the foreground can execute/acknowledge JOG.
320*240*16/9375000 =131.072ms for background pixels alone, excluding other tiles,
text, commands and CPU overhead. Thus10ms host spacing cannot solve this path.
The timing regression on unchanged firmware reproduced ACQUIRE OK, JOG queued,
75ms deadline missed, PWM still OFF. This is a deterministic firmware defect
consistent with the hardware report; a bench retest must confirm it explains the
reported instance. Full redraws on ownership release can also delay STATUS.

Implemented: keep the already visible Home screen and repaint only the status/
stop-message region on acquire/release. Poll USB between the small LCD patches.
No nested USB polling was added inside display or flash driver functions.

## CDC and command mailbox

ST USBD_CDC_DataIn deliberately retains TxState after64 data bytes, queues a
zero-length packet, then clears TxState on the second completion. The existing
wrapper was correct to wait for both; its no-op completion callback is valid
because foreground reads the volatile class TxState. Do not clear TxState at the
first completion or remove the ZLP. The response must stay immutable until then.

Previously a poll finding a completed reply still skipped a queued next command,
then retired the response at its end. It required a second foreground poll.
Now retire completed data/ZLP at poll entry, so that same poll can take a queued
command. Actual ST class + CDC wrapper tests verify both completion stages, busy
buffer retention, repeated replies and OUT endpoint rearming. No CDC source,
packet size, protocol, endpoint or ISR motion/flash behavior changed.

One mailbox and one reply remain intentional. A second queued frame before the
first is consumed aborts ownership/discards the overflow; invalid CRC is ignored.
The observed single JOG can wait in the mailbox without being lost. The old tests
used instant LCD/flash and manually cleared TX busy, missing the real timing.

## Persistent-height preparation and limits of timing evidence

JOG/PRESET/TARGET still call usb_prepare -> height_prepare_motion -> height_store
before enabling drive. A clean checkpoint needs a dirty record committed first;
no-op if already dirty. Config v21 is168 bytes (21 doubleword programs),11 slots
in the reserved2KB page. Full page requires synchronous erase before programming.
Flash is single-bank; the operation can stall code and IRQ execution. The
vendored HAL has a1000ms flash wait timeout. This callback can therefore delay a
reply beyond75ms, particularly on an abnormal flash operation; there is no proven
universal75ms firmware acknowledgement bound. Its actual board latency has NOT
been measured, and it is not proven to be the reported failure's cause.

The new HMI timing test injects LCD wire time, IRQ-only reception while drawing,
and2ms data/ZLP ownership. It measures14ms JOG ACK with3ms injected programming,
and54ms with an additional40ms injected page erase. These are synthetic scenarios,
not measured flash maxima, CPU/SPI overhead bounds or a simulation of single-bank
IRQ/SysTick stalls. They exercise real HMI, NVM journal and motor/protocol code.
No early movement ACK or dirty-marker bypass was introduced to hide flash cost.

Separate regressions inject80ms preparation and STOP/disconnect, and300ms
preparation without cancellation: none permits a late motor start. The existing
post-prepare checks reject lost link, abort, touch or elapsed300ms. An exceptional
75ms host timeout still requires STOP/close; the GUI already performs this and
never retries movement automatically. General modal redraws/saver transitions and
flash can still delay read-only STATUS, so existing idle-only recovery is retained.

## Validation and bench work

All61 firmware host suites pass (59 existing plus timing and actual-class ZLP).
Four GUI tests pass: Linux PTY with actual Transport (fragmented/noisy replies,
10ms guard,75ms timeout and no retries), controller sequencing and actual extracted
Qt action/focus/hide handlers (manual cancel, preset continuation). PTY substitutes
only unsupported DTR ioctls; it is not USB hardware. Qt rendering/event delivery
was not executed; PyQt5/PySide6 are unavailable in the agent environment.

Actual ARM GNU14.3.1 -Os/single-partition LTO: FLASH62464/63488B (1024 free),
RAM25000/32768B (7768 free); text61960,data504,bss24496. No new hardware result.
300ms watchdog, independent motor lease, protections, persisted settings format,
GUI75ms timeout/95ms cadence/10ms guard, focus policy and no-retry policy unchanged.

Next: pull firmware driver, Clean/Build/flash, repeat idle polling, then controlled
Raise/Lower/release/focus-loss and M presets/minimise. Confirm local-touch takeover,
STOP, unplug/heartbeat loss, fault/reset and stopped-height persistence. Repeat
starts enough times to cross a journal rollover. If timeouts persist, capture
opcode/sequence and latency with the flashed commit, including whether the board
was waking/redrawing or saving; do not automatically resend a movement request.

## Subsequent hardware report and saver fix

The user reports Raise/Lower and M buttons now work on the timing-fix delivery.
Screensaver then left Home unavailable and GUI controls disabled. Firmware
source e9057a15849e2a8d623f946015695bceb4751ff4 makes DTR wake/keep the display
awake without granting motion ownership. Cooperative8-row Home/saver clears keep
USB polling active during wake.62 firmware suites and ARM14 build pass; synthetic
wake STATUS max8ms, not board latency. New wake behavior is hardware-pending.
GUI5 tests pass; no runtime/timing/protocol change. See latest SESSION_STATE.md.
