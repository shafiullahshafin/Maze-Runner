"""Pure game logic for one run. No pygame here, so it can be unit tested.

The session advances on a fixed step timer and reports what happened through
an event queue (``drain_events``) that the game scene turns into sound,
particles and UI feedback.
"""

import random

from src.constants import (
    APPLE_POINTS, BLITZ_APPLE_TIME, BLITZ_DEATH_PENALTY, BLITZ_GOLD_TIME, BLITZ_TIME,
    BONUS_DELAY, BONUS_TTL, COLS, COMBO_WINDOW, DEATH_TIME, DIFFICULTY_SETTINGS,
    GHOST_TIME, GOLDEN_POINTS, LEVEL_BONUS, LEVEL_CLEAR_TIME, LIVES, MAX_COMBO,
    POWER_POINTS, ROWS, SHRINK_POINTS, SLOW_FACTOR, SLOW_TIME, START_LENGTH,
)
from src.levels import maze_level, open_level

UP, DOWN, LEFT, RIGHT = (0, -1), (0, 1), (-1, 0), (1, 0)
MAX_QUEUED_TURNS = 3


class Item:
    __slots__ = ("kind", "cell", "ttl", "age")

    def __init__(self, kind, cell, ttl=None):
        self.kind = kind
        self.cell = cell
        self.ttl = ttl
        self.age = 0.0


class Snake:
    def __init__(self, spawn, length):
        self.body = [spawn]
        self.prev_body = [spawn]
        self.grow_pending = length - 1
        self.direction = (0, 0)
        self.queue = []

    @property
    def head(self):
        return self.body[0]

    def queue_turn(self, d):
        """Buffer a turn so fast key sequences are never lost, while refusing
        a turn that would reverse into the neck."""
        last = self.queue[-1] if self.queue else self.direction
        if d == last:
            return False
        if len(self.body) > 1 and (d[0] == -last[0] and d[1] == -last[1]):
            return False
        if len(self.queue) >= MAX_QUEUED_TURNS:
            return False
        self.queue.append(d)
        return True

    def settle(self):
        """Freeze interpolation at the current position."""
        self.prev_body = list(self.body)


class Session:
    """States: ready (waiting for first input), playing, dying, level_clear, over."""

    def __init__(self, mode, difficulty, seed=None):
        self.mode = mode
        self.difficulty = difficulty
        self.cfg = DIFFICULTY_SETTINGS[difficulty]
        self.rng = random.Random(seed)
        self.run_seed = self.rng.randrange(1 << 30)

        self.score = 0
        self.lives = LIVES if mode != "Blitz" else 0
        self.time_left = BLITZ_TIME if mode == "Blitz" else None
        self.level_no = 1
        self.apples = 0
        self.max_combo = 1
        self.max_length = START_LENGTH
        self.time_played = 0.0
        self.end_reason = None
        self.levels_cleared = 0
        self.flawless_clears = 0
        self.collected = set()

        self.combo = 1
        self.combo_timer = 0.0
        self.effects = {}
        self.events = []
        self.state = "ready"
        self.state_timer = 0.0
        self.acc = 0.0
        self.deaths = 0
        self._load_level()

    # ------------------------------------------------------------------ setup
    def _load_level(self):
        if self.mode == "Maze":
            self.level = maze_level(self.level_no, seed=self.run_seed + self.level_no)
            self.quota = min(5 + self.level_no, 12)
        else:
            self.level = open_level()
            self.quota = None
        self.apples_in_level = 0
        self.deaths_in_level = 0
        self.gate = None
        self.bonus = None
        self.apple = None
        self.bonus_timer = self.rng.uniform(*BONUS_DELAY)
        self.effects.clear()
        self._reset_snake()
        self.apple = self._spawn_item("apple")

    def _reset_snake(self):
        self.snake = Snake(self.level.spawn, START_LENGTH)
        self.state = "ready"
        self.acc = 0.0

    def _free_cells(self, margin=0):
        occupied = set(self.snake.body) | self.level.walls | set(self.level.portal_map)
        for it in (self.apple, self.bonus, self.gate):
            if it:
                occupied.add(it.cell)
        hx, hy = self.snake.head
        return [(c, r) for c in range(COLS) for r in range(ROWS)
                if (c, r) not in occupied and abs(c - hx) + abs(r - hy) >= margin]

    def _spawn_item(self, kind, ttl=None, margin=2):
        cells = self._free_cells(margin) or self._free_cells(0)
        if not cells:
            return None
        return Item(kind, self.rng.choice(cells), ttl)

    # ------------------------------------------------------------- properties
    @property
    def multiplier(self):
        return self.cfg["multiplier"]

    @property
    def speed(self):
        c = self.cfg
        if self.mode == "Maze":
            s = c["speed"] + 0.5 * (self.level_no - 1) + c["accel"] * self.apples_in_level
        else:
            s = c["speed"] + c["accel"] * self.apples
        s = min(s, c["max_speed"])
        if "slow" in self.effects:
            s *= SLOW_FACTOR
        return s

    @property
    def step_interval(self):
        return 1.0 / self.speed

    @property
    def alpha(self):
        """Interpolation factor between the previous and current step."""
        if self.state != "playing":
            return 1.0
        return min(1.0, self.acc / self.step_interval)

    @property
    def length(self):
        return len(self.snake.body) + self.snake.grow_pending

    # ------------------------------------------------------------------ input
    def turn(self, d):
        if self.state == "ready":
            self.snake.direction = d
            self.state = "playing"
            self.acc = 0.0
            self.events.append(("start",))
        elif self.state == "playing":
            self.snake.queue_turn(d)

    def drain_events(self):
        ev, self.events = self.events, []
        return ev

    # ----------------------------------------------------------------- update
    def update(self, dt):
        for it in (self.apple, self.bonus, self.gate):
            if it:
                it.age += dt

        if self.state == "playing":
            self._tick_timers(dt)
            if self.state != "playing":
                return
            self.acc += dt
            while self.state == "playing" and self.acc >= self.step_interval:
                self.acc -= self.step_interval
                self._step()
        elif self.state == "dying":
            self.state_timer -= dt
            if self.state_timer <= 0:
                self._after_death()
        elif self.state == "level_clear":
            self.state_timer -= dt
            if self.state_timer <= 0:
                self.level_no += 1
                self._load_level()
                self.events.append(("level_start", self.level_no))

    def _tick_timers(self, dt):
        self.time_played += dt

        if self.combo_timer > 0:
            self.combo_timer = max(0.0, self.combo_timer - dt)
            if self.combo_timer == 0:
                self.combo = 1

        for kind in list(self.effects):
            self.effects[kind] -= dt
            if self.effects[kind] <= 0:
                head = self.snake.head
                stuck = head in self.level.walls or head in self.snake.body[1:]
                if kind == "ghost" and stuck:
                    self.effects[kind] = 0.05  # never end a ghost phase inside a wall
                else:
                    del self.effects[kind]
                    self.events.append(("effect_end", kind))

        if self.bonus:
            self.bonus.ttl -= dt
            if self.bonus.ttl <= 0:
                self.events.append(("expire", self.bonus.cell))
                self.bonus = None
                self.bonus_timer = self.rng.uniform(*BONUS_DELAY)
        else:
            self.bonus_timer -= dt
            if self.bonus_timer <= 0:
                self._spawn_bonus()

        if self.time_left is not None:
            self.time_left -= dt
            if self.time_left <= 0:
                self.time_left = 0.0
                self.snake.settle()
                self._game_over("time")

    def _spawn_bonus(self):
        kinds = ["golden", "golden", "ghost", "slow"]
        if self.length >= 10:
            kinds.append("shrink")
        self.bonus = self._spawn_item(self.rng.choice(kinds), ttl=BONUS_TTL, margin=4)
        self.bonus_timer = self.rng.uniform(*BONUS_DELAY)

    def _step(self):
        s = self.snake
        if s.queue:
            s.direction = s.queue.pop(0)
        dx, dy = s.direction
        hx, hy = s.head
        new = ((hx + dx) % COLS, (hy + dy) % ROWS)

        portal_from = None
        if new in self.level.portal_map:
            portal_from = new
            new = self.level.portal_map[new]

        ghost = "ghost" in self.effects
        body = s.body if s.grow_pending > 0 else s.body[:-1]
        if not ghost and (new in self.level.walls or new in body):
            self._die()
            return

        s.prev_body = list(s.body)
        s.body.insert(0, new)
        if s.grow_pending > 0:
            s.grow_pending -= 1
        else:
            s.body.pop()
        self.max_length = max(self.max_length, len(s.body))

        if portal_from:
            self.events.append(("portal", portal_from, new))
        if self.apple and new == self.apple.cell:
            self._eat_apple()
        if self.bonus and new == self.bonus.cell:
            self._collect_bonus()
        if self.gate and new == self.gate.cell:
            self._clear_level()

    # ---------------------------------------------------------------- scoring
    def _bump_combo(self):
        self.combo = min(self.combo + 1, MAX_COMBO) if self.combo_timer > 0 else 1
        self.combo_timer = COMBO_WINDOW
        self.max_combo = max(self.max_combo, self.combo)

    def _eat_apple(self):
        cell = self.apple.cell
        self._bump_combo()
        pts = int(round(APPLE_POINTS * self.multiplier * self.combo))
        self.score += pts
        self.apples += 1
        self.apples_in_level += 1
        self.snake.grow_pending += 1
        if self.time_left is not None:
            self.time_left += BLITZ_APPLE_TIME
        self.events.append(("eat", cell, pts, self.combo))
        self.apple = self._spawn_item("apple")
        if self.quota and self.gate is None and self.apples_in_level >= self.quota:
            self.gate = self._spawn_item("gate", margin=10)
            if self.gate:
                self.events.append(("gate_open", self.gate.cell))

    def _collect_bonus(self):
        item, self.bonus = self.bonus, None
        self.bonus_timer = self.rng.uniform(*BONUS_DELAY)
        kind = item.kind
        self.collected.add(kind)
        if kind == "golden":
            self._bump_combo()
            pts = int(round(GOLDEN_POINTS * self.multiplier * self.combo))
            self.snake.grow_pending += 3
            if self.time_left is not None:
                self.time_left += BLITZ_GOLD_TIME
        elif kind == "ghost":
            self.effects["ghost"] = GHOST_TIME
            pts = int(POWER_POINTS * self.multiplier)
        elif kind == "slow":
            self.effects["slow"] = SLOW_TIME
            pts = int(POWER_POINTS * self.multiplier)
        else:  # shrink
            s = self.snake
            keep = max(START_LENGTH, len(s.body) - len(s.body) // 3)
            removed = s.body[keep:]
            s.body = s.body[:keep]
            s.prev_body = s.prev_body[:keep]
            s.grow_pending = 0
            pts = int(SHRINK_POINTS * self.multiplier)
            self.events.append(("shrink", removed))
        self.score += pts
        self.events.append(("power", kind, item.cell, pts))

    def _clear_level(self):
        bonus = int(LEVEL_BONUS * self.level_no * self.multiplier)
        self.score += bonus
        self.levels_cleared += 1
        if self.deaths_in_level == 0:
            self.flawless_clears += 1
        self.gate = None
        self.snake.settle()
        self.state = "level_clear"
        self.state_timer = LEVEL_CLEAR_TIME
        self.events.append(("level_clear", self.level_no, bonus))

    # ------------------------------------------------------------- lifecycle
    def _die(self):
        self.snake.settle()
        self.deaths += 1
        self.deaths_in_level += 1
        self.events.append(("die", list(self.snake.body)))
        self.state = "dying"
        self.state_timer = DEATH_TIME
        self.combo, self.combo_timer = 1, 0.0
        self.effects.clear()
        if self.time_left is not None:
            self.time_left = max(0.0, self.time_left - BLITZ_DEATH_PENALTY)
        else:
            self.lives -= 1

    def _after_death(self):
        if self.time_left is not None:
            if self.time_left <= 0:
                self._game_over("time")
                return
        elif self.lives <= 0:
            self._game_over("lives")
            return
        self._reset_snake()
        self.events.append(("respawn",))

    def _game_over(self, reason):
        self.state = "over"
        self.end_reason = reason
        self.events.append(("game_over", reason))

    def abandon(self):
        """Player quit mid-run."""
        if self.state != "over":
            self._game_over("quit")
