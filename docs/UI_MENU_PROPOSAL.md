# Layered settings menu proposal

Date: 2026-11-28. **Design discussion only: not approved or implemented.**
The user asked to decide the UI before any further firmware changes. Their
preferred top-level groups include UI, Calibration and Motion parameters, with
calibration overrides highlighted to prevent inadvertent changes. The proposal
below adds Diagnostics as a fourth group; this addition awaits agreement.

## Settings landing page

Use a 2-by-2 grid of large tiles: UI, Calibration, Motion, Diagnostics. On the
320-by-240 display, retain roughly 150-by-64-pixel tile targets and large spacing;
do not shrink targets merely to fit more entries. Child lists can retain two
large rows per page with local paging. Use short titles/breadcrumbs, e.g.
Settings > Motion > Speed profile, and an obvious Back action at every level.

## Proposed grouping

| Top level | Subgroups / contents |
| --- | --- |
| UI | Colours (boxes, text, highlights, values); Light/Dark theme; Screensaver (type and time together); Sounds/beeps when implemented. |
| Calibration | Touch-screen calibration; Height calibration wizard appropriate to encoder or timed mode; Set/check current height/reference; read-only results from completed calibration. |
| Motion parameters | Presets (M1/M2/M3); Speed profile (raise/lower duty, minimum PWM, ramp-up, deceleration distance); Protection (raise/lower current, current envelope, maximum run time); Operating mode/directions; Calibration overrides. |
| Diagnostics | Motor Test; encoder/current observations; fault details and recovery controls when implemented. |

These are future destinations, not claims that all listed functionality exists.
The hierarchy must support the planned encoder-free timed mode without showing
encoder-only fields as active options in that mode. Its height-calibration wizard
will differ from the encoder-count two-point wizard. Mode selection/automatic
fallback policy is not decided by this proposal.

## Calibrated values and manual overrides

- Preserve learned calibration separately from editable effective settings. Show
  a text badge such as CAL or USER OVERRIDE; use an amber semantic accent for
  overrides as an additional cue, never colour alone. It must remain readable
  under custom colours and Light/Dark themes.
- Sensitive derived values belong in a clearly labelled Calibration overrides
  page, rather than ordinary everyday controls. Show learned value, active value
  and unit. Require an explicit Override action to begin editing and provide
  Restore calibration. Avoid adding generic confirmation dialogs to every edit.
- Encoder counts/cm (or the corresponding timed travel model) is a calibration
  override. Changing scale must communicate the resulting reference/calibration
  invalidation before applying it; existing source already invalidates height
  when encoder scale changes.
- Distinguish taught physical travel limits from user operating min/max limits.
  Tighter user limits should not overwrite physical calibration. Show their source
  and calibrated range. Whether/how physical calibration itself can be overridden
  remains to be agreed; do not silently allow user limits beyond physical travel.
- The earlier FW-03 specification did not decide whether teaching endpoints
  automatically updates operating limits. That remains open, not implicitly
  resolved by grouping the fields in Motion parameters.

## Editing and calibration flow proposal

Back moves up a level; accepted field edits remain in a settings draft. Use a
clear dirty indicator and explicit Save/Cancel for the settings transaction,
retaining existing local OK/Back semantics. Completed calibration wizards have
an explicit completion/save step; aborting one preserves the last valid data.
The planned home-screen live height, home-preserving preset status, three-second
Reset and other backlog items remain separate planned behaviour changes.

Before implementation, agree the four root categories, subgroup names/order,
override/restore presentation and persistence/editing flow with the user. Then
produce/review concrete screen layouts at actual display dimensions. No firmware,
NVM layout, calibration or hardware change is authorized by this document alone.
