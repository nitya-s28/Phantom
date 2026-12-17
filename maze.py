"""Maze grid + procedural carving. 0 = floor, 1 = wall."""
import random

from config import EXTRA_OPENINGS

DIRS = ((1, 0), (-1, 0), (0, 1), (0, -1))


class Maze:
    def __init__(self, width, height, rng=None):
        assert width % 2 == 1 and height % 2 == 1, "maze dimensions must be odd"
        self.w, self.h = width, height
        self.rng = rng or random.Random()
        self.grid = [[1] * width for _ in range(height)]
        self._carve()
        self._add_loops(EXTRA_OPENINGS)

    # -- generation ------------------------------------------------------------
    def _carve(self):
        """Randomised depth-first search (iterative recursive backtracker).
        Visits every odd-coordinate cell, so the result is a spanning tree:
        every floor tile is connected to every other one."""
        self.grid[1][1] = 0
        stack = [(1, 1)]
        while stack:
            x, y = stack[-1]
            options = [(x + dx * 2, y + dy * 2, dx, dy) for dx, dy in DIRS
                       if 0 < x + dx * 2 < self.w - 1 and 0 < y + dy * 2 < self.h - 1
                       and self.grid[y + dy * 2][x + dx * 2] == 1]
            if options:
                nx, ny, dx, dy = self.rng.choice(options)
                self.grid[y + dy][x + dx] = 0      # knock out the wall between
                self.grid[ny][nx] = 0
                stack.append((nx, ny))
            else:
                stack.pop()

    def _add_loops(self, count):
        """Remove walls that separate two corridors -> loops (never disconnects anything)."""
        tries = 0
        while count > 0 and tries < 2000:
            tries += 1
            x = self.rng.randrange(1, self.w - 1)
            y = self.rng.randrange(1, self.h - 1)
            if self.grid[y][x] == 1:
                horiz = self.grid[y][x - 1] == 0 and self.grid[y][x + 1] == 0
                vert = self.grid[y - 1][x] == 0 and self.grid[y + 1][x] == 0
                if horiz != vert:
                    self.grid[y][x] = 0
                    count -= 1

    # -- queries -----------------------------------------------------------------
    def is_wall(self, tx, ty):
        if not (0 <= tx < self.w and 0 <= ty < self.h):
            return True
        return self.grid[ty][tx] == 1

    def floor_tiles(self):
        return [(x, y) for y in range(self.h) for x in range(self.w) if self.grid[y][x] == 0]

    def neighbors(self, tile):
        """4-connected walkable neighbours (the ONLY moves pathfinding may use)."""
        x, y = tile
        for dx, dy in DIRS:
            if not self.is_wall(x + dx, y + dy):
                yield (x + dx, y + dy)

    def line_of_sight(self, a, b):
        """True if a straight line between tile a and tile b crosses no wall
        (used only for atmosphere: the Phantom's glowing eyes need a clear view)."""
        (x0, y0), (x1, y1) = a, b
        steps = max(abs(x1 - x0), abs(y1 - y0)) * 3 or 1
        for i in range(steps + 1):
            f = i / steps
            if self.is_wall(int(x0 + 0.5 + (x1 - x0) * f), int(y0 + 0.5 + (y1 - y0) * f)):
                return False
        return True
