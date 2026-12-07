# Independent watchdog and restart policy

Decision/implementation date:2026-12-06. IWDG is the STM32 independent hardware
watchdog. Production implementation is Core/Src/watchdog.c/.h. Actual source,
build and test commits are recorded in SESSION_STATE.md. User has hardware-confirmed core-halt reset and the recovery notice after updating
the old local checkout (2026-12-06); remaining hardware checks are pending.
See RELEASE_VALIDATION.md for the board tests and result fields.

## Startup and timing

main calls Watchdog_Init in USER CODE immediately after HAL_Init, before
SystemClock_Config and peripheral waits. It first enables GPIOA/B, preloads PWM,
SEL0, INA and INB low, then makes those four pins outputs. SWD pins are untouched.
Later GPIO/motor initialization keeps the OFF levels. The watchdog reset flag is
captured in RAM before RCC reset flags are cleared; Watchdog_WasReset exposes the
result for the lifetime of that boot. No flash write/reset counter is needed.

The key sequence starts IWDG before waiting for register updates, enables write
access, selects prescaler32, reload1999 and window4095 (disabled), waits for the
updates, then reloads once. Starting first also covers a stuck update wait.
Software-started IWDG starts LSI independently of HSE/PLL. At32kHz the timeout is
2s; datasheet29.5–34kHz gives about1.882–2.170s. This is a hardware specification
calculation, not a measured board reset time. Window checking is not enabled. The configured timing applies after initialization;
a hang before the first configured reload can have a different startup deadline.

Two seconds was chosen to accommodate the existing sub-second display reset/
startup delays and stopped-only flash operations, including the HAL's1s error
wait. It is not a substitute for measuring actual worst-case latency. Flash/code/
IRQ stalls do not stop the independent watchdog. A pathological delay still
resets rather than obtaining extra refreshes inside a peripheral driver.

No HAL IWDG module or CubeMX-generated MX_IWDG_Init is used. This checkout only
carries the selected HAL drivers; the small implementation uses existing CMSIS
register definitions and LL GPIO/RCC helpers. Desk_controller.ioc retains the
existing LSI nominal32000Hz value and hardware/peripheral mapping. Do not add a
second generated watchdog initializer or refresh callback during regeneration:
retain the USER CODE startup, IRQ and HMI integration and watchdog.c in Core/Src.
CubeIDE discovers Core sources; tracked Debug source/object lists include it.

IWDG freeze is explicitly disabled by default, including DEBUG builds. A deliberate
WATCHDOG_DEBUG_FREEZE build flag enables debugger-halt freeze for isolated bench
work only. A debugger may separately override freeze registers; record that when
testing. A deployed Debug build must not accidentally disable reset coverage.

## Refresh health contract

Watchdog_Tick increments a volatile counter at the END of SysTick, after
Motor_Tick1ms and Encoder_Tick1ms have both returned. It NEVER writes the reload
key. Watchdog_Service is called only from the foreground cooperative ui_delay
path, after USB/audio servicing and after each1ms iteration. It writes the reload
key only if it observes a different completed-safety-tick counter.

Consequences:

- Foreground stuck but SysTick still running: no refresh, reset.
- SysTick/interrupts stuck but foreground still reaching Service: unchanged counter,
  no refresh, reset. A last already-completed tick can permit one final refresh;
  subsequent calls cannot indefinitely postpone expiry.
- Long user waits in menus, calibration and saver: normal foreground service and
  safety ticks continue, so no intentional reset.
- A latched motor fault is not itself a CPU failure: the stopped fault UI remains
  usable and may keep IWDG alive if both paths are progressing.

The existing50ms command lease,300ms USB session lease, ADC deadlines, switches,
current envelopes, progress/direction/runtime guards and sound safety stay intact.
Neither watchdog servicing nor the USB-open display policy authorizes movement.

## Reset/recovery

A watchdog reset clears runtime motion, sound, USB session and queued commands.
Initialization starts stopped; nothing resumes automatically. After touch
calibration is available, a local WATCHDOG RESET / CHECK BEFORE MOVING notice
requires acknowledgement before Home becomes available. Remote STATUS works in
that notice but cannot acquire control or dismiss it. A fresh command is required
only after recovery; all normal validation still applies.

The existing persistent dirty-position scheme is unchanged. Clean stopped height
can restore. Encoder position after an interrupted move stays unreferenced until
re-established. Timed mode retains its explicit stale-estimate choice/warning;
it never silently trusts a dirty checkpoint. User accepts re-referencing or
recalibration after loss of power during movement. Single-page journal rollover
still is not power-fail atomic and can lose settings/calibration if interrupted;
that separate limitation is not solved by this watchdog or this acceptance.

Expiry/reset cannot perform the50ms user-stop taper if the CPU has stopped.
Verify actual OFF behaviour through reset/startup with motor power disconnected
first; software cannot guarantee pin levels during the reset interval itself.
A persistent underlying clock/peripheral fault may cause repeated resets. The
separate bounded-peripheral-wait/recovery audit remains planned (see backlog).

## Evidence and limits

Host tests execute the actual watchdog module against a register/timer model:
GPIO OFF ordering, key sequence and disabled window, reset-cause capture, default
and DEBUG non-freeze, opt-in freeze, healthy progress, foreground/tick stalls,
register-update hang and bounded pauses. The real HMI/NVM/controller fixture
checks the local reset notice, cooperative service during a long user wait,
USB acquisition refusal and clean versus dirty restored position without motion
or extra NVM writes. These models do not prove physical reset/pin timing.

Actual ARM build and full regression results are in SESSION_STATE.md. No board
was programmed or production hardware tested by the agent. The user subsequently
confirmed halt/reset and the recovery notice, with freeze0/PR3/RLR1999. This does
not by itself validate reset pin levels, exact expiry timing or motor/USB recovery.
In the subsequent scope check requested with motor power disconnected, user
confirms PWM(PA15), INA(PB5), INB(PB4) and SEL0(PA1) remain low through reset/startup.
No waveforms, measurement bandwidth or exact reset timing were supplied; this
is a user-reported bench observation, not a guarantee for all fault conditions. Keep RELEASE_VALIDATION
results separate from these offline tests.

References:

- ST STM32G431 datasheet DS12589, section3.24.5 and LSI table44:
  https://www.st.com/resource/en/datasheet/stm32g431r8.pdf
- ST STM32G4 reference manual RM0440, Independent watchdog/key registers:
  https://www.st.com/resource/en/reference_manual/rm0440-stm32g4-series-advanced-armbased-32bit-mcus-stmicroelectronics.pdf
