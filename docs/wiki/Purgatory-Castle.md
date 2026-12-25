# Purgatory Castle

*An endless ascent. One record. Alone or together.*

Purgatory Castle is a roguelike tower built inside Xtreme Legends. Climb as many floors as you can. When you fall, the run is over. One or two players can take part.

For exact numbers, see [Purgatory Castle: Modifiers](Purgatory-Castle-Modifiers.md).

## Starting a run

1. Choose **Purgatory Castle** in the [launcher](Launcher-Menu.md). It needs Xtreme Legends and the Samurai Warriors content.
2. Choose a warrior. All 19 are available from the start, with their second outfits. **Triangle / Y** changes the model and **Circle / B** goes back.
3. Press **Start** on the map to enter the first floor.

A second player joins by pressing **Start** when **2P PRESS START** is shown at character select. See [Two players](#two-players).

Your warrior starts with at least 200 life, 260 attack and 150 defense, and with the full 8-hit combo and every charge attack. Enemies always use CHAOS difficulty.

## A floor, step by step

1. **Break one of three offerings.** They stand in front of you when you arrive, each with its reward written above it. The other two disappear. With two players, each opens one and the third disappears.
2. **Fight through the floor.** Officers and breakable objects give extra bonuses.
3. **Defeat every guardian.** This opens the gate.
4. **Walk to NEXT FLOOR.** Your life carries over.

The 35-minute limit starts again on every floor.

## Offerings

![Choosing an upgrade](../screenshots/purgatory-choice.jpg)

- Two offerings are regular upgrades. Most last for the whole run; healing and Musou refills are immediate.
- The third is always a **special**. Most are powerful but last one floor or a number of seconds.
- A **weapon** can take the place of one regular upgrade. If you still have your first weapon, one is always offered from floor 3. The second step is always offered from floor 6.
- You must be close to an offering to break it.

You can ignore the offerings, but you cannot return to a previous floor for them.

## Two players

- **One offering each.** Both players choose at the start of a floor. The one nobody opened disappears.
- **Upgrades belong to the team.** Both players receive the contents of both offerings, and the bonuses from officers, barrels and chests.
- **Weapons:** each player receives their own character's weapon, with the same rank and element.
- **SECOND CHANCE** gives one to each player.
- **Not shared:** life recovered per KO goes to whoever makes the KO, and the game's own pickups (food, temporary attack) to whoever takes them.
- **If either player falls, the run ends for both.**

## Officers and objects

- Named officers other than the guardians show their reward overhead. Each gives **+3%** attack, defense or life for the whole run.
- Barrels and chests give a random bonus, usually for the current floor only. Up to eight are added to each floor, besides those the castle already has.

## Guardians

Each guardian carries one gift, shown over its head: **LIFE x2, ATTACK x2, DEFENSE x2** or **ENDLESS MUSOU**.

On every fifth floor the guardians are playable generals, chosen from the full cast and Lu Bu. You never face your own character.

| Floor | Playable generals |
|---|---:|
| 5 | 1 |
| 10 | 2 |
| 15 | 3 |
| 20 | 4 |
| 25 and every fifth floor after | 5 |

They have short scenes when you meet them and when they fall. You cannot lose life during a scene.

## How the tower grows

- **Enemy damage** rises by 0.1 every floor: x1.0 on floor 1, x1.1 on floor 2, x2.0 on floor 11.
- **One enemy bonus** (life, attack or defense) is added on every floor after the first and stays for the run.
- **Events** can appear from floor 2, with a 25% chance.
- **Rest:** on the floor after each group of five (6, 11, 16...) you recover 30% of your maximum life.

## The 20 floors

The tower uses 20 floors taken from the infiltration stages of five castles, with 5, 3, 4, 4 and 4 floors. Each has six different enemy layouts.

- The 20 floors are shuffled at the start of every run and normally do not repeat until all have been used.
- Floors with three or more playable generals (15, 20, 25...) use only two of the castles, to save memory. On those, a floor can repeat early.
- The first floors of your last 12 runs are remembered and avoided when a new run begins.

## Pause screen

Press **Start** during the battle. Next to the map you will find:

| Section | Contents |
|---|---|
| **TOWER FLOOR** | Your current floor |
| **YOUR UPGRADES** (**TEAM UPGRADES** with two players) | Bonuses for the run, bonuses for this floor (marked *here*), your weapon and active specials |
| **ENEMIES** | Their bonuses, the current event, each guardian's gift or *defeated*, and the officers beaten |

Timed specials do not count down while the game is paused.

## The end of a run

Your run ends when you fall or leave the battle. About four seconds later, the **GAME OVER** screen shows your floor, KO count and record, and asks **RETRY?**

- **Yes** goes back to character select and starts a new run from nothing.
- **No** closes the game and returns to the launcher.

- The record is the **highest floor**. On the same floor, the higher KO count wins.
- The record and the last run are kept in `data\purgatory\progress.txt`. The launcher shows the record.
- **A run cannot be saved.** Closing the window or choosing Quit Game from the F1 menu abandons it without updating the record.
