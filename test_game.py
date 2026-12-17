"""End-to-end headless tests of the real Game object.   python test_game.py
Covers: start screen -> play -> pause -> card pickup/unlock -> win, lose, restart loops,
mute, every screen being drawn, and a bot that plays complete runs."""
import math
import os
import random

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame

import game as G
from config import *
from entities import tile_center
from level import validate_level
from pathfinding import astar

g = G.Game()
DT = 1 / 60


def run(frames, draw=True):
    for _ in range(frames):
        g.update(DT)
        if draw:
            g.draw()


def key(k):
    g.on_key(k)


# ---- menu -> play ---------------------------------------------------------------------
assert g.state == "menu"
run(30)
key(pygame.K_m); assert g.audio.muted; key(pygame.K_m); assert not g.audio.muted
key(pygame.K_RETURN)
assert g.state == "playing" and g.player.cards == 0
assert validate_level(g.level) == []
run(60)

# ---- pause / resume ---------------------------------------------------------------------
t0 = g.time
key(pygame.K_ESCAPE); assert g.state == "paused"
run(30); assert g.time == t0, "time advanced while paused"
key(pygame.K_ESCAPE); assert g.state == "playing"

# ---- Phantom asleep, then wakes -------------------------------------------------------------
g.phantom.grace = 0.05
woke = False
for _ in range(10):
    g.update(DT)
    woke |= g.phantom.just_woke
assert woke and g.phantom.awake

# ---- collect cards one by one: counter, feedback, Phantom speed, exit unlock ----------------------
g.phantom.grace = 999                                    # keep it asleep for this part
speeds = []
for i, card in enumerate(g.cards, start=1):
    g.player.x, g.player.y = card.pos
    g.update(DT); g.draw()
    assert g.player.cards == i and card.collected
    assert g.banner is not None and g.floaters, "no pickup feedback"
    speeds.append(g.phantom.speed_for(g.player.cards))
assert speeds == sorted(speeds) and len(set(speeds)) == 3, "Phantom must speed up with each card"
assert g.exit_unlocked
g.player.x, g.player.y = tile_center(g.level.player_start)
g.update(DT)
assert g.state == "playing", "must not win away from the exit"

# ---- exit locked until 3 cards ----------------------------------------------------------------------
g.restart()
g.phantom.grace = 999
g.player.x, g.player.y = g.exit.pos
run(5)
assert g.state == "playing" and g.player_on_exit and not g.exit_unlocked, "exit opened without cards"
pygame.image.save(g.screen, "/tmp/exit_locked.png")

# ---- win ---------------------------------------------------------------------------------------------------
for c in g.cards:
    g.player.x, g.player.y = c.pos; g.update(DT)
g.player.x, g.player.y = g.exit.pos
g.update(DT)
assert g.state == "won" and g.best_time is not None
key(pygame.K_r)
assert g.state == "won", "R pressed instantly after winning must be ignored (accidental-press guard)"
run(60)
pygame.image.save(g.screen, "/tmp/win.png")
key(pygame.K_r); assert g.state == "playing" and g.player.cards == 0

# ---- lose ----------------------------------------------------------------------------------------------------
g.phantom.grace = 0
g.phantom.a = g.phantom.b = g.player.tile
g.phantom.t = 0
g.update(DT)
assert g.state == "lost"
run(60)
pygame.image.save(g.screen, "/tmp/lose.png")
key(pygame.K_q); assert g.state == "menu"
key(pygame.K_RETURN); assert g.state == "playing"

# ---- pause screen + debug view -------------------------------------------------------------------------------
g.phantom.grace = 0
run(40)
key(pygame.K_F1); run(5); pygame.image.save(g.screen, "/tmp/debug.png"); key(pygame.K_F1)
key(pygame.K_ESCAPE); run(2); pygame.image.save(g.screen, "/tmp/pause.png"); key(pygame.K_ESCAPE)

# ---- 40 restarts: every maze new + valid --------------------------------------------------------------------------
seen = set()
for _ in range(40):
    g.restart()
    assert validate_level(g.level) == []
    seen.add(str(g.maze.grid))
    run(3, draw=False)
assert len(seen) == 40, "restart produced a repeated maze"

# ---- bot plays whole runs through the real game loop (collect 3 cards, then exit) -----------------------------------
orig_read = G.read_movement
def play_bot(seed):
    g.new_game(seed); g.state = "playing"
    steer = {"v": (0.0, 0.0)}
    G.read_movement = lambda: steer["v"]
    order = sorted(g.cards, key=lambda c: len(astar(g.maze, g.player.tile, c.tile)))
    goals = [c.tile for c in order]
    frames = 0
    while g.state == "playing" and frames < 60 * 240:
        want = goals[0] if g.player.cards < len(goals) else g.exit.tile
        while goals and g.cards[[c.tile for c in g.cards].index(goals[0])].collected if goals else False:
            goals.pop(0)
            want = goals[0] if goals else g.exit.tile
        path = astar(g.maze, g.player.tile, want if goals else g.exit.tile)
        if len(path) >= 2:
            tx, ty = tile_center(path[1])
            dx, dy = tx - g.player.x, ty - g.player.y
            d = math.hypot(dx, dy) or 1
            steer["v"] = (dx / d, dy / d)
        g.update(DT); frames += 1
    G.read_movement = orig_read
    return g.state, g.time, g.player.cards

results = [play_bot(s) for s in range(1000, 1012)]
wins = sum(1 for r in results if r[0] == "won")
print("  bot runs (state, seconds, cards):", [(s, round(t), c) for s, t, c in results])
print(f"  naive bot (no dodging) won {wins}/12 - bots stay valid whether won or caught")
assert all(r[0] in ("won", "lost") for r in results), "a run never ended"

print("OK: menu, pause, pickups, unlock, win, lose, restart x40, debug view, mute all behave")
