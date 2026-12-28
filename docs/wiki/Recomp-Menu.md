# Recomp Menu (F1)

This menu belongs to the recompilation, not to the original game. The game stops while it is open.

## Opening and moving

| Action | Keyboard and mouse | Controller |
|---|---|---|
| Open | F1 | Hold Select/View and press Start/Menu, or press Guide |
| Move | Up / Down or W / S, or mouse | D-pad or left stick |
| Adjust | Left / Right or A / D | D-pad left / right |
| Select | Enter, Space or click | A / Cross |
| Back or close | Esc or Backspace | B / Circle |

On some laptops, press **Fn + F1**. It is also in the game itself: **Options > PC SETTINGS**.

## Options

| Option | Values | Takes effect | Remembered |
|---|---|---|---|
| **Resume** | | Returns to the game | |
| **Picture Style** | Sharp + smooth edges (default), Sharp, Crisp, Crisp + smooth edges, Soft, Soft + smooth edges | At once | Yes |
| **Internal Resolution** | 720x480, 1280x720, 1920x1080, 2560x1440, 3200x1800, 3840x2160 (other sizes in 4:3) | At once | No: the launcher's setting is used at the next start |
| **Interface Sharpness** | Soft, Sharp (default), Extra Sharp | Next start | Yes |
| **Aspect Ratio** | 16:9, 16:10 or 4:3 | At once, when it can be changed | Yes, when it can be changed |
| **Camera > Field of View** | 54° (original), 60°, 65° (recommended), 70°, 75°, 80° (other degrees in 4:3) | At once | Yes, also in the launcher |
| **Camera > Camera Speed** | 1 to 10 | At once | Yes, also in the launcher |
| **Camera > Invert Camera X / Y** | On, Off | At once | Yes, also in the launcher |
| **Battle Interface** | On, Off | At once | No: it is on every time you start |
| **Fullscreen** | On, Off | At once | No: the launcher's setting is used at the next start |
| **Controls** | | Shows the current keys, with a button to edit `keys.ini` | |
| **Change Keys** | | Opens the key list | Yes |
| **Quit Game** | | Asks for confirmation, then closes the game | |

- **Picture Style** controls how the picture is enlarged to fit the window.
- **Interface Sharpness** affects text, icons and menus.
- **Aspect Ratio** is fixed while you play in 16:9 or 16:10. Choose the aspect ratio in the launcher instead.
- **Field of View** works in battles with one player. While you change it the menu moves out of the way, so you see the result. Two players keep the wide view the game already gives them.
- **Battle Interface** hides the bars, the map, the names and the messages during a battle. The pause screen keeps its own.
- **Quit Game** does not save for you. Save from the game's own menu first.

Remembered options are stored in `keys.ini`, next to the save file. Purgatory Castle has its own save folder, so it also has its own `keys.ini`.

## Change Keys

Select a button and press the new key or mouse button. **Esc** cancels. If the key was already in use, the two buttons swap keys. **Reset to Default Keys** asks for confirmation.

| Original button | Xbox name | Default keys |
|---|---|---|
| D-pad | D-pad | Arrow keys |
| Left stick | Left stick | W, A, S, D |
| Right stick | Right stick | I, J, K, L |
| Cross | A | Space, Enter, Keypad Enter |
| Circle | B | E, Middle Mouse |
| Square | X | Left Mouse |
| Triangle | Y | Right Mouse |
| L1 | LT | Left Shift, Mouse X2 |
| R1 | RT | F |
| L2 | LB | Q |
| R2 | RB | R |
| L3 | LS | X |
| R3 | RS | C |
| Start | Start | Esc |
| Select | Back | Tab, Backspace |
| Roll (walk keys also push the right stick) | Roll | Left Ctrl, Mouse X1 |
| L3 + R3 together | LS + RS together | V |

Xbox names are those shown when **Button Symbols** is set to Xbox in the [launcher](Launcher-Menu.md).

`keys.ini` can also make the mouse push a stick (`mouse_stick = left` or `right`). It is off by default.

## Lock-on and horse whistle

In every game, for one or two players. Each player has a target and a horse of their own.

![Lock-on](../screenshots/lock-on.jpg)

| Action | Controller | Default keys |
|---|---|---|
| Lock on, or let go | Press the right stick | C |
| Change target, while locked on | Right stick left or right | J, L |
| Turn the camera, with nobody locked | Right stick left or right | J, L |
| Tilt the camera | Right stick up or down | I, K |
| Camera behind your officer, also while attacking | LT / L1 | Left Shift |
| Whistle for your horse | Press the left stick | X |

You can lock on to the enemies that show their name over their head: playable characters, officers, and leaders such as Reserve Captain. Common soldiers and their captains do not count. The lock ends when the target is defeated or gets too far away.

The horse that comes is the last one you rode, or the one you have equipped. It stops at your side: mount it as usual when the horse symbol shows. If you whistle while running, it follows you and comes to your side when you stop.

The whistle fails if you have not ridden a horse in this battle and have none equipped. It also fails, even with one equipped, in castles, sieges, versus duels and Purgatory Castle.

## Function keys

These keys cannot be reassigned. Manual IMPORT is explained in [Game Menus](Game-Menus.md).

| Key | Action |
|---|---|
| **F1** | Opens or closes this menu |
| **F2** | Next picture style |
| **F4** | Hides or shows the interface during a battle |
| **F6** | Switches discs, for a manual IMPORT |
| **F9** | Saves a problem report in the `reports` folder beside the save file, with a picture, a log and the state of the game |
| **F11** | Full screen or window |
