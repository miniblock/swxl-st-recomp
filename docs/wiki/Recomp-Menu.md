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

On some laptops, press **Fn + F1**.

## Options

| Option | Values | Takes effect | Remembered |
|---|---|---|---|
| **Resume** | | Returns to the game | |
| **Picture Style** | Sharp + smooth edges (default), Sharp, Crisp, Crisp + smooth edges, Soft, Soft + smooth edges | At once | Yes |
| **Internal Resolution** | 1×, 2×, 3×, 4× | At once | No: the launcher's setting is used at the next start |
| **Interface Sharpness** | Soft, Sharp (default), Extra Sharp | Next start | Yes |
| **Edge Crop** | Off (default), 3%, 5%, 7%, 10% | At once | No |
| **Aspect Ratio** | 16:9 or 4:3 | At once, when it can be changed | Yes, when it can be changed |
| **Fullscreen** | On, Off | At once | No: the launcher's setting is used at the next start |
| **Controls** | | Shows the current keys, with a button to edit `keys.ini` | |
| **Change Keys** | | Opens the key list | Yes |
| **Quit Game** | | Asks for confirmation, then closes the game | |

- **Picture Style** controls how the picture is enlarged to fit the window.
- **Interface Sharpness** affects text, icons and menus.
- **Edge Crop** trims unwanted lines around the picture.
- **Aspect Ratio** is fixed when the version you are playing was built for 16:9. Choose the aspect ratio in the launcher instead.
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

## Function keys

These keys cannot be reassigned. Manual IMPORT is explained in [Game Menus](Game-Menus.md).

| Key | Action |
|---|---|
| **F1** | Opens or closes this menu |
| **F2** | Next picture style |
| **F6** | Switches discs, for a manual IMPORT |
| **F9** | Saves a problem report in the `reports` folder beside the save file, with a picture, a log and the state of the game |
| **F11** | Full screen or window |
