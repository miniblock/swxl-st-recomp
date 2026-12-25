# Launcher Menu

![Launcher](../screenshots/launcher.jpg)

## SELECT GAME

| Game | Needs |
|---|---|
| **Samurai Warriors** | The Samurai Warriors disc |
| **Xtreme Legends** | The Xtreme Legends disc. If *Samurai Warriors Content* is on, also the Samurai Warriors disc or its remembered content |
| **Purgatory Castle** | The Xtreme Legends disc, plus the Samurai Warriors disc or its remembered content |

If something is missing, the entry is dimmed and tells you what to add. Once you have a record in Purgatory Castle, its entry shows the best floor and KO count.

| Button | Action |
|---|---|
| **Play** | Starts the selected game. The launcher hides and returns when you close the game |
| **Settings** | Opens the options below |
| **Add Discs** | Adds disc images or the HD Texture Pack |
| **Exit** | Closes the launcher |

Only one game can run at a time.

Drag the top band to move the window. Its size is fixed, and it opens smaller on a small screen.

![Purgatory Castle selected](../screenshots/launcher-purgatory.jpg)

## Controls

| Action | Keyboard and mouse | Xbox controller |
|---|---|---|
| Move | Arrow keys, Tab or mouse | D-pad or left stick |
| Select / play | Enter or click | A (Start also plays from the main screen) |
| Adjust a setting | Left / Right, or click | D-pad or left stick, left / right |
| Open Settings from the main screen | Select the button | X |
| Open Add Discs from the main screen | Select the button | Y |
| Back / exit | Esc | B |

## Settings

![Settings](../screenshots/launcher-settings.jpg)

Changes apply the next time you start a game. **Save** keeps them, **Back** discards them, and **Recommended** restores the default values so you can review and save them.

| Setting | Values | Default | Purpose |
|---|---|---|---|
| **Internal Resolution** | 1× Original, 2× Recommended, 3× Sharp, 4× Highest | 2× | 3D detail. Lower it if the game runs slowly |
| **Aspect Ratio** | 16:9 Widescreen, 4:3 Original | 16:9 | Widescreen shows more of the battlefield. Purgatory Castle always uses 16:9 |
| **Interface** | At screen edges, Centered, Stretched | At screen edges | How menus and the HUD fit a wide screen. The first two keep their proportions |
| **Antialiasing** | Off, On, Highest quality | On | Smooths model edges. Highest quality also forces internal resolution to 4× |
| **Button Symbols** | Xbox, Shapes Modern, Shapes Classic | Xbox | Button artwork. Xbox also changes the shoulder buttons, as shown below |
| **Sound** | Stereo, 5.1 Surround | Stereo | 5.1 needs surround speakers configured in Windows |
| **Samurai Warriors Content** | Off, On | On | Extra characters, stages and modes in Xtreme Legends. Off also stops using the remembered content |
| **Enhanced Textures** | Off, On | On | Uses the HD Texture Pack. Shows *Pack not added* until you add it |
| **Fullscreen** | Off, On | Off | Starts in full screen. F11 switches while playing |

**Shoulder buttons on an Xbox controller**

| Original button | Button Symbols: Xbox | Button Symbols: Shapes |
|---|---|---|
| L1 / R1 | LT / RT | LB / RB |
| L2 / R2 | LB / RB | LT / RT |

### Player controls

**Settings > Controls** assigns each controller, and the keyboard and mouse, to Player 1 or Player 2.

- Controllers are numbered in the order they are detected. Changing one player's controller swaps both.
- The keyboard and mouse can share a player with a controller, or be off.
- For two players with one controller, give the controller to one player and the keyboard and mouse to the other. Save before you play.
- Player 2 joins by pressing **Start** where the game shows **2P PRESS START**. The assignment does not add co-op to single-player modes.

## Add Discs

![Adding discs](../screenshots/launcher-discs.jpg)

Choose a file with the button on its card, or drag it onto a card. **Find My Files** looks in Downloads, Desktop, Documents, the program's folder and DVD drives.

| Card | File | Purpose |
|---|---|---|
| **Samurai Warriors** | ISO, `SLUS_208.78` | Plays the first game and supplies its content to Xtreme Legends |
| **Xtreme Legends** | ISO, `SLUS_210.80` | Required for Xtreme Legends and Purgatory Castle |
| **HD Texture Pack** (optional) | ZIP | Sharper characters, menus and battlefields. Do not unpack it. Without it, the original textures are used |

- Files are recognized by their contents, not by their name.
- Your original files are never changed.
- An ISO on the same drive as the game normally uses no extra space. Otherwise it is copied.
- Incomplete images, other games and other regions are rejected with an explanation.

## Installing

![Setup](../screenshots/setup-welcome.jpg)

1. **Welcome.** Select **Next**. No administrator password is needed.
2. **Choose a folder.** Setup shows the space needed and the space available. Use an empty folder, not the root of a drive.
3. **Your discs.** Xtreme Legends is required to continue. The rest can be added later.
4. **Install.** You can cancel; a previous installation is then restored.
5. **Ready to play.** Leave **Play now** checked to open the launcher.

![Installing](../screenshots/setup-installing.jpg)

## Updating

Close the game, open the new Setup and choose the **existing** installation folder. The button changes to **Update**. Your saved games, disc images and settings are kept. A verified copy of the saved games is placed in `save-backups` first.

## Uninstalling

Use **Windows Settings > Apps > Samurai Warriors**. Saved games, disc images, backups and files changed since installation always stay on the PC. Leave **Keep my settings and installed cache files** checked to keep those too.

## If a game does not start

If the game closes with an error in its first 30 seconds, the launcher shows a message with an **Open log** button. Try **Settings > Recommended** first.
