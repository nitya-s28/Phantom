"""Level generation: maze + placement of player, cards, exit, Phantom, with validation.
A level is only ever returned to the game if validate_level() finds no errors."""
import random
from dataclasses import dataclass, field

from config import (MAZE_W, MAZE_H, CARDS_REQUIRED, CARD_MIN_START_DIST, CARD_SPACING,
                    CARD_MIN_PHANTOM_DIST,
                    PHANTOM_MIN_START_DIST, MAX_GENERATION_ATTEMPTS)
from maze import Maze
from pathfinding import astar, bfs_distances


@dataclass
class Level:
    maze: Maze
    player_start: tuple
    exit_tile: tuple
    phantom_start: tuple
    card_tiles: list = field(default_factory=list)
    seed: int = 0


def _place_objects(maze, rng):
    """Choose positions using true path distance from the player's start.
    Returns (start, exit, phantom, cards) or None if the maze can't host them."""
    start = (1, 1)
    dist = bfs_distances(maze, start)

    exit_tile = max(dist, key=lambda t: dist[t])             # farthest tile = exit

    phantom_pool = [t for t in dist if dist[t] >= PHANTOM_MIN_START_DIST and t != exit_tile]
    if not phantom_pool:
        return None
    phantom = rng.choice(phantom_pool)

    taken = {start, exit_tile, phantom}
    from_phantom = bfs_distances(maze, phantom)              # keep cards away from its lair
    pool = [t for t in dist if dist[t] >= CARD_MIN_START_DIST and t not in taken
            and from_phantom[t] >= CARD_MIN_PHANTOM_DIST]
    for spacing in range(CARD_SPACING, -1, -3):               # relax spacing if needed
        rng.shuffle(pool)
        cards = []
        for t in pool:
            if all(abs(t[0] - c[0]) + abs(t[1] - c[1]) >= spacing for c in cards):
                cards.append(t)
                if len(cards) == CARDS_REQUIRED:
                    return start, exit_tile, phantom, cards
    return None


def validate_level(level):
    """Return a list of problems (empty list == level is valid)."""
    errors, maze = [], level.maze
    start = level.player_start

    floors = set(maze.floor_tiles())
    reach = bfs_distances(maze, start)
    if set(reach) != floors:
        errors.append("maze has disconnected floor tiles")

    targets = {"exit": level.exit_tile, "phantom": level.phantom_start}
    targets.update({f"card{i}": c for i, c in enumerate(level.card_tiles)})

    if len(level.card_tiles) != CARDS_REQUIRED or len(set(level.card_tiles)) != CARDS_REQUIRED:
        errors.append("wrong number of (distinct) cards")
    if len(set(targets.values()) | {start}) != len(targets) + 1:
        errors.append("objects overlap")

    for name, tile in targets.items():
        if maze.is_wall(*tile):
            errors.append(f"{name} is inside a wall")
            continue
        for a, b in ((start, tile), (tile, start)):           # both directions
            path = astar(maze, a, b)
            if not path or path[0] != a or path[-1] != b:
                errors.append(f"no A* path between {a} and {name} {b}")
                break
            if any(maze.is_wall(*t) for t in path):
                errors.append(f"A* path to {name} crosses a wall")
                break
    # the Phantom must be able to reach the exit area too (it is the same connected maze)
    if not astar(maze, level.phantom_start, level.exit_tile):
        errors.append("phantom cannot reach exit")
    return errors


def generate_level(seed=None):
    """Generate a fresh random, guaranteed-solvable level."""
    base = random.SystemRandom().randrange(2**32) if seed is None else seed
    for attempt in range(MAX_GENERATION_ATTEMPTS):
        level_seed = base + attempt
        rng = random.Random(level_seed)
        maze = Maze(MAZE_W, MAZE_H, rng)
        placed = _place_objects(maze, rng)
        if placed is None:
            continue
        start, exit_tile, phantom, cards = placed
        level = Level(maze, start, exit_tile, phantom, cards, level_seed)
        if not validate_level(level):
            return level
    raise RuntimeError("could not generate a valid level")
