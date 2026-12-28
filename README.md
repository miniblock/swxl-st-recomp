# Samurai Warriors: Static Recompilation

**The Warring States, rebuilt for Windows.**

![Xtreme Legends title screen in widescreen](docs/screenshots/title.jpg)

*Samurai Warriors* and *Samurai Warriors: Xtreme Legends*, statically recompiled from their original 2004 console releases into native 64-bit Windows programs. Widescreen presentation, high-resolution rendering, modern controls, a graphical launcher, and an all-new mode: **Purgatory Castle**.

`Windows 10/11 x64` · `Direct3D 12 / Vulkan` · `60 FPS` · `Bring your own game`

---

## Contents

- [About the project](#about-the-project)
- [The collection](#the-collection)
- [Screenshots](#screenshots)
- [What is new](#what-is-new)
- [Purgatory Castle](#purgatory-castle)
- [System requirements](#system-requirements)
- [Installation](#installation)
- [Guides](#guides)
- [How it works](#how-it-works)
- [Repository layout](#repository-layout)
- [Building from source](#building-from-source)
- [Current status](#current-status)
- [Credits](#credits)
- [Use of artificial intelligence](#use-of-artificial-intelligence)
- [Legal notice](#legal-notice)

## About the project

An emulator translates a console program while you play it. **Static recompilation** does that work ahead of time: the original machine code is converted to C++, then compiled into a regular Windows program. A custom runtime takes the place of the console hardware and handles graphics, sound, storage and controllers.

The game logic remains the original. Everything around it has been modernized.

## The collection

| Title | Description |
|---|---|
| **Samurai Warriors** | The original battles and stories of the Warring States period. |
| **Samurai Warriors: Xtreme Legends** | The expansion, with content from the first game brought in automatically. |
| **Samurai Warriors: Purgatory Castle** | A new roguelike tower mode created for this project. |

## Screenshots

Captured in 16:9, with 1920x1080 internal resolution and the optional HD textures.

| Battle of Kawanakajima | HUD and dialogue in widescreen |
|:---:|:---:|
| ![Battle of Kawanakajima](docs/screenshots/battle.jpg) | ![HUD and dialogue in widescreen](docs/screenshots/dialogue.jpg) |

| Character select | Battle map with Xbox buttons |
|:---:|:---:|
| ![Character select](docs/screenshots/character-select.jpg) | ![Battle map with Xbox buttons](docs/screenshots/battle-map.jpg) |

| Game modes, with the HD interface | Acquired weapons |
|:---:|:---:|
| ![Game modes](docs/screenshots/modes.jpg) | ![Acquired weapons](docs/screenshots/weapons.jpg) |

### Launcher and installer

| Choosing a game | Purgatory Castle |
|:---:|:---:|
| ![Choosing a game](docs/screenshots/launcher.jpg) | ![Purgatory Castle](docs/screenshots/launcher-purgatory.jpg) |

| Settings | Adding your discs and HD textures |
|:---:|:---:|
| ![Settings](docs/screenshots/launcher-settings.jpg) | ![Adding your discs and HD textures](docs/screenshots/launcher-discs.jpg) |

| Setup | Building the games |
|:---:|:---:|
| ![Setup](docs/screenshots/setup-ready.jpg) | ![Building the games](docs/screenshots/setup-building.jpg) |

## What is new

### Presentation

- **True 16:9 widescreen** that shows more of the battlefield instead of stretching the picture.
- **Rebuilt HUD layout.** Life, dialogue, map, KO counter and reward screens keep their proportions and move to the edges of the screen.
- **Internal resolution up to 4K** (3840x2160 in 16:9), with optional edge smoothing.
- **Clean, progressive picture**, without the horizontal lines of the original interlaced output.
- **High-definition textures**, made on your PC from your own discs. They load at startup to avoid hitches during battle.
- **Menu backgrounds and publisher logos** fill a widescreen display without distortion.

### Gameplay and convenience

- **One-time IMPORT.** The first game's characters, stages and modes are added to Xtreme Legends automatically. The result is remembered, so the disc change is no longer needed.
- **Modern controls** with Xbox or PlayStation button artwork, and the matching shoulder-button layout.
- **Lock-on.** Press the right stick to keep an enemy with a name over his head in view, with a pulsing outline, and move it to change target. Each of two players has their own.
- **Free camera** on the right stick, with its own speed and inverted axes.
- **Whistle for your horse** by pressing the left stick, and it comes to your side. Not in castles or sieges.
- **Field of view** from 54° to 80°, changed while you play.
- **16:9, 16:10 and 4:3** pictures.
- **PC SETTINGS** inside the Options menu of each game.
- **Hide the interface** in battle with F4.
- **Center the camera** with the guard button, also while you attack.
- **Skippable opening movies**, even the first time you see them.
- **Messages written for PC.** Saving and loading no longer refer to console hardware.
- **Remappable keyboard and mouse** controls.
- **Two-player co-op and VS Mode** in split screen. Settings > Controls assigns each controller, or the keyboard and mouse, to a player.
- **Redesigned in-game menu (F1)** in the visual style of the original.
- **Native 60 FPS**, as the games were designed to run. Game speed is unchanged.

### Audio

- **Dialogue fix.** Corrected a sound timing error that cut off voice lines.
- **Optional 5.1 surround** output.

### Installation

- **An installer with nothing from the games inside.** It reads your own discs and builds the games and the launcher on your PC.
- **Graphical launcher** in the style of the games. No command line and no text files to edit.
- **Disc recognition by content**, not by file name, with clear messages for a wrong or incomplete image.
- **HD interface, as an extra ZIP.** `sw_hd_gui_elements.zip` adds sharp dialogue letters, more than 900 redrawn menu labels and the button symbols of Xbox and PlayStation controllers. Add it in the launcher.
- **HD textures made on your PC.** Setup or the launcher can enlarge the original textures of your discs with AI, using your graphics card.
- **Safe updates.** Saved games are backed up and verified before anything is changed.

## Purgatory Castle

*Every floor is a siege. Every victory has a price.*

Purgatory Castle is an original roguelike mode built inside the Xtreme Legends engine. Choose a warrior and climb a castle with no summit. When you fall, the climb is over and only your record remains. Climb alone or with a second player in split screen.

| Choose an upgrade | Fight with an elemental weapon |
|:---:|:---:|
| ![Choose an upgrade](docs/screenshots/purgatory-choice.jpg) | ![Fight with an elemental weapon](docs/screenshots/purgatory-battle.jpg) |

**The climb**

- **20 floors from five siege castles**, in random order. Repeats are avoided until the pool has been used, except on the general floors (5, 10, 15 and so on).
- **A different start.** The game remembers recent opening floors and avoids them in the next run.
- **Rising pressure.** Enemy damage grows by 10% of its base value on every floor, and one random enemy bonus rises with it.

**Two players**

- Each player opens one offering and the third disappears. **Every upgrade is shared by the team.**
- If one falls, the run ends for both. **GAME OVER** then offers a **RETRY** from character select.

**The guardians**

- Each floor is sealed by a guardian. Defeat it to open the way up.
- **Playable generals** stand guard on every fifth floor: one on floor 5, two on floor 10, and up to five together. They have their own encounter and defeat scenes.
- Guardians can carry a gift: double life, double attack, double defense or a Musou gauge that refills in seconds.

**The choice**

Break one of the three offerings at the start of each floor to shape your run.

| Upgrade | Effect |
|---|---|
| **BERSERK** | Hit harder as your life runs low. |
| **GLASS CANNON** | Far greater attack, at the cost of defense. |
| **VAMPIRE** | Recover life by fighting. |
| **SECOND CHANCE** | Survive a defeat that would have ended the run. |
| **ROULETTE** | Leave the reward to fate. |
| **CURSED CHEST** | Power, with a price. |

Other rewards improve attack, defense, life and Musou, or grant a new weapon with **Fire, Lightning, Ice** or **Blue Fire**. Weapon and element changes are visible on your character. Special events such as **SUDDEN DEATH** and **MUSOU FEVER** can change the rules of a floor.

## System requirements

| | Requirement |
|---|---|
| **System** | Windows 10 or 11, 64-bit |
| **Processor** | 64-bit CPU with **AVX2** |
| **Graphics** | Direct3D 12 or Vulkan |
| **Storage** | About 3 GB, plus your disc images |
| **Game data** | Your own USA disc images: `SLUS-20878` (Samurai Warriors) and `SLUS-21080` (Xtreme Legends) |

Development and testing used an NVIDIA Quadro M5000 and a GeForce RTX 3060. Other hardware has not been tested.

## Installation

1. Download `Samurai.Warriors.Setup.exe` from the [latest release](https://github.com/miniblock/swxl-st-recomp/releases/latest), and `sw_hd_gui_elements.zip` for the HD interface.
2. Open Setup, choose your Samurai Warriors and Xtreme Legends disc images, and the folder.
3. Select **Install** and wait several minutes while your PC builds the games. The launcher opens when it finishes.
4. **HD interface:** in the launcher, open **Add Discs** and choose `sw_hd_gui_elements.zip` in the **HD Interface** card. Do not unpack it. It adds sharp letters, menu labels and the button symbols of your controller.
5. Play.

HD textures are optional: mark **Create HD textures** in Setup, or create them later in **Add Discs**.

Running a newer Setup over an existing installation updates it and keeps your saved games and settings.

**The [installation guide](docs/wiki/Installation.md) explains each step, with pictures and solutions to common problems.**

## Guides

| Guide | Contents |
|---|---|
| [**Home**](docs/wiki/Home.md) | Start here |
| [**Installation**](docs/wiki/Installation.md) | Step by step, with the HD interface and HD textures |
| [**What's new**](docs/wiki/Whats-New.md) | What each version added and fixed |
| [**Launcher menu**](docs/wiki/Launcher-Menu.md) | Choosing a game, settings, discs, installation |
| [**In-game quick menu (F1)**](docs/wiki/Recomp-Menu.md) | Picture, sound and control options while you play |
| [**Game menus**](docs/wiki/Game-Menus.md) | The menus and modes of the original games |
| [**Purgatory Castle**](docs/wiki/Purgatory-Castle.md) | Rules, floors, guardians and records |
| [**Modifiers**](docs/wiki/Purgatory-Castle-Modifiers.md) | Every upgrade, special, weapon, enemy bonus and event |

## How it works

```text
 Your disc image
       |
       v
 Original program  -->  Translation to C++  -->  Native compilation  -->  Windows program
                                                                               |
                                      Graphics, audio, storage and input  <-----+
                                             (modified runtime)
```

1. The game program is read from **your** disc image.
2. **ps2-native-recomp** translates its machine code to C++.
3. Small patches add widescreen, automatic IMPORT and the Purgatory Castle hooks.
4. The result is compiled with LLVM together with the modified runtime.
5. Code that was not seen during the build is translated while the game runs, then kept for later.

## Repository layout

File and folder names are in English. Many code comments and the research documents are still in Spanish, the project's working language.

| Path | Contents |
|---|---|
| `static-recomp/source/runtime.patch` | All runtime changes, as a patch over ps2-native-recomp |
| `static-recomp/source/*.pnach` | Automatic IMPORT, horse whistle and Purgatory Castle hooks |
| `static-recomp/source/launcher/` | Launcher and installer (C#, WPF) |
| `static-recomp/source/purgatory-generator/` | Purgatory Castle floor generator |
| `recomp_tex/` | Texture matching, button artwork, build and test tools |
| `docs/` | Technical research on IMPORT and Purgatory Castle (Spanish), and the screenshots on this page |

## Building from source

To play, use the installer above. This is a developer workflow, and the repository alone does **not** produce a playable game. Several inputs are left out on purpose because they belong to others.

**You must provide**

- Your own disc images.
- The 16:9 patches by ElHecht, from the PCSX2 patches project.
- For the HD textures: `realesrgan-ncnn-vulkan` and the UltraMix Balanced 4x model, in `recomp_tex/upscaler`.
- A font for the in-game text, used to generate two headers.
- Artwork, icons and a title font for the launcher (`launcher/resources/`).
- Stage measurements for the floor generator (`pisos.json`), taken from your own copy of the game.

**Steps**

1. Clone [ps2-native-recomp](https://github.com/exoteric33/ps2-native-recomp) into `ps2-native-recomp/` and check out the commit in `static-recomp/source/ps2-native-recomp-commit.txt`.
2. Apply `static-recomp/source/runtime.patch`.
3. Generate the font headers:

   ```powershell
   python recomp_tex/tools/make_font_header.py <font.ttf> ps2-native-recomp/runtime/src/purgatory_font.hpp
   ```

   `recomp_tex/menu/make_menu_atlas.py` creates `host/quickmenu_atlas.hpp`. Set its font path first.
4. Place your disc images in `ps2-native-recomp/games/swxl/disc.iso` and `games/sw1/disc.iso`.
5. Build a version:

   ```powershell
   ./recomp_tex/build_game.ps1 xl-16x9   # also: xl-4x3, sw1-16x9, sw1-4x3, purgatory
   ```

Some scripts contain paths from the development computer and need adjusting. More detail is in [`building.txt`](static-recomp/source/building.txt) (Spanish).

## Current status

Both games start, load saved games and reach battle. Purgatory Castle is playable. This is a **work in progress**.

- No standard story battle has been formally verified from start to finish yet.
- Only the USA versions are supported, and in-game text is English.
- A short pause can occur the first time the game reaches code that was not included in the build.

## Credits

This project stands on the work of others.

| Project | Role |
|---|---|
| [**ps2-native-recomp**](https://github.com/exoteric33/ps2-native-recomp) by exoteric33, based on work by Samir Nuri | The recompiler and runtime at the heart of this project (MIT) |
| [**console-skill**](https://github.com/Jakeschincariol/console-skill) by Jake Schincariol | Console reverse-engineering and testing methods (MIT) |
| [**PCSX2**](https://pcsx2.net) | Behavior reference during research |
| [**PCSX2 patches**](https://github.com/PCSX2/pcsx2_patches), widescreen patches by **ElHecht** | 16:9 support for both games |
| [**Ghidra**](https://ghidra-sre.org) and [**Capstone**](https://www.capstone-engine.org) | Program analysis and disassembly |
| [**llvm-mingw**](https://github.com/mstorsjo/llvm-mingw), **CMake**, **Ninja** | Build tools |
| **DirectX Shader Compiler**, **WebGPU**, **SDL2** | Graphics, window and input |
| **Python**, **NumPy**, **Pillow** | Texture and build tools |
| [Real-ESRGAN ncnn Vulkan](https://github.com/xinntao/Real-ESRGAN-ncnn-vulkan) (Xintao Wang, nihui) | AI enlargement on the graphics card. MIT License |
| [Libre Franklin](https://github.com/impallari/Libre-Franklin) | Font of the HD dialogue letters and names. SIL Open Font License |
| [UltraMix Balanced 4x](https://openmodeldb.info) by Kim2091 | AI model for the HD textures. CC BY-NC-SA 4.0: not for commercial use |

Above all, thank you to **Omega Force** and **KOEI**, whose work made this worth preserving.

## Use of artificial intelligence

**This static recompilation was made with extensive help from artificial intelligence.** We state this openly.

| Tool | Role |
|---|---|
| **OpenCode** | Development environment that coordinated the AI agents |
| **Claude** (Anthropic) | Programming, analysis, review and documentation |
| **ChatGPT** (OpenAI) | Programming, launcher, installer and in-game menu |
| **DeepSeek** | Code exploration and implementation tasks |
| **Nano Banana** (Google) | Button icons |

AI was used for reverse engineering, writing code, building tools, testing and documentation, including this page. A person directed the project, made its design decisions and played the results.

## Legal notice

This is an unofficial fan project, not affiliated with KOEI TECMO GAMES or Sony Interactive Entertainment. You need your own copies of the games. All trademarks, artwork and game content belong to their respective owners.

The original code in this repository is available under the [MIT License](LICENSE). The license does not cover the games or any material owned by others. See [THIRD_PARTY.md](THIRD_PARTY.md).
