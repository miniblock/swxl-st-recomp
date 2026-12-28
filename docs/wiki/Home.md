# Samurai Warriors: Static Recompilation

![Title screen](../screenshots/title.jpg)

This is the player's manual for the native Windows versions of *Samurai Warriors* and *Samurai Warriors: Xtreme Legends*, and for **Purgatory Castle**, an endless tower mode created for this project.

The original game program is converted to C++ ahead of time and compiled as a 64-bit Windows program. The game itself is the original one. Graphics, sound, saving and controls are handled by a modern runtime.

> **You need your own USA disc images (ISO).** No game data is included or offered here.

## Contents

- [What's New](Whats-New.md): What each version added and fixed
- [Installation](Installation.md): Step by step, with the HD interface and the HD textures
- [Launcher Menu](Launcher-Menu.md): Choosing a game, settings, adding discs, updating and uninstalling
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
| Samurai Warriors: Xtreme Legends | `SLUS_210.80` | Xtreme Legends and Purgatory Castle |
| Samurai Warriors | `SLUS_208.78` | Samurai Warriors, Purgatory Castle, and the extra content in Xtreme Legends |

Setup needs both.

- Optional: `sw_hd_gui_elements.zip`, the HD interface. It is a separate file, offered next to Setup.

## First steps

The [Installation](Installation.md) guide explains each one with pictures.

1. Open `Samurai Warriors Setup.exe`. It is a single file.
2. Choose your two disc images. Both are required.
3. Choose where to install. **Create HD textures** is optional and can also be done later, in the launcher.
4. Select **Install**. Your PC builds the games, which takes several minutes, and the launcher opens when it finishes. Later, open **Samurai Warriors** from the desktop. If another program already has a shortcut with that name, ours is called **Samurai Warriors (Recomp)**.
5. For sharp letters, menu labels and button symbols, select **Add Discs** and choose `sw_hd_gui_elements.zip` in the **HD Interface** card.
6. Choose a game and select **Play**.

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
