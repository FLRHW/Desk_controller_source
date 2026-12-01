# Layered settings menu and screen review

Date: 2026-11-28. **Reviewed design with a firmware subset now implemented; see delivery status.**

## Current implementation notice2026-12-01

This document/HTML is a historical design record. The former preview Mode is now
a real saved Encoder/Timed toggle, Height opens the mode-specific calibration,
and timed commissioning is implemented. Refer to TIMED_MODE_PROPOSAL.md and the
latest PROJECT_HANDOVER/SESSION_STATE sections for current firmware behaviour;
older NOT IMPLEMENTED/preview statements below are superseded.

## Agreement status

The user explicitly agreed to:

- Four top-level sections: UI, Calibration, Motion control and Height presets.
- Diagnostics inside Motion control; M1/M2/M3 settings inside Height presets.
- Keeping calibrated physical travel separate from user height limits.
- An additional grouping layer within motion settings.
- The shorter section name **Motion control** instead of Motion parameters.

## Firmware delivery status (2026-11-28)

User authorized the reviewed UI with existing functions and marked unfinished
entries, plus on-screen fault reset. Latest source commit `ac5099b9c9c8816fb9c573ba360023ad92e461ae`
implements the tile hierarchy. The HTML remains a richer design prototype; its
editable timed/height-calibration/ramp/point-1/2/sounds behavior is not firmware.
In firmware those entries open NOT IMPLEMENTED, timed cannot be selected, Point 3
uses the previous steady current limit throughout a move, and no schema changes.
On-screen Reset, home-preserving presets and live manual height are implemented.
Manual encoder scale remains editable with an explicit height-invalidation notice;
there is no learned calibration/Restore yet. The redundant Current sensing entry is removed; running amps remain in Motor test.
Maximum run time is now implemented for presets: 1–3600 s, whole seconds, default 120.
All 20 host suites passed, but target build/link and hardware validation are pending.

## Motion control pages

Motion control contains two four-tile pages in reading order:

| Position | Page 1 | Page 2 |
| --- | --- | --- |
| Top-left | Speed profile | Height limits |
| Top-right | Directions | Maximum run time |
| Bottom-left | Current envelope | Calibration overrides |
| Bottom-right | Mode | Diagnostics |

Directions contains only Motor direction and Encoder direction (the latter only
active in Encoder mode, as before). Mode opens the Encoder/Timed selector directly.
Envelope contains Raise envelope and Lower envelope; Maximum run time is now a
direct numeric entry on page 2. Back/Next/Save remain in the footer, with 1/2 or
2/2 and an independent unsaved asterisk. Returning from a child keeps the parent
page selected. Timed mode is a preview/future requirement, not firmware behavior.

## Speed profile layout

Motion / Speed profile uses the shared four-box grid. Lower speed, Raise speed
and Ramp up time open their numeric editors directly. Deceleration opens two
boxes across the top: Distance and Minimum PWM, with the bottom row empty. Both
screens have Back/Save, no pagination, and retain the unsaved asterisk. Moving
Minimum PWM into this submenu changes its location only, not its existing meaning
or future ramp-up interaction, which remains to be decided.

## Screensaver type picker

UI / Screensaver / Type shows all four choices on one page with the shared
150-by-64 tile geometry: Blank top-left, Bounce top-right, Rain bottom-left,
Stars bottom-right. Selection is indicated with the existing highlight; Back
cancels the local choice and OK accepts it into the settings draft. No Next or
1/1 indicator; unsaved asterisk remains independent of pagination.

## Page indicators and unsaved changes

User approves retaining the asterisk (*) for unsaved settings changes. Single-page
menus and choice pickers omit the redundant 1/1 indicator; multi-page screens keep
their page count. The asterisk remains independent of pagination (alone on a
single page, alongside the count on multiple pages). Calibration wizard step
counters remain, since they indicate progress through a procedure.

## Preview and layout

[previews/ui-menu-review.html](previews/ui-menu-review.html) is the self-contained
HTML fragment used for the in-conversation clickable review. It uses example data
only and has no network/hardware access. The LCD view is 320 by 240 pixels; root
settings use four large 150-by-64-pixel tiles in a 2-by-2 grid: Height presets
top-left, UI top-right, Motion control bottom-left and Calibration bottom-right. UI repeats this tile geometry: Colours top-left, Theme top-right, Screensaver
bottom-left, Sounds bottom-right. Height presets has M1 top-left, M2 top-right,
M3 bottom-left; bottom-right stays empty. Both submenus retain Back/Save footers;
Cancel remains on the root settings screen. Preset tiles open their numeric height
editor directly. Calibration uses the same tiles: Height top-left (height calibration), Touch
screen top-right, Current height bottom-left, Results bottom-right. Its footer
also remains Back/Save, without pagination. UI / Colours also uses four tiles: Boxes top-left, Text top-right, Highlights
bottom-left, Values bottom-right. Each opens its existing colour palette; the
submenu retains Back/Save, with no pagination. Other child lists retain
two 312-by-64-pixel rows per page and 46-pixel edge footer buttons. Numeric entry,
palette, override/restore, home motion/fault states and encoder teach steps are
represented. Full structure reveals all branches, including conditional fields.

This is a navigation/layout mockup, not pixel-identical ILI9341 font rendering or
firmware/motor simulation. Values, timing and provisional input ranges are
illustrative, not measured board data or agreed runtime/calibration parameters.
Timed calibration and current-envelope timing/interpolation details remain undefined
where the backlog has not yet specified them. Local Save is preview-only memory.

Motor test layout correction: Lower is on the left and Raise on the right.
Both are hold-to-run controls; releasing stops the simulated movement. The user
approved removing the redundant Stop button; only Back remains in this footer.
On Home, "Touch to stop" appears only during automatic M1/M2/M3 motion, never
during manual Raise/Lower holds or while idle.
This changes the preview only, not the firmware.

## Full proposed hierarchy

| Top level | Subgroup | Fields / destinations |
| --- | --- | --- |
| UI | Colours | Boxes; Text; Highlights; Values; 3-by-4 colour picker. |
| UI | Theme | Light; Dark. |
| UI | Screensaver | Type; Time. |
| UI | Sounds (future) | Motor-beep enable; Events/tones (definition pending). |
| Calibration | Touch-screen calibration | Existing touch-point procedure; guided screen layout to review. |
| Calibration | Height calibration | Encoder: lowest point + height, highest point + height, review/save; Timed: full-travel timing wizard, detailed flow still to agree. |
| Calibration | Current height/reference | Set/check current reference. Home readout remains a shortcut. |
| Calibration | Calibration results | Physical travel, read-only; encoder counts/cm in encoder mode; full-travel up/down times in timed mode. |
| Height presets | M1, M2, M3 | Preset heights. |
| Motion control | Height limits | Minimum height; Maximum height; display the calibrated physical range separately. |
| Motion control | Speed profile | Four tiles: Lower speed top-left; Raise speed top-right; Ramp up time bottom-left (0–5 s, 0.1 s steps; all motion starts); Deceleration bottom-right. Deceleration opens Distance (top-left) and Minimum PWM (top-right). |
| Motion control | Envelope | Raise envelope; Lower envelope. Each envelope replaces its standalone directional current limit: Point 1 current/time, Point 2 current/time, Point 3 steady current only. |
| Motion control | Directions | Motor direction; Encoder direction only in encoder mode. |
| Motion control | Mode | Encoder or Timed selector. |
| Motion control | Maximum run time | Presets only, persisted 1–3600 s in whole seconds, default 120. |
| Motion control | Calibration overrides | Encoder counts/cm in encoder mode; full-travel up/down time in timed mode. Learned versus active values; Override and Restore calibration actions. |
| Motion control / Diagnostics | Motor Test | Held Raise/Lower, height/current and mode-appropriate observations; Lower left / Raise right, hold-to-run, Back only. |
| Motion control / Diagnostics | Encoder inputs | A/B, decoded counts; only in encoder mode. |
| Motion control / Diagnostics | Limit switches (future) | Lower/upper input status. |
| Motion control / Diagnostics | Fault / recovery | Fault details; review of the home-screen Reset control held for 3 seconds. |

Subgroups/page order, Diagnostics details and Sounds settings are proposed, not
newly agreed features. Encoder-free operation is still FW-06 future work; do not
silently substitute timed estimates on an unexpected encoder failure.

## Directional current envelopes

User requires two independent user-defined three-point envelopes: Raise and Lower.
Each replaces its previous standalone current-limit setting. Points 1 and 2 each
have current and time; point 3 has only the steady-state current. In the preview,
each envelope opens one tile page: Point 1 top-left, Point 2 top-right, Point 3
bottom-left. Each point opens its own inputs: Current and Time for points 1/2;
Steady current only for point 3 per the earlier requirement. A clarification is
pending whether the latest wording also requests time for point 3. Point pages
retain Back/Save and have no page count since they fit on one page. Current retains the previous 0.1–5 A, 0.1 A input range pending
any requested change. Times use provisional preview bounds 0–3600 s and 0.1 s
precision, explicitly marked Range to agree. All displayed defaults are examples.
Timing interpretation, interpolation, transition to steady current and the start
of the envelope are not yet agreed. No protection curve is simulated or enforced;
firmware still uses its existing fixed directional current limits. These are
protection thresholds, not a commanded current waveform.

## Ramp up time requirement

The user defines Ramp up time as 0.0–5.0 seconds in 0.1-second steps. It applies
at every start of motion, including automatic M1/M2/M3 moves and held Lower/Raise
commands. Zero disables ramp-up. The preview offers numeric entry with this range
and precision (illustrative initial value 0.0 s); it does not simulate PWM ramping.
Ramp shape and interaction with minimum PWM, deceleration on short moves and
protection remain engineering details to settle before firmware implementation.

## Calibrated values and manual overrides

- Keep learned calibration separate from editable effective values. Show CAL or
  USER OVERRIDE text; an amber semantic accent is an additional cue, not the only
  warning. Keep it readable under colour customisation and both themes.
- Height limits are user settings within taught physical travel. Display their
  source/range, but do not overwrite physical calibration when they change.
- Derived scale/timing values are under Calibration overrides. The detail screen
  shows learned value, active value and unit, then explicit Override and Restore
  calibration controls. Avoid generic confirmation dialogs for everyday edits.
- Changing conversion data must communicate the effect on height reference before
  applying it. Encoder-scale changes currently invalidate height in the firmware;
  final behavior for timed-model edits remains to be designed.
- Physical calibration remains read-only in the results view; update it through
  calibration. Whether physical values may have a separate advanced override is
  unresolved. Teaching endpoints has not yet been specified to automatically
  replace height limits; do not assume that policy from the preview.

## Home screen and editing flow

The preview keeps home controls/height visible during preset motion and displays
Moving to Mx status; any stop contact ends the local example. Manual Raise/Lower
examples update height while held. Fault view includes the requested 3-second
Reset hold and leaves further moves requiring a new command. These illustrate
UI-03/UI-04/UI-05; none of those firmware backlog fixes is implemented yet.

Back goes up a level. Numeric OK accepts into a settings draft; local Back cancels
the field. Draft changes survive navigation; Save/Cancel finish the settings
transaction. Palette Back restores its entry value. Calibration has a dedicated
completion step, while physical results and operating settings remain distinct.
This transaction/calibration presentation remains subject to approval.

## Preview checks and limits

JavaScript syntax and a local DOM harness cover 66 rendered states, menu/field
navigation, 320-by-240 button geometry, override/restore, theme/mode selection,
conditional encoder fields, manual calibration-height entry, palette cancellation,
and fault reset. Source contains no fetch/XHR calls. A browser screenshot/layout
check could not run: the installed Chromium launcher points to a missing binary,
and downloading its replacement was blocked (HTTP 403). Do not describe this as
browser-verified or hardware-validated. The user-facing rendering is for design
review; final text metrics/touch behavior need browser/hardware checks before
implementation is accepted. No firmware tests or CI were run for this preview.

Latest firmware refinements centre text in rows/tile groups and align screensaver
type with the time number's right edge. Calibration overrides uses ENCODER and
MAN plus active value; CAL awaits real learned calibration. Reset hides on a
successful hold before release, while retaining release/fresh-command gating.
The HTML prototype predates these refinements and remains a design reference;
current firmware/checkpoint documentation takes precedence.
