"""Pre-renders the static maze (floor + walls) once per level into a single surface."""
import random

import pygame

from config import TILE


def _shade(color, k):
    return tuple(max(0, min(255, int(c * k))) for c in color)


def render_static_level(maze, seed):
    rng = random.Random(seed)                              # decoration is deterministic per level
    surf = pygame.Surface((maze.w * TILE, maze.h * TILE))
    for y in range(maze.h):
        for x in range(maze.w):
            if maze.is_wall(x, y):
                _draw_wall(surf, maze, x, y, rng)
            else:
                _draw_floor(surf, maze, x, y, rng)
    return surf


def _draw_floor(surf, maze, x, y, rng):
    px, py = x * TILE, y * TILE
    base = _shade((26, 29, 36), rng.uniform(0.85, 1.15))
    pygame.draw.rect(surf, base, (px, py, TILE, TILE))
    pygame.draw.rect(surf, _shade(base, 0.72), (px, py, TILE, TILE), 1)           # slab seams
    if rng.random() < 0.12:                                                       # cracks
        sx, sy = px + rng.randint(4, 26), py + rng.randint(4, 26)
        pygame.draw.lines(surf, _shade(base, 0.55), False,
                          [(sx, sy), (sx + rng.randint(-8, 8), sy + rng.randint(3, 9)),
                           (sx + rng.randint(-10, 10), sy + rng.randint(9, 16))], 1)
    if rng.random() < 0.05:                                                       # old stains
        pygame.draw.ellipse(surf, (44, 16, 20), (px + rng.randint(2, 14), py + rng.randint(2, 14),
                                                 rng.randint(8, 16), rng.randint(6, 12)))
    # soft contact shadows next to walls give the corridors depth
    for i in range(7):
        k = 0.45 + 0.55 * i / 7
        if maze.is_wall(x, y - 1):
            pygame.draw.line(surf, _shade(base, k), (px, py + i), (px + TILE - 1, py + i))
        if maze.is_wall(x - 1, y):
            pygame.draw.line(surf, _shade(base, k), (px + i, py), (px + i, py + TILE - 1))


def _draw_wall(surf, maze, x, y, rng):
    px, py = x * TILE, y * TILE
    base = _shade((50, 57, 75), rng.uniform(0.88, 1.12))
    mortar = _shade(base, 0.62)
    pygame.draw.rect(surf, base, (px, py, TILE, TILE))
    for row in range(2):                                                          # bricks
        ry = py + row * 16
        pygame.draw.line(surf, mortar, (px, ry), (px + TILE, ry))
        off = 8 if row else 0
        for bx in (off, off + 16):
            if bx < TILE:
                pygame.draw.line(surf, mortar, (px + bx, ry), (px + bx, ry + 15))
    if not maze.is_wall(x, y - 1):                                                # lit top edge
        pygame.draw.line(surf, _shade(base, 1.5), (px, py), (px + TILE - 1, py), 2)
    if not maze.is_wall(x - 1, y):
        pygame.draw.line(surf, _shade(base, 1.25), (px, py), (px, py + TILE - 1), 2)
    if not maze.is_wall(x, y + 1):                                                # shaded bottom
        pygame.draw.line(surf, _shade(base, 0.45), (px, py + TILE - 2), (px + TILE - 1, py + TILE - 2), 2)
    if not maze.is_wall(x + 1, y):
        pygame.draw.line(surf, _shade(base, 0.5), (px + TILE - 2, py), (px + TILE - 2, py + TILE - 1), 2)
    if rng.random() < 0.14:                                                       # moss patches
        pygame.draw.rect(surf, (34, 62, 46), (px + rng.randint(0, 20), py + rng.randint(0, 22),
                                              rng.randint(5, 11), rng.randint(3, 7)))
