# 👻 PHANTOM
### A 2D Horror-Survival Game Powered by A* Heuristic Search

PHANTOM is a 2D horror-survival game developed using **Python and Pygame**, where players must escape a randomly generated dark maze while being hunted by an AI-controlled enemy.

The objective is simple: collect three hidden access cards, unlock the exit, and escape before the Phantom catches you.

What makes PHANTOM different is its enemy AI. The Phantom uses the **A* (A-Star) heuristic search algorithm** to continuously calculate the shortest available route to the player's current position, navigating around walls and adapting to the player's movements.

Every playthrough generates a new, solvable maze, making each escape attempt different.

---

## 🎮 Game Features

- **Procedural Maze Generation:** A new randomized maze is generated every time you start or restart.
- **A*-Powered Enemy AI:** The Phantom uses heuristic search to find the shortest path to the player.
- **Dynamic Difficulty:** Choose between Easy, Normal, and Hard modes.
- **Animated A* Visualization:** Watch the algorithm explore the maze tile by tile using the F2 teaching mode.
- **Instant Debug View:** Visualize explored tiles and the selected path using F1.
- **Progressive Enemy Speed:** The Phantom becomes faster as you collect access cards.
- **Horror Atmosphere:** Flashlight effects, darkness, fog, glowing objectives, heartbeat sounds, and ambient audio.
- **Game State Management:** Start, pause, restart, victory, and game-over screens.
- **Automated Testing:** Maze generation, pathfinding, collision detection, and gameplay flow are tested.

---

## 🧠 How the AI Works

The Phantom uses the A* heuristic search algorithm to find the shortest path from its current position to the player's position.

Its evaluation function is:

\[
f(n) = g(n) + h(n)
\]

Where:

- **g(n):** Actual cost of reaching the current tile from the starting tile.
- **h(n):** Estimated remaining distance to the player, calculated using Manhattan distance.
- **f(n):** Estimated total cost of the path through that tile.

A* prioritizes tiles with the lowest f(n), balancing the distance already travelled with the estimated distance remaining.

The algorithm guarantees a shortest path in the game's four-direction grid, and the Phantom cannot travel through walls.

### A* Demonstration

- **F1:** Instantly displays the explored tiles and chosen path.
- **F2:** Freezes gameplay and animates the A* search step by step.
  - Blue: Explored tiles
  - Gold: Frontier tiles awaiting exploration
  - Green: Final shortest path

---

## ⚙️ Technologies Used

- Python 3.9+
- Pygame
- A* Heuristic Search
- Manhattan Distance Heuristic
- Procedural Maze Generation
- Breadth-First Search (for level generation and validation)
- Python `heapq` priority queue

---

## 🚀 Installation and Setup

### Prerequisites

- Python 3.9 or newer
- Visual Studio Code (recommended)
- Git (optional)

### Step 1: Clone the Repository

```bash
git clone <YOUR_GITHUB_REPOSITORY_URL>
```

Alternatively, download the repository as a ZIP file and extract it.

### Step 2: Open the Project

Open VS Code and select:

`File → Open Folder → phantom_game`

### Step 3: Create a Virtual Environment

**Windows (PowerShell):**

```bash
python -m venv .venv
.venv\Scripts\Activate.ps1
```

**macOS / Linux:**

```bash
python3 -m venv .venv
source .venv/bin/activate
```

### Step 4: Install Dependencies

```bash
pip install -r requirements.txt
```

### Step 5: Launch the Game

```bash
python main.py
```

You can also press **F5** in VS Code and select the PHANTOM launch configuration.

To generate a reproducible maze using a specific seed:

```bash
python main.py 1234
```

---

## 🕹️ How to Play

### Objective

1. Navigate through the dark maze.
2. Locate and collect all three glowing gold access cards.
3. Avoid the Phantom as it hunts you down.
4. Once all three cards are collected, the exit turns green.
5. Reach the exit to win!

**Watch out:** The Phantom becomes faster with every card collected. If it touches you, the game ends.

### Controls

| Key | Action |
|---|---|
| W / A / S / D | Move |
| Arrow Keys | Move |
| ENTER | Start / Confirm |
| LEFT / RIGHT | Select difficulty on the main menu |
| ESC | Pause / Resume |
| R | Restart with a new maze |
| M | Mute / Unmute |
| F1 | Instant A* debug visualization |
| F2 | Animated A* demonstration |
| Q | Return to main menu from pause or end screens |

### Difficulty Modes

| Mode | Phantom Speed | Head Start |
|---|---:|---:|
| Easy | 0.78× | 7 seconds |
| Normal | 1.00× | 4 seconds |
| Hard | 1.22× | 2.5 seconds |

All difficulty modes use the same A* algorithm. Only the Phantom's speed and initial grace period change.

---

## 📁 Project Structure

| File | Description |
|---|---|
| `main.py` | Game entry point |
| `config.py` | Game settings and constants |
| `maze.py` | Procedural maze generation |
| `pathfinding.py` | A* search implementation |
| `level.py` | Objective placement and level validation |
| `controls.py` | Keyboard input handling |
| `entities.py` | Player, Phantom, cards, and exit |
| `game.py` | Main game loop and state management |
| `ui.py` | Menus, HUD, and game screens |
| `effects.py` | Lighting, fog, and visual effects |
| `render.py` | Maze and game rendering |
| `audio.py` | Synthesized sound effects |
| `test_levels.py` | Maze and pathfinding tests |
| `test_game.py` | Gameplay and state tests |

---

## 🧪 Testing

PHANTOM includes automated tests to verify the reliability of its gameplay and AI.

Key results from the project report:

- 300 randomly generated mazes tested, all valid and unique.
- A* returned shortest paths matching breadth-first search distances.
- 20,000 random movement inputs tested without wall clipping.
- 40 consecutive restarts completed successfully.
- Phantom successfully navigated around walls and adapted to player movement.

Run the tests using:

```bash
python test_levels.py
python test_game.py
```

Both test scripts can run without opening the game window or requiring an audio device.

---

## 🔮 Future Enhancements

- Additional enemy behaviours such as patrolling and hearing-based detection.
- Multiple floors and increasingly complex mazes.
- Flashlight battery management and additional pickups.
- Persistent high-score system.
- Additional environmental challenges.

---

## 👥 Project

**PHANTOM — A 2D Horror-Survival Game Driven by A* Search**

Developed using Python and Pygame as an Artificial Intelligence project demonstrating heuristic search, procedural generation, and intelligent pathfinding in an interactive game environment.
