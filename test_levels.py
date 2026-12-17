"""Level / pathfinding / collision tests.   python test_levels.py [num_levels]

For many random mazes this checks:
  * every maze is different and passes validate_level() (solvable, reachable objectives)
  * A* returns shortest paths (same length as BFS) and never steps through a wall
  * A* edge cases (goal in wall, same tile, unreachable goal)
  * a physically simulated player (real collision code) can walk to every card and the exit
  * the Phantom never leaves the floor while chasing a player who keeps teleporting,
    and can turn around mid-corridor
  * player collision never ends up inside a wall under random input
"""
import math
import os
import random
import sys

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

from config import *
from entities import Phantom, Player, tile_center
from level import generate_level, validate_level
from maze import Maze
from pathfinding import astar, bfs_distances, manhattan

N = int(sys.argv[1]) if len(sys.argv) > 1 else 200
rng = random.Random(1)


def in_wall(p, maze, eps=1e-6):
    h = p.SIZE / 2
    for ty in range(int((p.y - h) // TILE), int((p.y + h) // TILE) + 1):
        for tx in range(int((p.x - h) // TILE), int((p.x + h) // TILE) + 1):
            if maze.is_wall(tx, ty):
                wl, wt = tx * TILE, ty * TILE
                if p.x + h > wl + eps and p.x - h < wl + TILE - eps and p.y + h > wt + eps and p.y - h < wt + TILE - eps:
                    return True
    return False


def walk(player, maze, target_tile, max_seconds=60):
    """Drive the real Player.update toward a tile along an A* route. True on arrival."""
    dt, t = 1 / 60, 0.0
    path = astar(maze, player.tile, target_tile)
    assert path, "no route"
    i = 1
    while i < len(path) and t < max_seconds:
        tx, ty = tile_center(path[i])
        dx, dy = tx - player.x, ty - player.y
        d = math.hypot(dx, dy)
        if d < 5:
            i += 1
            continue
        player.update(dt, maze, (dx / d, dy / d))
        assert not in_wall(player, maze), "player inside a wall"
        t += dt
    return i >= len(path), t


# ---- 1. A* edge cases ----------------------------------------------------------
m = Maze(MAZE_W, MAZE_H, random.Random(5))
floors = m.floor_tiles()
assert astar(m, floors[0], floors[0]) == [floors[0]]
assert astar(m, floors[0], (0, 0)) == [] and astar(m, (0, 0), floors[0]) == []
walled = Maze(MAZE_W, MAZE_H, random.Random(5))
for y in range(walled.h):                       # split the maze in two: goal unreachable
    walled.grid[y][15] = 1
a, b = (1, 1), (29, 19)
assert not walled.is_wall(*a) and not walled.is_wall(*b)
assert astar(walled, a, b) == [], "A* must report unreachable goals"

# ---- 2. many random levels ---------------------------------------------------------
signatures = set()
for i in range(N):
    lvl = generate_level()                       # unseeded = what the game does
    maze = lvl.maze
    signatures.add(str(maze.grid))
    assert validate_level(lvl) == [], validate_level(lvl)

    dist = bfs_distances(maze, lvl.player_start)
    targets = [lvl.exit_tile, lvl.phantom_start] + lvl.card_tiles
    for t in targets:
        path = astar(maze, lvl.player_start, t)
        assert len(path) - 1 == dist[t], "A* path is not shortest"
        assert all(not maze.is_wall(*p) for p in path)
        assert all(manhattan(path[k], path[k + 1]) == 1 for k in range(len(path) - 1)), "non-adjacent step"

    if i < 40:                                   # physical walk (slower) on a subset
        pl = Player(lvl.player_start)
        order = sorted(lvl.card_tiles, key=lambda c: dist[c]) + [lvl.exit_tile]
        for tile in order:
            ok, secs = walk(pl, maze, tile)
            assert ok, f"player could not physically reach {tile} (level {i})"

    # Phantom chase test
    fl = maze.floor_tiles()
    ph, pl = Phantom(lvl.phantom_start), Player(lvl.player_start)
    ph.grace = 0
    for step in range(900):
        if step % 120 == 0:
            pl.x, pl.y = tile_center(rng.choice(fl))
            pl.cards = rng.randint(0, 3)
        ph.update(1 / 60, maze, pl)
        assert not maze.is_wall(*ph.a) and not maze.is_wall(*ph.b), "Phantom on a wall tile"
        assert manhattan(ph.a, ph.b) <= 1
        px, py = ph.pos
        assert not maze.is_wall(int(px // TILE), int(py // TILE)), "Phantom position inside wall"
assert len(signatures) == N, "mazes repeated!"

# ---- 3. Phantom catches a stationary player & speeds up with cards ----------------------
lvl = generate_level(seed=123)
for cards in range(4):
    pl, ph = Player(lvl.player_start), Phantom(lvl.phantom_start)
    pl.cards, ph.grace, t = cards, 0, 0.0
    while ph.distance_to(pl) >= CATCH_DISTANCE and t < 120:
        ph.update(1 / 60, lvl.maze, pl)
        t += 1 / 60
    assert ph.distance_to(pl) < CATCH_DISTANCE, "Phantom never reached a still player"
    print(f"  cards={cards}: speed {Phantom.speed_for(cards):5.1f}px/s -> caught player after {t:5.1f}s")
assert Phantom.speed_for(3) > Phantom.speed_for(0) and Phantom.speed_for(3) < PLAYER_SPEED

# ---- 4. Phantom turns around mid-corridor when the player doubles back ---------------------
lvl = generate_level(seed=7)
maze = lvl.maze
ph = Phantom(lvl.phantom_start); ph.grace = 0
pl = Player(lvl.player_start)
for _ in range(30):
    ph.update(1 / 60, maze, pl)
turned = False
for target in rng.sample(maze.floor_tiles(), 40):         # jump the player around; watch for reversals
    pl.x, pl.y = tile_center(target)
    before = (ph.a, ph.b)
    for _ in range(12):
        ph.update(1 / 60, maze, pl)
        if ph.a == before[1] and ph.b == before[0]:
            turned = True
assert turned, "Phantom never reversed mid-edge"

# ---- 5. collision under random input ---------------------------------------------------------
lvl = generate_level(seed=99)
pl = Player(lvl.player_start)
for step in range(20000):
    if step % 20 == 0:
        d = rng.choice([(1, 0), (-1, 0), (0, 1), (0, -1), (0.7, 0.7), (-0.7, 0.7), (0, 0)])
    pl.update(rng.choice([1 / 60, 1 / 30, 0.05]), lvl.maze, d)
    assert not in_wall(pl, lvl.maze), "collision failure"

print(f"OK: {N} unique solvable mazes | A* optimal | player walks to every objective | "
      f"Phantom wall-safe, turns mid-corridor, speeds up | collision solid")
