# Samurai Warriors launcher and setup

Private, offline Windows build. C# 5, WPF, .NET Framework 4.8, x64.
No runtime dependency download. All artwork, the title font and icons are embedded.

## Build

From the project root:

```powershell
& static-recomp\source\launcher\package.ps1 -Split -Output recomp_tex\work\launcher\dist
```

`package.ps1` never includes the HD textures. They are a separate ZIP that the
player provides, like the disc images:

```powershell
& static-recomp\source\launcher\package-hd.ps1 -Output recomp_tex\work\launcher\dist
```

`package.ps1` builds the launcher first, then packages the current runtime.
Run it only after the new game binaries have been integrated.
`build.ps1` uses the Windows Framework64 `csc.exe`; it does not require the
.NET SDK or Visual Studio. Checked-in/local `resources` files are sufficient.
The version number lives only in `Version.cs`; the build, the package report, the window
and the uninstall entry read it from there.
`menu_assets.py` rebuilds the selection highlight and the disc icons.
`assets.py` regenerates artwork resources from the user's local source files;
it is a developer-only tool requiring the already-installed Python/Pillow.

The recommended distribution has two files, kept together:

- `Samurai Warriors Setup.exe`
- `Samurai Warriors.data`

Without `-Split`, packaging produces a single executable with an appended ZIP
and a 24-byte footer (`SWXLPACK`, little-endian offset, little-endian length).
`SliceStream` restricts ZipArchive to the archive region. The split layout avoids
Windows' slow initial processing of a gigabyte-sized executable.

The installed launcher is `Samurai Warriors.exe`. Arguments:
`--play xl`, `--play sw1`, `--play purgatory`, `--uninstall`.
The shared import cache is explicitly passed as `PS2_IMPORT_CACHE` in `saves`,
because XL and Purgatory use different save folders.

The selection menu calls SW + XL **Complete version**. Each mode starts with
one mouse click (or Enter/A); Play remains available in the footer.
Purgatory Castle shows its description and the best floor/KO record on separate
lines. The last run never replaces the best record.

**Settings > Controls** assigns the first two detected controllers to Player 1/2
and keyboard/mouse to either player (or off). Swapping either controller swaps
both players, so a physical controller never drives two players. Settings are
`FIRST_CONTROLLER_PLAYER=1|2` and `KEYBOARD_PLAYER=0|1|2`; the launcher passes
`PS2_FIRST_CONTROLLER_PLAYER` and `PS2_KEYBOARD_PLAYER` to all runners.
Defaults preserve keyboard + controller 1 on Player 1; Recommended video settings
do not reset these assignments. Keyboard bindings remain under F1 > Change keys.
Assignments apply on next launch and do not enable co-op in single-player modes.

Unattended: `--update-to <folder> [--hd-pack <zip>] [--log <file>]` installs or
updates (0 = done, 1 = failed and restored, 2 = updated but the pack was not added).
`--add-hd-pack <zip> --root <folder> [--log <file>]` only adds the pack.

## HD pack

`HdPack.cs`. `hd-pack.tsv` inside the ZIP names the product, format and version, and
lists every file with size and SHA-256. Only `textures/<16 hex>.png`,
`textures/textures_index.tsv` and `textures/textures_check.tsv` are accepted; anything
else, a missing file or a different size rejects the ZIP before extraction.
The derived indexes (buttons, Purgatory Castle) are never shipped: `BuildIndexes`
writes them from the pack index, `textures/purgatory` and `textures/buttons_*`, on
installation and on every update. That is how old installations keep their textures
without the ZIP.

## Developer checks

All test output must stay in `recomp_tex\work\launcher`.
Never point tests at a real installation.

```powershell
& 'recomp_tex\work\launcher\bin\Samurai Warriors.exe' --capture 'recomp_tex\work\launcher\captures' --root 'recomp_tex\work\launcher\preview'
C:\Python39\python.exe static-recomp\source\launcher\compare_commands.py
C:\Python39\python.exe static-recomp\source\launcher\validate_package.py
& 'recomp_tex\work\launcher\bin\Samurai Warriors.exe' --self-test 'recomp_tex\work\launcher\integration-final' --package 'recomp_tex\work\launcher\dist\Samurai Warriors Setup.exe'
```

For automation, start the executable with a process API and wait for its exit:
GUI executables started directly by PowerShell do not necessarily block.
`--show-command <file> --root <folder> --play <game>` writes a reproducible command
description without starting the game. `--startup-test <file>` writes managed
startup milliseconds at first render and closes. Measure wall-clock time too:
Windows can spend much longer loading/scanning the executable before Main.

`--capture` renders every view to PNG at 100% and 150%, using RenderTargetBitmap.
An AppContext override permits rendering in disconnected Remote Desktop sessions;
no registry changes are needed. Text bounds are checked in `layout-check.txt`.

`run_tests.py [package folder]` runs the real packages in `recomp_tex\work\launcher\tests`:
fresh install, rejected ZIPs, adding the pack, both migrations, rollback, a process
killed during the commit, repeat update and uninstall, with fictional saves compared
by SHA-256. `--self-test` installs with hardlinked real ISOs and starts each runner.
`--test-system <folder>` redirects shortcut and uninstall-registration writes to
plain test files. Self-tests always set this. Never omit it during an installation
or uninstallation test.

## Safety and ownership

`resources/names.tsv` is the single translation table for paths, config and migration.
Original `static-recomp` files are read, never renamed. Payload SHA-256 hashes,
safe extraction paths and reparse-point checks protect installation.

Setup stages every file first, verifies hashes, backs up saves, and then commits
with a durable predeclared undo journal. Rerunning Setup recovers an interrupted
commit. Discs are renamed on migration, not copied. Unknown/conflicting old files
stay in place and are reported in `migration-notes.txt`.

`installed-files.tsv` records installer ownership, including HD textures. Files an old
version owned and the new one does not use are removed only if unchanged; first-version
program files only when the package replaces them.
Uninstall removes only unchanged owned files. User-created saves,
disc images and backups are deliberately always retained; the checkbox additionally
retains settings and installed cache files. No recursive directory deletion is used
by install/uninstall; only empty directories are removed.

The launcher embeds an 8,808-byte compressed, empty formatted card template,
generated with the runner's own `scripts/mcformat.py`. It has no saves or user data.
It is installed into `saves\game.sav` and `data\purgatory\purgatory.sav` only when
the respective card does not exist. XL, SW1 and Purgatory accepted it in private
2,602-frame runs without a format prompt; the card bytes remained unchanged.

Physical DVD import, a real Xbox controller, actual shortcut/registry integration,
32-bit Windows behavior and a complete game session need manual hardware checks.
