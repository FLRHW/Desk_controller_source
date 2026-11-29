# Beep branch session state
Base: driver, 2026-11-29. Experimental source only; target build and bench verification pending.

## Experimental beep branch
Dedicated motor-frequency test, not normal desk operation. 24 frequencies 16–20000 Hz, adjustable 1–100% conventional PWM, default 10%. Bipolar equal command intervals restricted to 16–900 Hz because VNH7070AS direction cross delay is up to 350 us; actual voltage symmetry unverified. One-second maximum burst, any touch stops, 50 ms foreground lease, both physical limits block (saved NO/NC), nominal averaged 3 A cutoff; external current-limited supply essential, current feedback is not peak protection. Dirty height marker before motion; no normal height/motion control. Existing touch calibration reused; new calibration RAM only. No ARM build, host regression or hardware validation performed; do not treat as validated. Use unloaded motor, scope differential voltage safely, verify current and restore height after returning to normal firmware.


### Adjustable bipolar duty (85f650fe, 2026-11-29)
User observed 900 Hz working and lower bipolar frequencies producing a click with CURRENT / SENSE STOP. This identifies the current/sense path, not necessarily a measured 3 A exceedance. Shared duty editor now controls the on-time fraction of each positive and negative half-cycle; 100% retains the original continuous square wave. Below 100%, TIM2 PWM2 gives a PWM-low interval before each polarity pulse, with a minimum 20 us command blank (near 100% actual duty may be slightly reduced). This is a single pulse per half-cycle, not a high-frequency carrier. PWM low does not guarantee zero differential motor voltage during recirculation. Late timer IRQ detected after the blank aborts the burst; hardware timing remains unverified. 3 A nominal threshold, ADC clipping/read protections, limits, one-second duration and 900 Hz bipolar ceiling unchanged. Separate messages 3A CURRENT STOP, ADC CLIPPED and ADC READ FAILED distinguish the previous combined status. Start testing at 1–5% with unloaded motor and current-limited supply. No target build or hardware validation for this revision.


### Frequency range extension (758adec9, 2026-11-29)
User requested removal of all frequencies below 50 Hz and accepted extending experimental bipolar operation to 3 kHz. The 24 tiles now select 50, 65, 80, 100, 130, 160, 200, 250, 320, 400, 500, 650, 800, 900, 1200, 1600, 2200, 3000, 4000, 5500, 7500, 10000, 15000, 20000 Hz. Unipolar enables all; bipolar enables first 18 through 3000 Hz and greys/blocks higher values. This supersedes earlier range/ceiling statements. No change to duty, PWM2 blank, current threshold, limit or burst protections. Above 900 Hz actual polarity reversal is experimental; VNH7070AS cross-conduction delay can consume most or all of a half-period. Verify output on scope; commanded frequency does not guarantee actual terminal waveform. Arithmetic range checks passed 1800 bipolar frequency/duty combinations; target build and bench validation pending.


### Bench observation (2026-11-29)
User reports bipolar operation remains audible at 3 kHz after frequency extension. Duty, actual waveform, measured current and exact flashed SHA were not supplied. Audible excitation is confirmed by user report, not full polarity reversal or voltage symmetry. No firmware change in this checkpoint.
