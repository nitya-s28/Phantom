"""Game objects: Player, Phantom (A* enemy), Card, Exit."""
import math

import pygame

from config import *
from pathfinding import astar


def tile_center(tile):
    return (tile[0] * TILE + TILE / 2, tile[1] * TILE + TILE / 2)


def pixel_to_tile(px, py):
    return (int(px // TILE), int(py // TILE))


# =============================================================================
# PLAYER
# =============================================================================
class Player:
    SIZE = PLAYER_SIZE

    def __init__(self, tile):
        self.x, self.y = tile_center(tile)
        self.vx = self.vy = 0.0
        self.cards = 0
        self.facing = (0.0, 1.0)

    @property
    def tile(self):
        return pixel_to_tile(self.x, self.y)

    @property
    def speed(self):
        return math.hypot(self.vx, self.vy)

    def update(self, dt, maze, direction):
        """`direction` comes from controls.read_movement(). Velocity eases toward the
        target speed (smooth start/stop); walls are resolved one axis at a time so the
        player slides along them instead of sticking."""
        dx, dy = direction
        rate = (PLAYER_ACCEL if (dx or dy) else PLAYER_FRICTION) * dt
        ax, ay = dx * PLAYER_SPEED - self.vx, dy * PLAYER_SPEED - self.vy
        dist = math.hypot(ax, ay)
        if dist > rate and dist > 0:
            ax, ay = ax / dist * rate, ay / dist * rate
        self.vx += ax
        self.vy += ay
        if dx or dy:
            self.facing = (dx, dy)
        hit_x = self._move_axis(self.vx * dt, 0.0, maze)
        hit_y = self._move_axis(0.0, self.vy * dt, maze)
        if hit_x:
            self.vx = 0.0
        if hit_y:
            self.vy = 0.0

    def _move_axis(self, mx, my, maze):
        """Move along one axis, then push the box out of any wall tile it overlaps."""
        self.x += mx
        self.y += my
        h, hit = self.SIZE / 2, False
        for ty in range(int((self.y - h) // TILE), int((self.y + h) // TILE) + 1):
            for tx in range(int((self.x - h) // TILE), int((self.x + h) // TILE) + 1):
                if not maze.is_wall(tx, ty):
                    continue
                wl, wt = tx * TILE, ty * TILE
                if self.x + h > wl and self.x - h < wl + TILE and self.y + h > wt and self.y - h < wt + TILE:
                    if mx > 0: self.x = wl - h
                    elif mx < 0: self.x = wl + TILE + h
                    if my > 0: self.y = wt - h
                    elif my < 0: self.y = wt + TILE + h
                    hit = True
        return hit

    def draw(self, surf, t):
        c = (int(self.x), int(self.y))
        pygame.draw.circle(surf, (20, 30, 45), (c[0] + 2, c[1] + 3), 10)          # shadow
        pygame.draw.circle(surf, PLAYER_COL, c, 9)
        pygame.draw.circle(surf, (230, 245, 255), (c[0] - 3, c[1] - 3), 3)       # highlight
        n = math.hypot(*self.facing) or 1
        fx, fy = self.facing[0] / n, self.facing[1] / n                           # torch direction
        pygame.draw.circle(surf, (255, 240, 170), (int(c[0] + fx * 9), int(c[1] + fy * 9)), 3)


# =============================================================================
# PHANTOM  - the A* hunter
# =============================================================================
class Phantom:
    """Moves along the edge between two adjacent floor tiles (a -> b).
    * Whenever it reaches a tile centre it runs A* from that tile to the player's tile.
    * Every PHANTOM_REPLAN_INTERVAL seconds it ALSO re-plans while mid-corridor, and may
      turn around if the player has doubled back - so it tracks the player continuously.
    * A* only ever returns chains of adjacent floor tiles, so it can't pass through walls.
    * Its speed grows with every access card the player has collected."""
    SIZE = 24

    def __init__(self, tile, difficulty="Normal"):
        self.difficulty = difficulty
        self.speed_multiplier = {"Easy": 0.78, "Normal": 1.0, "Hard": 1.22}.get(difficulty, 1.0)
        self.grace = {"Easy": 7.0, "Normal": PHANTOM_GRACE, "Hard": 2.5}.get(difficulty, PHANTOM_GRACE)
        self.a = self.b = tile          # current edge: a -> b (equal when standing on a tile)
        self.t = 0.0                    # progress along the edge, 0..1
        self.path = []                  # planned tiles, starting at self.b
        self.explored = set()           # tiles A* expanded in the last search (F1 debug view)
        self.just_woke = False
        self.replan_timer = 0.0
        self.anim = 0.0

    # -- position ---------------------------------------------------------------
    @property
    def pos(self):
        ax, ay = tile_center(self.a)
        bx, by = tile_center(self.b)
        return ax + (bx - ax) * self.t, ay + (by - ay) * self.t

    @property
    def x(self):
        return self.pos[0]

    @property
    def y(self):
        return self.pos[1]

    @property
    def tile(self):
        return self.a if self.t < 0.5 else self.b

    @property
    def awake(self):
        return self.grace <= 0

    @staticmethod
    def speed_for(cards):
        """Baseline Normal-mode speed retained for tests and reference values."""
        return PHANTOM_BASE_SPEED * (1 + PHANTOM_SPEED_PER_CARD * cards)

    def current_speed_for(self, cards):
        return self.speed_for(cards) * self.speed_multiplier

    def distance_to(self, player):
        px, py = self.pos
        return math.hypot(px - player.x, py - player.y)

    # -- behaviour --------------------------------------------------------------------
    def update(self, dt, maze, player):
        self.anim += dt
        self.just_woke = False
        if self.grace > 0:
            self.grace -= dt
            self.just_woke = self.grace <= 0        # True for exactly one frame
            return
        goal = player.tile

        self.replan_timer -= dt
        if self.a != self.b and self.replan_timer <= 0:      # continuous re-planning
            self._replan_mid_edge(maze, goal)
            self.replan_timer = PHANTOM_REPLAN_INTERVAL

        budget = self.current_speed_for(player.cards) * dt / TILE     # distance to travel, in tiles
        while budget > 1e-9:
            if self.a == self.b:                              # standing on a tile: plan
                self._plan_from_tile(maze, goal)
                if self.a == self.b:                          # already there / no route
                    break
            step = min(budget, 1.0 - self.t)
            self.t += step
            budget -= step
            if self.t >= 1.0 - 1e-9:                          # arrived at next tile
                self.a, self.t = self.b, 0.0

    def _plan_from_tile(self, maze, goal):
        explored = set()
        path = astar(maze, self.a, goal, explored)            # <- A* search
        self.explored = explored
        self.path = path[1:]
        if len(path) >= 2 and not maze.is_wall(*path[1]):
            self.b, self.t = path[1], 0.0

    def _replan_mid_edge(self, maze, goal):
        """Compare 'continue to b then follow A*' with 'turn back to a then follow A*'."""
        ex_f, ex_b = set(), set()
        fwd = astar(maze, self.b, goal, ex_f)
        back = astar(maze, self.a, goal, ex_b)
        cost_f = (1.0 - self.t) + len(fwd) - 1 if fwd else float("inf")
        cost_b = self.t + len(back) - 1 if back else float("inf")
        if cost_b < cost_f:                                   # turn around mid-corridor
            self.a, self.b, self.t = self.b, self.a, 1.0 - self.t
            self.path, self.explored = back, ex_b
        else:
            self.path, self.explored = fwd, ex_f

    # -- drawing ----------------------------------------------------------------------
    def draw(self, surf):
        x, y = self.pos
        body = pygame.Surface((44, 48), pygame.SRCALPHA)
        wob = [math.sin(self.anim * 7 + i * 1.7) * 3 for i in range(5)]
        pts = [(10, 20), (34, 20), (34, 38 + wob[0]), (28, 33 + wob[1]), (22, 40 + wob[2]),
               (16, 33 + wob[3]), (10, 38 + wob[4])]
        pygame.draw.circle(body, (62, 10, 28, 235), (22, 19), 13)
        pygame.draw.polygon(body, (62, 10, 28, 235), pts)
        pygame.draw.circle(body, (150, 20, 45, 255), (22, 19), 13, 2)
        eye = (255, 70, 70) if self.awake else (110, 25, 25)
        for ex in (16, 28):
            pygame.draw.ellipse(body, eye, (ex - 3, 15, 6, 8))
            pygame.draw.circle(body, (255, 235, 235), (ex, 18), 1)
        surf.blit(body, (x - 22, y - 26 + math.sin(self.anim * 3) * 2))


# =============================================================================
# CARDS & EXIT
# =============================================================================
class Card:
    def __init__(self, tile):
        self.tile = tile
        self.collected = False
        self.pos = tile_center(tile)

    def draw(self, surf, t):
        if self.collected:
            return
        cx, cy = self.pos
        cy += math.sin(t * 3 + cx) * 1.5
        r = pygame.Rect(0, 0, 16, 20)
        r.center = (cx, cy)
        pygame.draw.rect(surf, CARD_COL, r, border_radius=3)
        pygame.draw.rect(surf, (130, 90, 10), r, 1, border_radius=3)
        pygame.draw.rect(surf, (90, 60, 10), (r.left + 3, r.top + 3, 6, 5))       # chip
        pygame.draw.line(surf, (130, 90, 10), (r.left + 3, r.bottom - 5), (r.right - 3, r.bottom - 5), 2)


class Exit:
    def __init__(self, tile):
        self.tile = tile
        self.pos = tile_center(tile)

    def draw(self, surf, unlocked, t):
        r = pygame.Rect(self.tile[0] * TILE + 2, self.tile[1] * TILE + 2, TILE - 4, TILE - 4)
        pygame.draw.rect(surf, (18, 18, 26), r, border_radius=4)
        inner = r.inflate(-8, -8)
        if unlocked:
            pulse = 0.75 + 0.25 * math.sin(t * 5)
            pygame.draw.rect(surf, tuple(int(c * pulse) for c in EXIT_OPEN), inner, border_radius=3)
            for i in range(3):                                                    # light rays
                lx = inner.left + 3 + i * 6 + int((t * 12) % 4)
                pygame.draw.line(surf, (200, 255, 220), (lx, inner.top + 2), (lx, inner.bottom - 2), 1)
        else:
            pygame.draw.rect(surf, (90, 20, 24), inner, border_radius=3)
            cx, cy = r.center                                                     # padlock
            pygame.draw.arc(surf, (200, 190, 190), (cx - 4, cy - 8, 8, 9), 0, math.pi, 2)
            pygame.draw.rect(surf, (200, 170, 70), (cx - 5, cy - 1, 10, 8), border_radius=1)
        pygame.draw.rect(surf, (110, 112, 130), r, 2, border_radius=4)
