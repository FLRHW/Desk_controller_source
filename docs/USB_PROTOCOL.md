# USB desk control — DT protocol v1

Firmware repository: [FLRHW/Desk_controller_source](https://github.com/FLRHW/Desk_controller_source).
Active branch: `driver`; the migration snapshot is also on `main`.

Scope: firmware-side interface for the Home GUI in FLRHW/Desk_controller_GUI.
Both software projects are developed together; hardware is read-only in FLRHW/Desk_controller.
The board owns all motor logic, current envelopes, switches, limits, ramp/deceleration,
position estimation/referencing, faults, melodies and flash persistence. A GUI sends
requests and displays returned state; it must not implement another motion controller.
This is a semantic interface, not screen pixels or injected touchscreen coordinates.

The first implementation covers Home: status, held Raise/Lower, M1–M3, arbitrary
whole-cm targets, Stop and the held fault reset. It exposes all25 numeric settings
read-only. Settings writes, colour/theme/contact configuration and remote guided
calibration are **planned**, not implemented. The physical UI remains fully usable. Setting current height, accepting a stale
saved estimate and commissioning remain physical-UI operations in v1.
A 1:1 GUI of every settings/calibration page will be built in later steps, with
validation and committing still performed by the board. No GUI is included here.

## Transport and host behaviour

- Existing USB Full Speed CDC ACM virtual serial port (`/dev/ttyACM*` on Linux,
  COM port on Windows). Manufacturer FLRHW, product Desk Controller. VID/PID remain
  ST's existing0x0483/0x5740; MCU-derived serial number is retained. Identify by
  serial number and a valid DT reply rather than VID/PID alone.
- Open the port exclusively,8N1, e.g.115200. There is no physical UART baud limit;
  GET_LINE_CODING reports1152008N1, SET_LINE_CODING has no motion effect.
- Assert DTR. Begin with STATUS and await its reply, then ACQUIRE before motion.
  Discard queued writes and flush input/reset the frame decoder after reopening.
  Closing DTR, USB deinitialization/reset/suspend/disconnect revokes control. After
  suspend/resume, close/reopen the port, assert DTR and acquire a new session.
- **One outstanding request at a time.** Read the complete reply before sending
  another request. USB packets/read calls are not application-frame boundaries.
  The firmware retains one command mailbox and one response. Overflow aborts
  remote control rather than executing a backlog. Never pipeline or flood requests.
- During USB control, send a valid KEEPALIVE every100ms. The board revokes the
  session after300ms without an accepted keepalive/start/reset request. STATUS
  and FIELD reads do not renew motion. Stop sending keepalives immediately on
  a released jog button, GUI shutdown, transport error or uncertain
  acknowledgement, and send STOP when possible. Focus loss/minimise cancels held
  jog/reset controls; it must NOT cancel an automatic preset. Preset keepalives
  continue while the window is inactive/minimised. For a held jog, send JOG once,
  renew while held, and STOP on release. A fresh acquisition is required afterwards.
- Stop-and-wait reads/processing must finish comfortably within100ms. Suggested
  status polling is5–10Hz, interleaved with keepalives, never an unbounded stream.
- A local raw touch cancels USB control, consumes that stop contact and requires
  a new press before local movement. Settings/calibration, diagnostic motor tests,
  startup recovery reject new USB acquisitions. Opening the CDC port with DTR
  wakes a screensaver and keeps the display awake while connected; closing DTR
  restores the ordinary inactivity timeout. Wait for the Home-available flag
  after redraw before acquiring. DTR alone never authorizes or renews motion. Queries and global STOP are serviced cooperatively
  wherever the UI services its delay loop; USB cannot start motion in modal pages.
- USB-controlled moves use the existing50ms user-stop taper on STOP, loss of
  heartbeat or local touch. Current/ADC/switch/other protection stop priorities
  are unchanged. The independent existing50ms foreground motor lease also remains.
- Main-context service performs every motor/NVM action. Receive callbacks only
  frame/copy commands and latch cancellation. STOP cancellation is handled before
  response backpressure; its acknowledgement can be delayed by an unread reply.
  CRC errors/noise cannot renew a lease or command motion. USB is not a separate
  hardware emergency-stop channel. A still-held local jog remains an active local
  command source and may renew after a global user stop; USB does not latch out
  physical controls. Remote-owned commands cannot resume after session revocation.

After an IWDG reset, the local WATCHDOG RESET notice must be acknowledged on the
physical screen before Home availability/ACQUIRE. RESET opcode only acknowledges
ordinary motor faults; it cannot dismiss watchdog recovery. Old sessions/moves
never resume across MCU reset. See WATCHDOG.md and RELEASE_VALIDATION.md.

## Request:16 bytes

Unsigned fields are little-endian; integers only, no floats/JSON/text parsing.
CRC-8/SMBUS: polynomial0x07, initial0, no reflection/final XOR. Check vector:
CRC(`123456789`)=0xF4. The checksum covers every preceding frame byte.

| Offset | Size | Meaning |
| --- | --- | --- |
|0 |2 | ASCII `TD` |
|2 |1 | Version1 |
|3 |1 | Opcode |
|4 |2 | Sequence, echoed in reply |
|6 |4 | Argument |
|10 |4 | Session token (upper16 bits zero);0 for queries/acquire/stop |
|14 |1 | Reserved, must be0 |
|15 |1 | CRC of bytes0..14 |

| Opcode | Name | Argument and behaviour |
| --- | --- | --- |
|0 | STATUS | Argument/session0. Read a snapshot without acquiring/renewing control. |
|1 | FIELD | Argument0..24 from table below; session0. Returns its value at reply48. |
|2 | ACQUIRE | Argument/session0. Requires awake idle Home, no touch, stopped outputs, no sound, no existing owner. May acquire with a latched fault to permit Reset; cannot bypass it. Returns a new nonzero16-bit token. |
|3 | KEEPALIVE | Argument0, current token. Renews the300ms lease. During reset use RESET instead. |
|4 | JOG | Argument1 Raise,2 Lower, current token. Uses the saved directional speed/profile. |
|5 | PRESET | Argument0 M1,1 M2,2 M3, current token. Target and validation come from board settings. |
|6 | TARGET | Argument whole height in cm, current token. Same validation/model as presets. |
|7 | STOP | Token/sequence/argument are ignored. Global user stop, revoke ownership, clear pending command. Always safe to request without a session. |
|8 | RESET | Argument0, current token. Repeat every100ms while the GUI Reset button is held. Requires3s continuous renewal and the existing stopped/sensor-health reset gates. Return RESET_WAIT until completion. Release cancels by STOP. After success/blockage the session ends; never resumes motion. |

ACQUIRE sequence establishes the next control sequence `(acquire_seq+1)&0xffff`.
KEEPALIVE/JOG/PRESET/TARGET/RESET must match it exactly. Each accepted-sequence
control request advances it, even if range/readiness validation then rejects the
operation. Duplicate/out-of-order sequences are rejected without renewing motion.
STATUS/FIELD/STOP do not advance it. Read requests can use a separate sequence
counter; preserve the control counter. On uncertain delivery, do not blindly retry
motion: send STOP, reacquire and verify status. Tokens distinguish sessions rather
than authenticate users; access is through the host's serial-port permissions.

Host cleanup must account for reply flag bit7 (sound pending OR active). After a
preset reports Stopped, continue KEEPALIVE until bit7 clears before automatic
STOP/session cleanup; STOP intentionally cancels audio even during its silent
guard. For a rejected RANGE/NOT_READY start with stopped motor, no fault and the
same session, bit7 can indicate its Invalid notification: the GUI may keep the
session alive solely for audio, without retrying movement. A confirmed rejected
jog is no longer a held movement. Explicit STOP, shutdown or transport uncertainty
must still cancel; never discard a STOP queued before the rejection was known.
Muted/suppressed audio needs no waiting. Physical touch and every safety gate
remain authoritative. See latest SESSION_STATE.md for the GUI integration fix.

A movement success reply means the request was accepted, not that it completed.
Poll height/state/fault to track completion. Prohibited movement requests notify
the on-board invalid melody once per accepted control sequence; normal sound
ON/OFF, exclusive ownership and audio safety gates apply. The target melody remains once
per successful arrival. A target already reached does not energize or replay it.
JOG at an engaged physical switch cannot energize outward even if accepted; query
switch/state feedback. Software-height-bound outward jogs return RANGE.
Timed presets remain blocked until a valid profile calibration exists. No remote
command changes direction mapping, learned data, operating limits or a fault latch.

## Reply:64 bytes

Every processed request returns the same snapshot shape. No unsolicited telemetry.
The buffer is immutable until CDC transfer completion (including its zero-length
packet), even if another request, stop or disconnect occurs meanwhile.

| Offset | Size | Meaning |
| --- | --- | --- |
|0 |2 | ASCII `DT` |
|2 |1 | Version1 |
|3 |1 | Request opcode OR0x80 |
|4 |2 | Echoed sequence |
|6 |1 | Result code below |
|7 |1 | Flags: bit0 Home available;1 USB owner;2 known height;3 timed mode;4 uncertain estimate;5 persisted position dirty;6 timed profile valid;7 sound busy |
|8 |4 | Uptime ms, wraps32 bits |
|12 |4 | Signed height,0.01cm; INT32_MIN if unknown (also check bit2) |
|16 |4 | Current mA; UINT32_MAX if not currently valid; do not show as zero |
|20 |8 | Signed accumulated decoded encoder counts, x4 already applied |
|28 |1 | Motor state |
|29 |1 | Current latched motor fault |
|30 |1 | Applied logical direction:0 Stop,1 Raise,2 Lower |
|31 |1 | Applied PWM percent (not requested cruise speed) |
|32 |1 | Logical switch bits:0 Lower active,1 Upper active, after configured contact/swap mapping |
|33 |1 | Current acquisition state |
|34 |2 | Session token,0 when unowned |
|36 |2 | Configured Min cm |
|38 |2 | Configured Max cm |
|40 |6 | M1/M2/M3, three uint16 cm values |
|46 |1 | Mode:0 Encoder,1 Timed |
|47 |1 | Timed calibration:0 absent,1 valid,2 recalibrate |
|48 |4 | FIELD value, otherwise0 |
|52 |1 | Last fault envelope point1..3 (sound note!=0 takes precedence) |
|53 |1 | Last fault sound note,0 ordinary motion or1-based sound note |
|54 |1 | Last fault sound event:0 Invalid,1 reserved,2 Saved,3 Target |
|55 |1 | Fault-detail flags: bit0 clipped, bit1 measured current valid |
|56 |2 | Last trip current mA, meaningful only when bit1 set |
|58 |2 | Last trip limit mA,0 Unlimited |
|60 |2 | Last trip elapsed ms, saturated at65535 (means at least65535) |
|62 |1 | FIELD ID,255 when not a FIELD reply |
|63 |1 | CRC of bytes0..62 |

Fault detail is the retained snapshot, not a new event on every poll; it survives
Reset until the next newly latched fault or reboot. Do not infer a current fault
from nonzero detail after fault29 clears. Point/time/current decoding preserves
motion-envelope versus sound-note distinction. Keep settings/references from board
replies; no assumptions about an encoder being fitted in timed mode.

| Result | Meaning |
| --- | --- |
|0 | OK |
|1 | BAD_COMMAND (unknown opcode or invalid reserved arguments) |
|2 | BUSY (local UI/contact, movement, sound, existing owner or reset while moving) |
|3 | SESSION (not owned, stale token or loss of start authorization) |
|4 | SEQUENCE (duplicate/out of order; send STOP and reacquire if uncertain) |
|5 | RANGE |
|6 | NOT_READY (fault, missing reference, invalid timed profile, switch/target protection or failed Reset; inspect snapshot/local UI) |
|7 | SAVE_FAILED (dirty-height marker could not be safely prepared; includes a touch during preparation; outputs not enabled) |
|8 | RESET_WAIT |

Motor states:0 Stopped,1 Starting,2 Raising,3 Lowering,4 Reversing,5 Fault,
6 Stopping. Current states:0 Unavailable,1 Off,2 Valid,3 Clipped.
Faults:0 None,1 Command timeout,2 Clock,3 Emergency,4 Overcurrent,5 Current sense,
6 Encoder,7 No progress,8 Wrong direction,9 Run time,10 Switch conflict.
Use user-facing descriptions; avoid requiring raw numbers in the GUI.

## Read-only numeric settings

Existing FIELD IDs are frozen for v1; new fields are appended without renumbering.
 do not serialize the C/NVM structure. Physical bounds,
calibration metadata, colours/theme and other future options need an explicit
protocol extension. No write/draft/commit or calibration-start opcode exists yet.

| ID | Meaning | Unit |
| --- | --- | --- |
|0 | Raise steady current/P3 |0.1A |
|1 | Lower steady current/P3 |0.1A |
|2 | Encoder scale |0.01 decoded count/cm |
|3,4 | Min, Max |cm |
|5,6 | Lower, Raise cruise speed |percent |
|7,8,9 | M1, M2, M3 |cm |
|10 | Screensaver time |s;0 Disabled |
|11 | Deceleration distance |mm |
|12 | Minimum approach PWM |percent |
|13 | Full configured-span maximum runtime |s |
|14 | Ramp up time |0.1s |
|15,16,17,18 | Raise P1 current,T1,P2 current,T2 |0.1A,ms,0.1A,ms |
|19,20,21,22 | Lower P1 current,T1,P2 current,T2 |0.1A,ms,0.1A,ms |
|23 | Sound current ceiling (0.1..8.0 A) |0.1A |
|24 | Shared sound duty (1..50%, default4%) |percent |

P1 current0 means Unlimited; startup clipping exception is a separate on-board
setting and cannot be modified over USB. Use current units and constraints from
board documentation. In v1 a GUI should show unsupported settings/calibration
pages as unavailable rather than pretend to write them.

## PC integration and bench check

`scripts/desk_usb_protocol.py` is a dependency-free Python codec with command/result
enums, request construction and a fragmented-reply decoder. It opens no port and
causes no motion on import. The future GUI can copy/vendor it, or implement these
frames using its existing serial dependency. All multi-byte data are little-endian.

On Linux, close CubeIDE's serial terminal/other clients and run the read-only probe:

```sh
python3 scripts/desk_usb_probe.py /dev/ttyACM0
```

This reports protocol, height/current, fault, switches and mode without acquiring
control or moving. Serial permissions must already allow access to the port.
For subsequent GUI hardware validation, check both modes, exact preset targets,
stop on release/any local touch, heartbeat timeout, unplug/suspend, held Reset,
prohibited targets and settings/menu exclusivity. Confirm the persisted position
after clean stop/reboot and that current/switch protections still operate.

Implementation and host/ARM testing are recorded in SESSION_STATE.md.
USB enumeration and read-only polling/telemetry are user hardware-validated.
Remote motion and the foreground timing fix still require hardware validation;
passing host tests is not USB electrical/OS validation. See USB_TIMING_INVESTIGATION.md.
