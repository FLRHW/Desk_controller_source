# Stepped current envelopes and commissioning

Implementation source: `f290e56a772109ef0ccb978065ceaa2090e1027e`, branch `driver`.
Implemented, all51 host suites pass, actual ARM build/link fits. Hardware validation
is partial: the prior1ms overcurrent stop avoided brick shutdown in the reported
trial; new50ms user/runtime paths and current accuracy need bench checks.

## Independent sound limit (v21)

Current envelope now also contains a Sound limit tile:0.1–3.0 A in0.1-A steps,
default3.0 A. It is independent of both motion envelopes, does not use their startup
exceptions, and does not invalidate timed calibration. Save/Cancel uses the normal
settings draft flow. UI/Sounds remains the simple ON/OFF tile. Fault / Reset now
labels a sound trip SND INVALID/SAVE/TARGET/FAULT plus note, rather than leaving
its envelope detail area empty. See SOUND_INTEGRATION.md for the different audio
averaging/duration rules; ordinary motion's4-sample rules below are unchanged.

## Timed mode compatibility2026-12-01

Current envelopes, per-sample clipping classification, acquisition freshness and
fault taper priorities remain active in explicit Timed mode/calibration without
an encoder. Directional timing starts at real nonzero PWM as before.49 suites and
actual LTO ARM link pass; new timed hardware behaviour remains unvalidated. See
TIMED_MODE_PROPOSAL.md for commissioning; this document's current settings and
sample rules apply to both modes.

## Fault evidence (new; hardware pending)

Diagnostics -> Fault / Reset shows the last normal-motion current or ADC-clip
trip: logical direction/point, elapsed ms since excitation start, and I/LIM
(measured triggering4-sample mean / configured ceiling, A). An ADC clip (including
one in an overcurrent window under permitted startup clipping) displays ADC CLIP,
not a numeric current. Timing/measurement are the controller's actual decision
inputs, not a separate peak recorder or scope capture. Stage times are ms from
start, sampled decision time has existing scheduler resolution.

Reset retains evidence and changes Stage to Last; the next newly latched/changed
fault replaces or clears it, reboot clears it. Other sense/acquisition faults do
not present a fictional current snapshot. All ceilings/editors now accept8 A;
existing values/defaults and v19 record layout are unchanged. Actual image60612
FLASH/21928 RAM,41 suites pass. Production sound cap remains3 A.

## Settings workflow

Settings -> Motion control -> Current envelope -> Lower envelope / Raise envelope.
Each direction has three point tiles:

| Tile | Settings | When it applies |
| --- | --- | --- |
| Point1 | Current, End time T1, Startup clip | From first actual nonzero PWM until T1 |
| Point2 | Current, End time T2 | From T1 until T2 |
| Point3 | Steady current | From T2 until stop |

T1 and T2 are **both measured from excitation start**, not consecutive durations.
For a10ms first stage and40ms second stage, enter T1=10ms and T2=50ms.
Times0..5000ms,1ms steps; T1<=T2. Equal times skip a stage. Finite current
ceilings0.1..8.0A,0.1A steps; no interpolation or PWM current regulation. Thresholds
use the existing nominal K1540/R620/VDDA3.3V estimate; verify against measurements.
A3V CS threshold would nominally mean7.45A, within the8-A finite editor
range. Do not equate volts and amps or infer accuracy beyond ADC range.

Field OK changes the draft. Save commits the complete settings; Back returns to
its parent and root Cancel discards the draft. Invalid ordering/zero-duration
exceptions cannot be saved. Edit both times before saving if a temporary draft
has T1>T2. Save does not start the motor.

## Development options: first stage only

Point1 Current=0 means UNLIMITED, disabling its programmable current ceiling.
It does **not** automatically bypass ADC clipping. STARTUP CLIP normally reads
FAULT; tap it and confirm the development warning to select ALLOW (DEV).
Both options require T1>0; both expire at T1 regardless of held-command renewal.
Point2 and Point3 never support Unlimited or clipping permission. Options are
saved independently for Raise and Lower and never apply to motor sounds.

Continue acquisition during the exception. A clipped sample records a sticky
startup-clipping flag until the next movement. Motor Test shows a star beside
running current and STARTUP CLIPPED after stopping. A finite current ceiling is
still enforced with clipping permission; a saturated reading is a lower bound,
so it may still exceed that ceiling and trip. ADC acquisition errors, malformed
data, overruns, late timer IRQs and stale data cannot be bypassed. Physical limits,
release/stop, fault latch, encoder and command/service protections remain active.

Software permission cannot make an ADC-pin overvoltage electrically safe or
recover current above full scale. Input scaling/protection remains HW-03.
The commissioning goal is to use sufficient ramp-up and remove the exception.

## Acquisition and cutoff

- TIM6:150MHz/150=1MHz counter,ARR249,250us update period. Its priority2 IRQ
  triggers one software ADC conversion with an atomic drive-state tag. This is
  timer-paced software triggering, with bounded interrupt jitter, not ADC TRGO/DMA.
- ADC1:15MHz,247.5 sampling cycles+12.5 conversion cycles (~17.33us plus overhead),
  one conversion per trigger. Arm before PWM; first scheduled acquisition at~250us,completion~267us before IRQ overhead.
  No10ms blind exclusion or20ms foreground bursts.
- ADC priority2 completion IRQ checks individual clipping (raw>=4090) and updates
  the four-sample rolling average. An over-ceiling average latches a fault once
  four samples exist (~1ms), then ordinary PWM tapers to zero over1ms as below.
  Reset the averaging window at each stage change.
  There is no old40ms ordinary-motion overload grace. Short spikes below clipping
  can be smoothed by the four-sample window; this is not an analog comparator.
- A pending conversion at the next trigger, timer IRQ>=50us late, ADC overrun or
  2ms active-sample staleness stops/latches CURRENT SENSE. No catch-up sample burst.
  Stopped diagnostic conversions cannot renew driven-current freshness.
- UI current reads the cache and never initiates motion sampling. Acquisition and
  protection continue while LCD/USB/foreground work runs.50ms foreground/command
  lease remains independent.
- Hard stops disable TIM6 immediately; bounded stop ramps keep it active until
  their1ms or50ms taper ends. Any in-flight ADC sample retains its original
  active/off tag. State transitions and protection callbacks are serialized so
  a fault cannot be followed by remaining tick writes that re-enable PWM.
- Sound still exclusively owns TIM2/ADC during playback and uses its existing
  native-rate tagged ADC chain. No motion exception applies to sound. Acquisition
  dispatch and handoff are regression-tested; actual IRQ latency still needs bench
  measurement under display/USB load.

## Upgrade and evidence

v18 stores80-byte settings in144-byte committed records,CRC128/commit136,13 slots
in the same2KB reserved page. v1..17 records retain their old128-byte decoding.
Migrations preserve unrelated configuration/reference/calibration and initialise
T1=T2=0, I1=I2=the old directional steady limit, startup clipping OFF. Thus upgrade
adds **no automatic startup bypass**. With no ramp, an old high-duty startup that
previously slipped between bursts may now trip immediately: configure deliberately
or increase ramp-up before repeating it.

Mixed legacy/current append histories, partial writes and rollover are tested.
Existing single-page erase/rollover power-loss limitations remain. Older firmware
cannot read v18 records; downgrading is not a settings-preserving operation.

User supplied a95%-Raise/ramp0 MOT_CS trace at10ms/div,1V/div: by-eye peak~3.8-4V,
decay~30-40ms, settled~0.4-0.6V. Those are screenshot estimates, not calibrated
limits or an independently verified flashed SHA/load/supply. They explain why
sparse20ms bursts missed startup, and extend HW-03 beyond shutdown diagnostics.

Host tests cover all phases/directions, exact boundaries, Unlimited versus clipping,
expiry, continuing finite limits, tagged final sample, sample freshness/late IRQ/
overrun, four-sample average, switches, malformed ADC, tick wrap, nested UI Save/
Cancel/validation and v17/v18 migration. Existing39-suite regression covers motor/
sound/current/encoder/height/calibration/NVM/USB source configuration and UI.
Actual ARM13.2.1 build uses60924/63488 FLASH (2564 free),21968/32768 linker RAM
(10800 free). USB functionality code is retained; enumeration/load is bench work.

## Next hardware checks

1. Pull `driver`, refresh/Clean/Build, verify your CubeIDE toolchain's size and flash.
   Record exact flashed SHA and configured envelope/ramp/speed/load/supply.
2. Verify finite thresholds, first startup samples and approximately1ms response;
   measure TIM6/ADC interrupt latency under LCD/USB activity. Check sustained
   motion remains regular and free of false late/stale faults.
3. Deliberately test configured T1/T2 boundaries at low-risk current/load. Verify
   release, physical switch and fault stops, held Reset and fresh-command restart.
   Do not infer electrical pin safety from software clipping permission.
4. If using the development exception, confirm startup clipping is recorded,
   permission ends at T1, raising/lowering are independent and sound clipping
   still faults. Increase ramp-up and disable the exception when no longer needed.
5. Recheck presets, height persistence, calibration, reversal, deceleration,
   physical switch retreat, accepted sounds and normal UI/USB operation. Update
   PROJECT_HANDOVER.md and SESSION_STATE.md with actual observations.


## Latest delivery:620-ohm conversion and1ms overcurrent taper (2026-11-30)

Implementation source `47862bd19cc8baba0315f6f6de82d7af2ca22b27`; following documentation commit records it.
All37 host regression suites pass; actual ARM13.2.1 -Os/hard-float/nano link:
FLASH59968/63488 bytes (3520 free), linker RAM21960/32768 (10808 free),
text59536/data432/bss21528. Delta versus59512/21944 envelope image:+456 FLASH,
+16 RAM. Linker RAM includes heap/stack reservation; peak stack/IRQ latency still
requires measurement. No hardware programmed or CI run. **Implemented/offline-
tested/ARM-linked; new conversion and taper remain hardware-validation pending.**

Shared MOTOR_CURRENT_SENSE_OHMS now620, matching the fitted burden resistor.
Normal-motion/display and native-rate sound protection use the same correction;
nominal mA=round(raw*3300*1540/(4095*620)),raw1000 ->2002mA. Current ceilings
remain labelled amps, sound cap3A is now nominally3A on this board. Existing saved
values/version18/layout are unchanged; limits now act at~75.6% of the physical
current they permitted with the erroneous820-ohm conversion. Melody waveform,
frequencies, durations and duty values are unchanged; recheck sound current margin.
Sense-ratio accuracy and diagnostic-voltage input protection remain separate work.

On the FIRST ordinary-motion OVERCURRENT trip, latch the fault immediately and
reject new commands. Instead of immediate GPIO off, retain direction and use TIM6
to write decreasing PWM compares at250us intervals:75%,50%,25%,0% of the applied
starting duty. Example95% ->71.25% ->47.5% ->23.75% ->OFF. PWM compare preload
remains enabled: intermediate steps latch at the next15kHz period boundary
(<=66.7us after the scheduled write); no asynchronous mid-cycle compare glitch.
Final OFF forces PWM/INA/INB low at nominal1ms after trip, subject to IRQ latency.
This is a four-step linear PWM taper, not closed-loop linear motor-current decay,
active electrical braking or an adjustable menu setting. Minimum-PWM floor does
not apply; taper must reach zero. Do not claim it has fixed the brick shutdown.

ADC acquisition continues during the taper. Any active clipping/malformed sample,
ADC overrun/missing acquisition, timer IRQ>=50us late, asserted physical limit,
explicit Stop/release or emergency cuts output immediately. Startup clipping
permission does not excuse clipping while tapering a fault. SysTick forces OFF
if the ramp IRQ does not finish within2 tick milliseconds (a failure backstop,
not the normal duration). First OVERCURRENT latch remains for diagnostic/reset;
hard abort of the taper does not silently clear it. Sound overcurrent/clipping
and other fault types keep their immediate shutdown; no audio excitation through
latched faults is introduced.

Preset cleanup waits for the backend taper to finish rather than issuing its own
immediate Stop early. Held-button fault polling likewise does not truncate it;
actual release/Stop retains priority. Direction/applied-drive status stays visible
until physical OFF, preventing a premature stopped checkpoint. Later movement
requires healthy3s held Reset and a fresh command. TIM2 preload and TIM6/ADC restart
are checked by full controller/backend tests after repeated clipping/current faults.

New test_overcurrent_cutoff.py checks all four compare writes, retained direction,
ADC samples during taper, no command resurrection, preset wait,620-ohm numerical
scaling, post-reset restart, and immediate stop/release/emergency/limit/clip/error/
watchdog/overrun overrides. Earlier37-suite regression includes sound ownership,
clipping classification, calibration/height persistence, envelope boundaries,
settings migration and UI. Register seams do not model physical rail regeneration
or Dell brick protection.

Bench next: pull/Clean/Build/flash exact source; verify own CubeIDE image fits.
Recheck displayed current against an independent measurement; review saved limits
before exercising startup. Capture rail/CS/PWM at high actual sample rate through
an intentional low-risk OVERCURRENT cutoff: confirm decreasing PWM followed by
OFF at~1ms, fault latch, Reset and fresh manual/preset retry. Recheck immediate
hard stops and accepted sounds/current margin. Compare brick shutdown/rail bump
with previous captures. Input diagnostic pulse protection (HW-03) and the brick's
actual shutdown mechanism (FW-11) remain unresolved hardware concerns.


## Latest delivery:50ms user and maximum-runtime stops (2026-11-30)

Implementation source `47862bd19cc8baba0315f6f6de82d7af2ca22b27`; the following documentation commit records it.
All39 host regression suites pass. Actual ARM13.2.1 -Os/hard-float/nano link:
FLASH60924/63488 bytes (2564 free), linker RAM21968/32768 (10800 free),
text60492/data432/bss21536. Delta versus59968/21960 image:+956 FLASH,+8 RAM.
No hardware programmed/CI run. New50ms paths are **implemented/offline-tested/
ARM-linked; hardware validation pending**. Earlier user's no-brick-trip result
applies to the previous1ms overcurrent delivery, not new50ms release/runtime tests.

Raise/Lower release, dragging off the control/losing valid coordinates, and preset
raw "touch to stop" now request a fixed50ms linear PWM taper. Same jog controls in
Motor Test and height teaching use it too.200 TIM6 updates at250us: compare follows
D_start*(200-n)/200 then physical OFF at nominal50ms, subject to IRQ latency and
hard overrides. PWM preload remains enabled, intermediate changes latch at next
15kHz cycle (<=66.7us); direction held until OFF. Minimum-PWM floor does not apply.
This is linear commanded PWM, not a guaranteed linear speed/current trajectory.
User deliberately requested a controlled stop instead of instantaneous release;
encoder counts during the tail remain in final height and stopped checkpoints.

User additionally requested maximum-runtime expiry use50ms: RUN TIME latches at
expiry and immediately blocks commands, but tapers output rather than instantly
cutting it. Runtime still applies to automatic presets only, with the existing
configured-span proportional budget/ramp/startup allowances. The50ms stop tail
follows that budget; physical/height/target guards can end it earlier.

MOTOR_STOPPING is a non-persisted state for normal user stops. Repeated release/
stop polling cannot restart/extend the taper. Movement requests are ignored until
it finishes; opposite direction retains250ms dead time measured from physical OFF.
Any pre-existing1ms overcurrent taper stays shorter; user release does not replace
or truncate it. Ordinary overcurrent remains1ms. Overcurrent detected during a
50ms user/runtime taper switches to1ms from the CURRENT reduced compare, never
jumps to pre-stop duty. Runtime-first fault remains latched if escalation occurs.

ADC acquisition/active clipping, current-envelope decisions and encoder tracking
continue during50ms. Referenced encoder epoch/health, physical switches, configured
height bounds and original cancelled preset target remain guarded. Hard clipping,
acquisition failure/staleness/overrun, late timer, bad encoder, emergency and
command/service faults stop immediately. Startup clipping permission does not
excuse clipping during any stop taper.2ms sample freshness applies to runtime
fault tapers too; selected-duration+1tick is a separate completion backstop.
Normal preset arrivals and height-limit stops retain existing immediate boundary
stopping after approach deceleration; no travel beyond a target/limit is authorised
by the new50ms tail. Internal Motor_Stop remains immediate; UI uses Motor_UserStop.

HMI release/drag polling requests stop non-blockingly. Menu/calibration/edit/flash
transitions wait cooperatively for physical OFF, servicing motor/audio, then
finalise stopped status before flash can run. Touch cancellation consumes its
contact even when released before50ms. Motor Test displays STOPPING and decreasing
PWM. Idle release polling must NOT cancel queued/playing notifications; regression
caught and corrected that interaction. Sound waveforms/current protection/fault
shutdowns remain immediate as before. Shared620ohm conversion retained. Settings
v18/layout/migration and saved values unchanged; no new duration setting.

New test_user_stop_backend.py executes production controller and TIM2/TIM6/ADC
backend register seams: both directions/all200 steps, repeated stops/new-command
inhibition, height counts, boundary/target cap, actual-off reversal delay, runtime
latch/taper,1ms escalation without duty jump, hard overrides, lost-ADC runtime
abort and tick wrap. test_user_stop_hmi.py runs real HMI with a timed backend seam:
manual release/drag/invalid contact, preset raw-touch consumption, menu transitions,
no early hard cleanup and no flash while physical stop is pending. Earlier37
suites retain coverage; total39 pass. Register seams do not validate rail energy,
physical deceleration, real IRQ latency or the driver's diagnostic output.

Bench next: pull/Clean/Build/flash exact source; verify CubeIDE image size. Capture
PWM/CS/rail for manual Raise and Lower release, preset touch cancellation and a
short configured-runtime expiry. Confirm~50ms PWM decline, zero at end, live/final
height, new-command/reversal behaviour, latched runtime Reset/retry and no brick
trip. Recheck1ms overcurrent and immediate hard-stop overrides. The~4V diagnostic
pulse may remain because off-state diagnostics need not indicate a protection
fault; a PWM taper is not ADC input protection. HW-03 remains open. Record actual
results separately from host/ARM evidence; do not claim supply problem universally
resolved from the prior single1ms trial.
