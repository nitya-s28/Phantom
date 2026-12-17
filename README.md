# PHANTOM

A 2D horror-survival game in Python + Pygame. You are trapped in a dark, procedurally
generated maze. Find the **3 access cards** to unlock the exit and escape - while the
**Phantom**, an enemy driven by **A\* heuristic search**, hunts you down.

## Install and run in VS Code

1. Install **Python 3.9 or newer** (https://www.python.org/downloads/) and **VS Code** with the
   **Python** extension (publisher: Microsoft).
2. In VS Code: **File > Open Folder...** and choose the `phantom_game` folder.
3. Open a terminal (**Terminal > New Terminal**) and create a virtual environment:

   | OS | Commands |
   |----|----------|
   | Windows (PowerShell) | `python -m venv .venv` then `.venv\Scripts\Activate.ps1` |
   | macOS / Linux | `python3 -m venv .venv` then `source .venv/bin/activate` |

   (If VS Code asks "use this environment for the workspace?", click **Yes**. If PowerShell blocks
   activation, run `Set-ExecutionPolicy -Scope Process RemoteSigned` first.)
4. Install the dependency:
   ```
   pip install -r requirements.txt
   ```
5. Run the game - either press **F5** (choose *PHANTOM: play*), or in the terminal:
   ```
   python main.py
   ```
   Optional: `python main.py 1234` replays the maze for seed 1234 (handy for demos).

**Troubleshooting:** if `pip` fails on a very new Python version, use Python 3.11 or 3.12. No sound?
The game still runs fine (sound is optional and never crashes the game). Press **M** to toggle mute.

## Controls

| Key | Action |
|-----|--------|
| WASD / Arrow keys | Move |
| ESC | Pause / resume (quit from the start screen) |
| R | New maze (restart) |
| M | Mute / unmute |
| F1 | A* debug view (instant explored tiles + path) |
| F2 | **Animated A* demo** - freezes gameplay, explores tile by tile, then draws the shortest path |
| Q | Back to main menu (from pause / end screens) |
| ENTER | Start / confirm |
| LEFT / RIGHT on menu | Select Easy / Normal / Hard |

## Difficulty selector

Choose a mode on the start screen with **LEFT / RIGHT** before pressing ENTER:

- **Easy:** Phantom is slower and waits 7 seconds before hunting.
- **Normal:** balanced speed and a 4-second head start.
- **Hard:** Phantom is faster and waits only 2.5 seconds.

## How to play

1. Find the three glowing gold **access cards**. The HUD shows a live counter (`CARDS n/3`).
2. Every card you take makes the Phantom **faster** (95 -> 108 -> 122 -> 135 px/s; you move at 150).
3. With all three cards the exit door turns **green**. Reach it to win.
4. If the Phantom touches you, it's game over. Red eyes in the dark, a heartbeat, a flickering torch
   and a red screen edge warn you that it is close.

## The AI (for presentations)

The Phantom uses **A\* search** (`pathfinding.py`, `astar()`), commented step by step:

* `f(n) = g(n) + h(n)` - `g` = steps taken so far, `h` = **Manhattan distance** to the player (the heuristic).
* A priority queue always expands the tile with the lowest `f`, so the search is pulled toward the player
  instead of flooding the whole maze. The heuristic never over-estimates, so the path is **always the shortest**.
* Only walkable neighbour tiles are ever generated, so the path can **never go through a wall**.
* **Continuous re-planning** (`entities.py`, `Phantom.update`): A\* re-runs at every tile centre *and* every
  0.12 s mid-corridor, so the Phantom reacts as you move - it can even turn around inside a corridor.
* **Difficulty scaling:** `Phantom.speed_for(cards)` raises its speed with each card collected.
* Press **F1** in game: blue tiles = tiles A\* examined, orange line = the path chosen.

## Procedural generation

`maze.py` carves a new maze with a randomised depth-first search (a spanning tree, so every floor tile is
connected) and removes a few walls to create loops. `level.py` then places the exit, cards and Phantom using
real path distances and **validates** the level (connected floor, no overlaps, A\* paths exist between the
player and every card, the exit and the Phantom). Invalid levels are discarded and regenerated.

## Project structure

| File | Purpose |
|------|---------|
| `main.py` | Entry point |
| `config.py` | All tunable numbers and colours |
| `maze.py` | Maze grid and procedural generation |
| `pathfinding.py` | **A\* search** (+ BFS used only for level generation/validation) |
| `level.py` | Object placement and level validation |
| `controls.py` | Keyboard input -> movement direction |
| `entities.py` | Player (smooth movement + collision), **Phantom (A\* enemy)**, Card, Exit |
| `game.py` | Game manager: states, update loop, lighting composition |
| `ui.py` | Start screen, HUD, banners, pause / game-over / victory screens |
| `effects.py`, `render.py` | Lighting, fog, vignette, particles, maze textures |
| `audio.py` | Sound effects synthesised in code (no asset files) |
| `test_levels.py`, `test_game.py` | Automated tests |

## Tests

```
python test_levels.py     # 200+ random mazes: solvable, unique, A* optimal, collision, Phantom wall-safe
python test_game.py       # full game flow: menu, pause, pickups, unlock, win, lose, 40 restarts, bot runs
```
Both run headless (no window or sound device needed).

## Tuning

Edit `config.py`: Phantom speed (`PHANTOM_BASE_SPEED`, `PHANTOM_SPEED_PER_CARD`), head start
(`PHANTOM_GRACE`), maze size (`MAZE_W`, `MAZE_H`, odd numbers), darkness (`AMBIENT_DARKNESS`), flashlight size.
