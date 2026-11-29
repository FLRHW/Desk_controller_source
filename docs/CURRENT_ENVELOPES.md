# Stepped current envelopes and commissioning

Implementation source: `c01e7fc5470ba708df5c58da044a66a104df549d`, branch `driver`.
Implemented, all35 host suites pass, actual ARM build/link fits. New acquisition,
envelopes and development exceptions have not yet been hardware-validated.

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
ceilings0.1..5.0A,0.1A steps; no interpolation or PWM current regulation. Thresholds
use the existing nominal K1540/R820/VDDA3.3V estimate; verify against measurements.
A3V CS threshold would nominally mean5.63A, above the retained5A finite editor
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
  the four-sample rolling average. An over-ceiling average stops/latches a fault
  once four samples exist (~1ms). Reset the averaging window at each stage change.
  There is no old40ms ordinary-motion overload grace. Short spikes below clipping
  can be smoothed by the four-sample window; this is not an analog comparator.
- A pending conversion at the next trigger, timer IRQ>=50us late, ADC overrun or
  2ms active-sample staleness stops/latches CURRENT SENSE. No catch-up sample burst.
  Stopped diagnostic conversions cannot renew driven-current freshness.
- UI current reads the cache and never initiates motion sampling. Acquisition and
  protection continue while LCD/USB/foreground work runs.50ms foreground/command
  lease remains independent.
- Stops disable TIM6 immediately. Any in-flight ADC sample retains its original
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
Cancel/validation and v17/v18 migration. Existing35-suite regression covers motor/
sound/current/encoder/height/calibration/NVM/USB source configuration and UI.
Actual ARM13.2.1 build uses59512/63488 FLASH (3976 free),21944/32768 linker RAM
(10824 free). USB functionality code is retained; enumeration/load is bench work.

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
