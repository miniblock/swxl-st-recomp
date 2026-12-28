# Launcher Menu

![Launcher](../screenshots/launcher.jpg)

## SELECT GAME

| Game | Needs |
|---|---|
| **Samurai Warriors** | The Samurai Warriors disc |
| **Complete version** | Xtreme Legends with the content of the first game. Needs the Xtreme Legends disc. If *Samurai Warriors Content* is on, also the Samurai Warriors disc or its remembered content |
| **Purgatory Castle** | The Xtreme Legends disc, plus the Samurai Warriors disc or its remembered content |

If something is missing, the entry is dimmed and tells you what to add. Once you have a record in Purgatory Castle, its entry shows the best floor and KO count.

| Button | Action |
|---|---|
| **Play** | Starts the selected game. The launcher hides and returns when you close the game |
| **Settings** | Opens the options below |
| **Add Discs** | Adds disc images and the HD interface, and creates the HD textures |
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
| **Internal Resolution** | 720x480, 1280x720 (recommended), 1920x1080, 2560x1440, 3200x1800, 3840x2160. In 16:10: 640x400 to 3840x2400. In 4:3: 640x480, 1280x960, 1920x1440, 2560x1920, 3200x2400, 3840x2880 | 1280x720 | Detail of the 3D picture and of the HD interface. Lower it if the game or its menus run slowly |
| **Aspect Ratio** | 16:9 Widescreen, 16:10, 4:3 Original | 16:9 | Widescreen shows more of the battlefield. 16:10 fits the Steam Deck. Purgatory Castle always uses one of the two wide shapes |
| **Field of View** | 54° Original, 60°, 65° Recommended, 70°, 75°, 80° (in 4:3: 42° to 64°) | 54° | How much of the battlefield you see. Higher values show more, with smaller fighters. You can also change it while you play, with F1 |
| **Interface** | At screen edges, Centered, Stretched | At screen edges | How menus and the HUD fit a wide screen. The first two keep their proportions |
| **Antialiasing** | Off, On, Highest quality | On | Smooths model edges. Highest quality also raises a lower internal resolution to 2560 wide |
| **Anisotropic Filtering** | Off, 4x, 8x, 16x | Off | Sharper ground and walls seen at an angle. Best with HD textures. Uses more of the graphics card |
| **Lock-On** | Off, On | On | Lets the right stick lock on to enemy officers. See [Lock-on and horse whistle](Recomp-Menu.md#lock-on-and-horse-whistle) |
| **Camera Speed** | 1 to 10 | 5 | How fast the right stick turns the camera |
| **Invert Camera X** / **Invert Camera Y** | Off, On | Off | Turns the camera the other way |
| **Button Symbols** | Xbox, PlayStation | Xbox | Button artwork, with the HD interface ZIP. Xbox also changes the shoulder buttons, as shown below |
| **Sound** | Stereo, 5.1 Surround | Stereo | 5.1 needs surround speakers configured in Windows |
| **Samurai Warriors Content** | Off, On | On | Extra characters, stages and modes in Xtreme Legends. Off also stops using the remembered content |
| **Enhanced Textures** | Off, On | On | Uses the HD textures. Shows *Not created* until you create them |
| **Fullscreen** | Off, On | Off | Starts in full screen. F11 switches while playing |

**Shoulder buttons on an Xbox controller**

| Original button | Button Symbols: Xbox | Button Symbols: PlayStation |
|---|---|---|
| L1 / R1 | LT / RT | LB / RB |
| L2 / R2 | LB / RB | LT / RT |

### Player controls

**Settings > Controllers** assigns each controller, and the keyboard and mouse, to Player 1 or Player 2.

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
| **HD Interface** (optional) | `sw_hd_gui_elements.zip` | Sharp letters and menu labels, and the button symbols of Xbox and PlayStation controllers. Do not unpack the ZIP |
| **HD Textures** (optional) | Made on your PC | Sharper characters, menus and battlefields. Without them, the original textures are used |

- Files are recognized by their contents, not by their name.
- Your original files are never changed.
- An ISO on the same drive as the game normally uses no extra space. Otherwise it is copied.
- Incomplete images, other games and other regions are rejected with an explanation.

## Installing

For a step-by-step guide, see [Installation](Installation.md).

![Setup](../screenshots/setup-ready.jpg)

Setup is one window and one file. It contains nothing from the games: it builds them, and the launcher, on your PC from your own discs.

1. **Samurai Warriors disc** and **Xtreme Legends disc.** Choose each ISO, or drag both onto the window. Both are required.
2. **Install folder.** Setup shows the space needed and the space available. Use a new or empty folder, not the root of a drive.
3. **Install.** Building the games takes several minutes, depending on the processor. You can keep using the PC. **Cancel** leaves everything as it was.
4. **The launcher opens by itself** when everything is ready. If Setup has something to tell you, it stays open and shows **Play** instead.

Setup never replaces a shortcut of another program. If the name is taken, ours is called **Samurai Warriors (Recomp)**.

No administrator password is needed.

### HD interface

`sw_hd_gui_elements.zip` is a separate, optional file. It has only our own letters, label shapes and button icons, and the launcher colors them with the palettes of your discs.

1. Open the launcher and select **Add Discs**.
2. Choose the ZIP in the **HD Interface** card, or drag it there. Do not unpack it.
3. Wait for it to finish. It can take about a minute.

Without it, the games show their original letters and button symbols, even if **Button Symbols** is set to Xbox. The interface looks sharpest at 1920x1080 or more.

### HD textures

Mark **Create HD textures** in Setup, or choose **Add Discs** in the launcher at any time. The original textures are taken from your own discs and enlarged with AI on your graphics card.

- Setup tests the graphics card and shows the estimated time before starting. The PC may be slow meanwhile.
- The games are installed first. If you stop, the finished textures are kept and **Continue** in Add Discs goes on from there.
- A graphics card with Vulkan is needed.
- The result is made by AI: some details may look different from the original.

![Building the games](../screenshots/setup-building.jpg)

## Updating

Close the game, open the new Setup and choose the **existing** installation folder. The button changes to **Update**, and the discs of that installation are used again. The games are built again, so it takes as long as the first time. Your saved games, disc images and settings are kept. A verified copy of the saved games is placed in `save-backups` first.

The HD interface and HD textures you already have are kept too. If the new version comes with a newer `sw_hd_gui_elements.zip`, add it again in **Add Discs** to get its new labels. [What's New](Whats-New.md) lists the changes of each version.

## Uninstalling

Use **Windows Settings > Apps > Samurai Warriors**. Saved games, disc images, backups and files changed since installation always stay on the PC. Leave **Keep my settings and installed cache files** checked to keep those too.

## If a game does not start

If the game closes with an error in its first 30 seconds, the launcher shows a message with an **Open log** button. Try **Settings > Recommended** first.

## Common questions

| Problem | What to do |
|---|---|
| Menus or battles run slowly | Lower **Internal Resolution** in Settings, or in the F1 menu while you play. Menus draw many layers and can be heavier than a battle |
| Menu labels are still blurry | Add the newest `sw_hd_gui_elements.zip` in **Add Discs**. A few labels keep their original drawing |
| The button symbols are not Xbox ones | Add the HD interface, and check **Settings > Button Symbols** |
| Setup rejects a disc | Use a complete ISO of the USA version. Other regions are not supported |
| Creating HD textures was interrupted | Open **Add Discs** and select **Continue** |
