# Samurai Warriors: Static Recompilation

![Title screen](../screenshots/title.jpg)

This is the player's manual for the native Windows versions of *Samurai Warriors* and *Samurai Warriors: Xtreme Legends*, and for **Purgatory Castle**, an endless tower mode created for this project.

The original game program is converted to C++ ahead of time and compiled as a 64-bit Windows program. The game itself is the original one. Graphics, sound, saving and controls are handled by a modern runtime.

> **You need your own USA disc images (ISO).** No game data is included or offered here.

## Contents

- [Launcher Menu](Launcher-Menu.md): Installing, choosing a game, settings, adding discs, updating and uninstalling
- [Recomp Menu (F1)](Recomp-Menu.md): Picture, resolution and key options available while you play
- [Game Menus](Game-Menus.md): The menus of the original games, and what IMPORT adds
- [Purgatory Castle](Purgatory-Castle.md): How to play the tower
- [Purgatory Castle: Modifiers](Purgatory-Castle-Modifiers.md): Every upgrade, curse, guardian gift, event and weapon

## What you need

- 64-bit Windows 10 or 11.
- A processor with AVX2.
- A DirectX 12 compatible graphics card.
- Your own USA disc images:

| Game | Disc | Needed for |
|---|---|---|
| Samurai Warriors: Xtreme Legends | `SLUS_210.80` | Xtreme Legends and Purgatory Castle. Setup requires it |
| Samurai Warriors | `SLUS_208.78` | Samurai Warriors, Purgatory Castle, and the extra content in Xtreme Legends |

## First steps

1. Keep `Samurai Warriors Setup.exe` and `Samurai Warriors.data` **in the same folder**.
2. Open `Samurai Warriors Setup.exe` and choose where to install.
3. Add your disc images. You can also add the optional HD Texture Pack.
4. Select **Install**, then open **Samurai Warriors** from the desktop or the Start menu.
5. Choose a game and select **Play**.

![Launcher](../screenshots/launcher.jpg)

While playing, press **F1** for the menu, or hold **Select/View** and press **Start/Menu** on a controller.

## Where your progress is kept

All paths are inside the installation folder.

| File | Contents |
|---|---|
| `saves\game.sav` | Saved games of Samurai Warriors and Xtreme Legends |
| `saves\import-sw1.dat` | Samurai Warriors content remembered for Xtreme Legends |
| `data\purgatory\progress.txt` | Purgatory Castle record and last run |
| `save-backups` | Copies made by Setup before an update |

Game text is in English. Only the USA versions are supported.
