# Firmware repository migration — 4 December 2026

Canonical source: **https://github.com/FLRHW/Desk_controller_source**.
Hardware remains **https://github.com/FLRHW/Desk_controller**.
The old FLRHW/Touch repository retains historical display/port work; subsequent
desk firmware development should happen here.

| Previous location | Current location / status |
| --- | --- |
| Touch/driver at1e81921db8df00b3998c1d2e52843fe0f087045d | Imported unchanged, followed by migration/documentation commits on driver and main |
| Touch/beep at5861c76dbefd9cb67e29d9f80a42484cfbe8c911 | Desk_controller_source/beep, exact same commit |
| Desk_controller_source main/dev at91ffe250d4733535581eeb637bed26dfd69dbb38 | Old working tree superseded on main; recoverable in Git history and legacy dev |
| Touch dev/fix/port branches and PR #3 | Historical source-repository work, not active branches/PRs here |

Import commit40b5ac1300f3ec6cf9dca84c49afa268f374bbaa has the original Touch driver
as first parent and the old destination main as second parent. Its tree exactly
matches the Touch driver snapshot. Original commit IDs, authors, parent graphs,
all 139 driver commits, 136 beep commits, binary files and executable modes remain
intact. Documentation added afterwards identifies the canonical repository.
No source code, build input, NVM layout, GUI behaviour or USB wire format changed.

## Keep using your existing local Touch folder

A folder named Touch can use the new repository; it does not need renaming.
These commands retain the old remote under `touch-history`, set the new origin,
and keep local colour edits/build products in place. Run the remote rename only
once. If you have already changed remotes, inspect `git remote -v` first.

```sh
cd /mnt/Data/01_Engineering/01_Projects/93_Touch_display_test/Touch
git status
git remote rename origin touch-history
git remote add origin git@github.com:FLRHW/Desk_controller_source.git
git fetch origin
git switch driver
git branch --set-upstream-to=origin/driver driver
git pull --ff-only
```

Because the original driver history is preserved, a checkout at the previous
published driver tip fast-forwards. Do not force/reset if Git reports divergent
local commits; review them first. Uncommitted edits are not discarded by these
commands. The migration changes documentation only, so it does not overwrite your
palette or generated Debug files. Future firmware updates may touch those paths.
Do not delete the old folder or drop stashes merely to change repository location.

For a separate fresh checkout, use the clone command in README.md. A later
same-day cleanup renamed the active CubeIDE/CubeMX project to Desk_controller.
Remove the old Touch project from the workspace without deleting its disk files,
pull the rename, then import the SW_repo root directory as Desk_controller.
Do not select the IOC file in the root-directory chooser. Keep your local changes
and stashes until transferred. Clean and Build before debugging; select the shared
Desk_controller Debug launcher. It targets Debug/Desk_controller.elf.
The obsolete StrobeHMI launcher and tracked Debug/Touch.elf/map/list were removed;
historical OLD_Debug files remain archival. The migration verification below
records the move itself, before this later build-metadata rename.

## Verification and historical evidence

The history bundle SHA-256 was
`d1d7be18f75c881cad54d492089bfc47c521a33972bad8537cd62c4440bea90b`.
Export/import verified that checksum, original branch heads and git fsck integrity.
The one-off public import branch and its transfer parts were deleted by the
successful import job; they are not ancestors/files of main or driver.

The migration was verified by comparing every source path/blob/mode with the
original 1e81921 tree. Only README and migration/current-location documentation
are changed. Build-input fingerprints in ARM_BUILD_REPORT.json remain valid.
No regression suites/ARM build were rerun for this documentation-only move;
previous 58-suite/ARM results and all hardware-validation distinctions are carried
forward in SESSION_STATE.md. Any old Touch URLs in dated history retain their
historical meaning. Current GUI work should use this repository's USB_PROTOCOL.md.
