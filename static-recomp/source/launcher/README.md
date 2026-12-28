# Samurai Warriors launcher and setup

Offline Windows build. C# 5, WPF, .NET Framework 4.8, x64.
**Setup contains nothing from the games.** It carries our code, open tools and a recipe of
disc positions, and makes everything else on the player's PC from their two ISOs.

| File | Role |
|---|---|
| `SetupWindow.cs` | The single window of Setup |
| `Install.cs` | Staging, commit, rollback, migration, uninstall |
| `Forge.cs` | Reads the recipe, translates, compiles and links the five programs, compiles the launcher |
| `Artwork.cs` | Launcher pictures, button sheets and colored HD labels from the discs, SHA-1 checked |
| `HdMaker.cs` | Creates the HD textures: originals from the discs, enlarged with UltraMix Balanced through `bin\upscaler` |
| `hd_map.py` | Writes `resources/hd-map.tsv`, the disc position of each of the 1195 textures |
| `App.cs`, `UI.cs`, `Chrome.cs` | The launcher |
| `package-gui.py` | Builds `sw_hd_gui_elements.zip` from `gui/`: our letters, label shapes (`words-*`, `labels-*`) and button icons |
| `own_pieces.py` | Remakes our own pieces: button icons, flames, signs, HD card |
| `../recipes.py` | Writes the recipe: disc offset and length, zeros, or our own bytes, with SHA-256 |

## Build

```powershell
python static-recomp\source\launcher\package.py <new folder>
python static-recomp\source\launcher\check_package.py "<folder>\Samurai Warriors Setup.exe"
```

`package.py` writes one `Samurai Warriors Setup.exe`: the program, a ZIP and a 24-byte
footer (`SWXLPACK`, offset, length). Entries under `kit/` are only used while building and are
never installed. It stops if a source is newer than its compiled object.
`check_package.py` looks for any 32-byte piece of the package inside both ISOs. The expected
matches are common constants (powers of ten, alphabets, arctangent coefficients).
It does not see inside compressed pictures: keep `resources` free of game artwork.
`build.ps1` only compiles the program of Setup, with the `csc.exe` of Windows. The launcher
is the same code compiled during installation with the artwork from the discs.
The version number lives only in `Version.cs`. The HD interface is a separate ZIP made by
`package-gui.py`. Its label shapes hold no color: `Artwork.Lettering` and `Artwork.Label` add the palettes of the player's discs.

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

Unattended: `--update-to <folder> [--sw1 <iso> --xl <iso>] [--hd-pack <zip>] [--log <file>]` installs or
updates (0 = done, 1 = failed and restored, 2 = updated but the pack was not added).
`--add-hd-pack <zip> --root <folder> [--log <file>]` only adds the pack.

## HD textures

`Create HD textures` in Setup or the launcher. Unattended: `"Samurai Warriors.exe" --create-hd --root <folder> [--log <file>]`.
Finished textures wait in `.hd-work\textures` and join the installation all together, so it can be stopped and
continued. The upscaler is not in the sources: `package.py` takes it from `recomp_tex\upscaler`.

## HD pack (our own tests only)

The ZIP is no longer offered in the windows, but dropping it on Add Discs and `--add-hd-pack` still work.


`HdPack.cs`. `hd-pack.tsv` inside the ZIP names the product, format and version, and
lists every file with size and SHA-256. Only `textures/<16 hex>.png`,
`textures/textures_index.tsv` and `textures/textures_check.tsv` are accepted; anything
else, a missing file or a different size rejects the ZIP before extraction.
The derived indexes (buttons, Purgatory Castle) are never shipped: `BuildIndexes`
writes them from the pack index, `textures/purgatory` and `textures/buttons_*`, on
installation and on every update. That is how old installations keep their textures
without the ZIP.

## Developer checks

Never point tests at a real installation. The self-tests and `--capture` of the launcher need
an installed `Samurai Warriors.exe`; `--capture <folder> --sw1 <iso> --xl <iso>` on Setup draws its window.

For automation, start the executable with a process API and wait for its exit:
GUI executables started directly by PowerShell do not necessarily block.
`--show-command <file> --root <folder> --play <game>` writes a reproducible command
description without starting the game. `--startup-test <file>` writes managed
startup milliseconds at first render and closes. Measure wall-clock time too:
Windows can spend much longer loading/scanning the executable before Main.

`--capture` renders every view to PNG at 100% and 150%, using RenderTargetBitmap.
An AppContext override permits rendering in disconnected Remote Desktop sessions;
no registry changes are needed. Text bounds are checked in `layout-check.txt`.

`run_tests.py <package folder> [HD pack zip]` runs the real packages in `recomp_tex\work\launcher\tests`:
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
