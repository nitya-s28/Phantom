"""
Pathfinding for PHANTOM.

  astar()          - the Phantom's brain (A* heuristic search)
  bfs_distances()  - plain flood fill, used ONLY by level generation/validation

---------------------------------------------------------------------------
HOW A* WORKS (presentation notes)
---------------------------------------------------------------------------
A* explores the maze starting from the Phantom's tile. It keeps an "open list"
(a priority queue) of tiles still to explore and always expands the tile with the
LOWEST estimated total cost:

        f(n) = g(n) + h(n)

  g(n) = real cost so far: number of steps from the start to tile n
  h(n) = HEURISTIC: an estimate of the remaining cost from n to the goal.
         We use the Manhattan distance |dx| + |dy|, i.e. "how many steps would it
         take if there were no walls?".

Because h never over-estimates the true remaining distance (admissible) and is
consistent on a 4-way grid, A* is guaranteed to return a SHORTEST path - but the
heuristic pulls the search straight toward the player, so it looks at far fewer
tiles than a blind search (BFS/Dijkstra). Walls are never expanded, so the path can
never go through one.
Press F1 in the game to see the explored tiles and the resulting path.
"""
import heapq
import itertools
from collections import deque


def manhattan(a, b):
    """The heuristic h(n): straight-line grid distance ignoring walls."""
    return abs(a[0] - b[0]) + abs(a[1] - b[1])


def astar(maze, start, goal, explored=None):
    """Return the shortest list of tiles [start, ..., goal], or [] if there is none.
    If `explored` (a set) is supplied it is filled with every tile A* expanded
    (used by the F1 debug view)."""
    if maze.is_wall(*start) or maze.is_wall(*goal):
        return []
    if start == goal:
        return [start]

    tie = itertools.count()                       # keeps heap ordering stable on equal f
    # open list entries: (f score, tie-breaker, tile). f(start) = 0 + h(start)
    open_heap = [(manhattan(start, goal), next(tie), start)]
    came_from = {}                                # tile -> tile we reached it from
    g_score = {start: 0}                          # best known cost to reach each tile
    closed = set()                                # tiles already expanded
    path = []

    while open_heap:
        _, _, current = heapq.heappop(open_heap)  # tile with the lowest f = g + h
        if current in closed:
            continue
        if current == goal:                       # reached the player: rebuild the path
            path = [current]
            while current in came_from:
                current = came_from[current]
                path.append(current)
            path.reverse()
            break
        closed.add(current)

        for nb in maze.neighbors(current):        # only walkable tiles are ever generated
            g = g_score[current] + 1              # every step costs 1
            if g < g_score.get(nb, float("inf")):  # found a cheaper way to nb
                came_from[nb] = current
                g_score[nb] = g
                f = g + manhattan(nb, goal)       # <-- the heuristic is used here
                heapq.heappush(open_heap, (f, next(tie), nb))

    if explored is not None:
        explored.update(closed)
    return path



def astar_steps(maze, start, goal):
    """Yield (expanded, frontier, path) snapshots as A* searches tile by tile.

    Used by the educational demo mode. The regular game still calls astar().
    """
    if maze.is_wall(*start) or maze.is_wall(*goal):
        yield set(), set(), []
        return
    if start == goal:
        yield {start}, set(), [start]
        return
    tie = itertools.count()
    open_heap = [(manhattan(start, goal), next(tie), start)]
    came_from, g_score, closed = {}, {start: 0}, set()
    while open_heap:
        _, _, current = heapq.heappop(open_heap)
        if current in closed:
            continue
        closed.add(current)
        if current == goal:
            path = [current]
            while current in came_from:
                current = came_from[current]
                path.append(current)
            path.reverse()
            frontier = {item[2] for item in open_heap if item[2] not in closed}
            yield set(closed), frontier, path
            return
        for nb in maze.neighbors(current):
            g = g_score[current] + 1
            if g < g_score.get(nb, float("inf")):
                came_from[nb] = current
                g_score[nb] = g
                heapq.heappush(open_heap, (g + manhattan(nb, goal), next(tie), nb))
        frontier = {item[2] for item in open_heap if item[2] not in closed}
        yield set(closed), frontier, []
    yield set(closed), set(), []


def bfs_distances(maze, start):
    """Map of {tile: steps from start} for every tile reachable from start."""
    dist = {start: 0}
    queue = deque([start])
    while queue:
        cur = queue.popleft()
        for nb in maze.neighbors(cur):
            if nb not in dist:
                dist[nb] = dist[cur] + 1
                queue.append(nb)
    return dist
