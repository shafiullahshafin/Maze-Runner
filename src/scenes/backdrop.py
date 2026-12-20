"""Animated menu background: a self-driving snake roaming a dimmed arena."""

import random

from src.constants import CELL, SCREEN_HEIGHT, SCREEN_WIDTH
from src.render import draw_item, draw_snake, snake_points
from src.session import Snake
from src.ui import checker, overlay, vertical_gradient, vignette

COLS = SCREEN_WIDTH // CELL
ROWS = SCREEN_HEIGHT // CELL + 1
DIRS = [(1, 0), (-1, 0), (0, 1), (0, -1)]
MAX_LEN = 36


class Backdrop:
    def __init__(self, app):
        self.app = app
        self.t = 0.0
        self.acc = 0.0
        self.interval = 1 / 11
        self._reset()

    def _reset(self):
        self.snake = Snake((COLS // 4, ROWS // 2), 6)
        self.snake.direction = (1, 0)
        self.pellet = self._new_pellet()
        self.pellet_age = 0.0

    def _new_pellet(self):
        while True:
            p = (random.randrange(2, COLS - 2), random.randrange(2, ROWS - 2))
            if p not in self.snake.body:
                return p

    def _dist(self, a, b):
        dx = abs(a[0] - b[0])
        dy = abs(a[1] - b[1])
        return min(dx, COLS - dx) + min(dy, ROWS - dy)

    def _step(self):
        s = self.snake
        hx, hy = s.head
        blocked = set(s.body[:-1])
        options = []
        for d in DIRS:
            if d == (-s.direction[0], -s.direction[1]):
                continue
            n = ((hx + d[0]) % COLS, (hy + d[1]) % ROWS)
            if n not in blocked:
                options.append((self._dist(n, self.pellet) + random.random() * 1.5, d, n))
        if not options:
            self._reset()
            return
        options.sort()
        _, d, n = options[0] if random.random() > 0.08 else random.choice(options)
        s.direction = d
        s.prev_body = list(s.body)
        s.body.insert(0, n)
        if s.grow_pending > 0:
            s.grow_pending -= 1
        else:
            s.body.pop()
        if n == self.pellet:
            if len(s.body) < MAX_LEN:
                s.grow_pending += 2
            self.pellet = self._new_pellet()
            self.pellet_age = 0.0

    def update(self, dt):
        self.t += dt
        self.pellet_age += dt
        self.acc += dt
        while self.acc >= self.interval:
            self.acc -= self.interval
            self._step()

    def draw(self, surf, dim=185):
        th = self.app.theme
        size = (SCREEN_WIDTH, SCREEN_HEIGHT)
        surf.blit(vertical_gradient(size, th.bg_top, th.bg_bottom), (0, 0))
        if self.app.store.settings.get("grid", True):
            surf.blit(checker(size, CELL, th.grid_alpha, th.grid), (0, 0))
        px, py = self.pellet
        draw_item(surf, "apple", ((px + 0.5) * CELL, (py + 0.5) * CELL), th, self.t, self.pellet_age)
        pts = snake_points(self.snake, min(1.0, self.acc / self.interval))
        draw_snake(surf, pts, self.snake.direction, th, self.t)
        surf.blit(overlay(size, th.bg_top, dim), (0, 0))
        if th.vignette:
            surf.blit(vignette(size, th.vignette), (0, 0))
