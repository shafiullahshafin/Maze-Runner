"""Arena layouts: the open Classic arena and procedurally generated mazes.

Maze layouts are built in one quadrant and mirrored to the other three, which
gives every level a hand-designed, symmetric feel. Wall pieces are kept at
least two cells apart so every corridor is wide enough to turn around in, and
a two-cell cross through the centre is always left open for spawning.
"""

import random

from src.constants import COLS, ROWS

SPAWN = (COLS // 2 - 1, ROWS // 2)

# Quadrant region in which wall pieces may be placed (top-left quadrant).
_MIN_C, _MAX_C = 3, COLS // 2 - 2
_MIN_R, _MAX_R = 3, ROWS // 2 - 2


class Level:
    def __init__(self, number, walls, spawn, wrap, portals=()):
        self.number = number
        self.walls = frozenset(walls)
        self.spawn = spawn
        self.wrap = wrap
        self.portals = list(portals)
        self.portal_map = {}
        for a, b in self.portals:
            self.portal_map[a] = b
            self.portal_map[b] = a


def open_level():
    return Level(0, (), SPAWN, wrap=True)


def _border():
    cells = set()
    for c in range(COLS):
        cells.add((c, 0))
        cells.add((c, ROWS - 1))
    for r in range(ROWS):
        cells.add((0, r))
        cells.add((COLS - 1, r))
    return cells


def _mirror(cell):
    c, r = cell
    mc, mr = COLS - 1 - c, ROWS - 1 - r
    return {(c, r), (mc, r), (c, mr), (mc, mr)}


def _in_region(cell):
    c, r = cell
    return _MIN_C <= c <= _MAX_C and _MIN_R <= r <= _MAX_R


def _make_piece(rng, number):
    horizontal = rng.random() < 0.5
    length = rng.randint(3, 5 + min(number, 4))
    c = rng.randint(_MIN_C, _MAX_C)
    r = rng.randint(_MIN_R, _MAX_R)
    cells = [(c + i, r) if horizontal else (c, r + i) for i in range(length)]
    if number >= 2 and rng.random() < 0.4:  # L-shaped piece
        ex, ey = cells[-1]
        sign = rng.choice((-1, 1))
        for i in range(1, rng.randint(2, 4) + 1):
            cells.append((ex, ey + sign * i) if horizontal else (ex + sign * i, ey))
    return cells


def maze_level(number, seed=None):
    rng = random.Random(seed if seed is not None else number * 7919)
    target = min(2 + number, 7)
    quad = set()
    placed = attempts = 0
    while placed < target and attempts < 500:
        attempts += 1
        piece = _make_piece(rng, number)
        if not all(_in_region(p) for p in piece):
            continue
        if any(abs(x - qx) <= 2 and abs(y - qy) <= 2 for x, y in piece for qx, qy in quad):
            continue
        quad.update(piece)
        placed += 1

    walls = _border()
    for cell in quad:
        walls |= _mirror(cell)

    portals = []
    if number >= 3:
        def clear(c, r):
            return all((c + dx, r + dy) not in walls for dx in (-1, 0, 1) for dy in (-1, 0, 1))

        candidates = [(c, r) for c in range(_MIN_C, _MAX_C + 1) for r in range(_MIN_R, _MAX_R + 1)
                      if clear(c, r)]
        rng.shuffle(candidates)
        pairs = 1 if number < 6 else 2
        used = []
        for c, r in candidates:
            if len(portals) >= pairs:
                break
            if any(abs(c - uc) + abs(r - ur) < 6 for uc, ur in used):
                continue
            if len(portals) == 0:  # top-left <-> bottom-right
                portals.append(((c, r), (COLS - 1 - c, ROWS - 1 - r)))
            else:                  # top-right <-> bottom-left
                portals.append(((COLS - 1 - c, r), (c, ROWS - 1 - r)))
            used.append((c, r))

    return Level(number, walls, SPAWN, wrap=False, portals=portals)
