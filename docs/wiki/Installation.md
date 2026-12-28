# Installation

From your own discs to the first battle, in four steps. The HD interface and the HD textures are optional and can be added at any time.

## What you need

- 64-bit Windows 10 or 11, a processor with **AVX2**, and a DirectX 12 or Vulkan graphics card.
- About 3 GB of free space, plus the disc images if they are on another drive.
- Your own **USA** disc images (ISO) of **both** games:

| Game | Disc |
|---|---|
| Samurai Warriors | `SLUS_208.78` |
| Samurai Warriors: Xtreme Legends | `SLUS_210.80` |

No disc images are included or offered here. Other regions are not supported.

## 1. Download

From the [latest release](https://github.com/miniblock/swxl-st-recomp/releases/latest):

| File | Needed? | What it is |
|---|---|---|
| `Samurai.Warriors.Setup.exe` | Yes | The installer. It contains nothing from the games |
| `sw_hd_gui_elements.zip` | Optional, recommended | The HD interface. **Do not unpack it** |

Setup is not signed, so Windows may show a blue **Windows protected your PC** message. Select **More info > Run anyway**. You can compare the file with the SHA-256 value written in the release.

## 2. Install the games

![Setup](../screenshots/setup-ready.jpg)

1. Open Setup.
2. Choose the ISO of each game, or drag both onto the window. Wait for **Disc recognized** under each one.
3. Choose the install folder: a new or empty one, not the root of a drive.
4. Mark **Create HD textures** if you want them now. See [HD textures](#optional-hd-textures).
5. Select **Install**. Your PC builds the games from your discs, which takes several minutes.

![Building the games](../screenshots/setup-building.jpg)

The launcher opens by itself at the end. Later, open **Samurai Warriors** from the desktop.

## 3. Add the HD interface

This gives you sharp dialogue letters and names, more than 900 redrawn menu labels, and the button symbols of Xbox and PlayStation controllers. Without it, the games show their original letters and symbols.

![Adding discs](../screenshots/launcher-discs.jpg)

1. Close the game if it is running, and open the launcher.
2. Select **Add Discs**.
3. On the **HD Interface** card, select **Choose ZIP...** and pick `sw_hd_gui_elements.zip`. You can also drag the ZIP onto the card.
4. Wait until the card shows **Ready**. It can take about a minute: the launcher colors the new letters with the palettes of your own discs.
5. Go to **Settings > Button Symbols** and choose **Xbox** or **PlayStation**.

It looks sharpest with **Internal Resolution** at 1920x1080 or more.

**If your browser unpacked the ZIP by itself**, download it again and turn that option off. The launcher needs the ZIP, not the folder.

## 4. Play

Choose a game and select **Play**. While you play, press **F1** for the menu, or hold **Select/View** and press **Start/Menu** on a controller.

If it runs slowly, lower **Internal Resolution** and leave **Anisotropic Filtering** off.

## Optional: HD textures

These are made on your PC: the original textures of your discs are enlarged with AI on your graphics card, which needs Vulkan. Mark **Create HD textures** in Setup, or use the **HD Textures** card in **Add Discs** later. You can stop and continue another day.

They are separate from the HD interface. You can use one, the other, or both.

## Updating

1. Close the game and the launcher.
2. Open the new Setup and choose the folder where the game already is. The button changes to **Update**.
3. If the release has a newer `sw_hd_gui_elements.zip`, add it again as in step 3.

Saved games, settings, discs, the HD interface and the HD textures are kept. Versions up to 1.0.5 can be updated the same way.

## If something goes wrong

| Problem | What to do |
|---|---|
| **Install** stays gray | Both discs must say **Disc recognized**, and the folder must be empty or have the game in it |
| A disc is rejected | Use a complete ISO of the USA version, made from your own disc |
| Letters are still blurry, or the symbols are not the ones you chose | Check that the **HD Interface** card says **Ready**, and then **Settings > Button Symbols** |
| The launcher does not accept the ZIP | Choose the ZIP as you downloaded it, without unpacking or repacking it |
| There is no shortcut on the desktop | Open `Samurai Warriors.exe` in the install folder |
| A game closes at the start | Try **Settings > Recommended** in the launcher, then **Open log** in its message |

More detail in [Launcher Menu](Launcher-Menu.md). To remove the game, see [Uninstalling](Launcher-Menu.md#uninstalling).
