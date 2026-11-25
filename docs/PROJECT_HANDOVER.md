# Desk controller firmware handover

Repository: FLRHW/Touch. Active development branch: `driver`; draft PR #3 targets
`port/desk-controller`. Hardware schematics are in FLRHW/Desk_controller, rev 1.1.0.
See BOARD_PORT.md, MOTOR_BRINGUP.md and ENCODER_BRINGUP.md for pin tables and tests.

## Architecture and requirements

- STM32G431K8T, 64 KB flash, 150 MHz from 20 MHz HSE. Code/data load images fit
  62 KB; the last 2 KB at 0x0800F800 holds calibration/configuration.
- ILI9341 SPI1 writes use mode 0, 8-bit MSB-first at 9.375 MHz; XPT2046 touch
  temporarily uses 1.172 MHz on the same bus. Driver drains DMA/FIFO/shift-register
  tails before changing control lines or sharing the bus.
- First boot calibrates touch, with persistent affine mapping and menu recovery.
  Large touch areas, keypad input bounds, right-aligned values/units, independent
  box/text/highlight/value colours, Light/Dark and screensavers are implemented.
  The RGB565 palette array matches the physical 3-row/4-column grid directly.
- Main height is a static 90 cm preview. Memory buttons highlight but do not run
  preset moves. Limits, current thresholds and speed percentages are settings;
  speeds set PWM duty, not regulated motor speed.

## Motor and encoder invariants

PA15 TIM2 CH1 supplies 15-kHz PWM; PB5/PB4 are VNH7070 INa/INb; PA1 SEL0 selects
its physically active high-side sense leg. Off means PWM low and both inputs low.
Three stable fresh touch readings authorize a hold. Release, drag-off, invalid
samples, normal settings/calibration/screensavers and diagnostic footer actions
stop outputs. SysTick expires a 50-ms command lease, latching release-to-retry.
A direction change waits 250 ms off, then two setup ticks before PWM. Core fault
and error handlers stop outputs. Preserve these rules when changing HMI drawing.

PB6/PB7 TIM4 x4 quadrature captures qualified edges. SysTick extends signed
16-bit deltas to 64-bit counts. Fewer than 32768 net counts between samples is
required; the half-wrap ambiguity/overflow faults are not complete missed-edge
or electrical-fault detection. ZERO resets software state without resetting the
timer. Counts/cm is 0.10–1,000,000.00, step 0.01, explicitly marked configured.

DIRECTIONS replaces the old encoder-only menu entry. Motor and encoder reversal
are independent persistent flags. Motor inversion changes physical polarity
while logical Raise/Lower, configured duty and status remain logical. Changing
it stops first and preserves the reversal guard in the new logical frame.
Encoder inversion accounts for pending old-sign edges, preserves accumulated
counts, then reverses future deltas and clears the rate window. Apply only after
parent Save; both local Back and parent Cancel discard direction drafts.

## Current diagnostic

Motor Test retains counts, relative travel, A/B/X4, logical motor/encoder status,
large held Raise/Lower buttons and guarded Zero/Scale/Back. Its former count-rate
row now shows measured current in amps. ADC1_IN1 on PA0 samples U3 CS through
R10 (2.2 kohm series); R11 (820 ohm) is the burden. Hardware references were checked
against Servomotor_interface.kicad_sch in the hardware repository.

MotorIO_CurrentInit owns ADC1/ADC12, calibrated single-ended, 12-bit, async 15 MHz,
247.5-cycle sampling and continuous conversion. Thirty-two fresh samples average
several PWM cycles in about 0.55 ms. Entire EOC wait is bounded to 2 ms; calibration
and enable waits are also bounded. No interrupts are masked by acquisition.
After a 10-ms direction/start allowance, conversion uses nominal VDDA 3300 mV and
VNH7070AS K=1540. Stop/direction/duty changes during a read discard it. OFF, NO DATA
and CS LIMIT are explicit states, not fabricated numerical readings.

This is diagnostic sensing, not a calibrated meter or software current limiter.
K varies substantially, particularly at low current. ST's sense table covers
7–18 V; the board rail is labelled S19V5. Validate at the actual supply/load.
ADC rail clipping can represent a range limit or a driver diagnostic and is not
classified into a particular protection fault.

## Persistence and known limitations

Version 10 appends two direction flags/reserved bytes to the legacy 32-byte
settings prefix; total settings size is 36 bytes. Record size stays 128 bytes,
CRC offset 112, commit marker last. Versions 1–9 default flips to Normal and
retain settings/calibration; prior colour-index and counts/cm migrations remain.
Append-only storage has 15 slots. A page erase on rollover is not power-fail
atomic; do not claim preservation through an interrupted full-page rollover.
Normal boots read configuration without writing. Save only while this MCU's
motor outputs are stopped; external motion during flash/debug stalls can still
lose encoder fidelity.

Absolute height/homing, enforced height/physical switch limits, software current
limiting, stall/no-progress/obstruction supervision and automatic presets remain
planned. Manual movement needs operator control while these are absent.

## Evidence and continuation

User-confirmed before the latest change: touch/calibration/settings operation,
manual signal outputs and encoder operation; on 2026-11-25 the user reported the
motor driver fitted and working from Lower/Raise. This is a basic functional
observation, not validation of every protection path or calibrated current.

Offline tests exercise actual control, counting, flash migration, HMI, ADC setup
and timing/pixel rendering via instrumented seams. They do not replace a target
ARM build, scope captures or current comparison. RGBSET lookup initialization
was added previously for uncertain intermediate-colour behaviour; its effect on
the physical display has not been conclusively confirmed.

For current commit, checks and next bench steps see SESSION_STATE.md. Update both
handover documents after significant code/design changes and hardware findings.
