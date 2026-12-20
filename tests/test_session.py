import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.constants import COLS, ROWS, START_LENGTH, LIVES, BLITZ_TIME  # noqa: E402
from src.levels import SPAWN, maze_level  # noqa: E402
from src.session import DOWN, LEFT, RIGHT, UP, Item, Session  # noqa: E402
from src.storage import Store  # noqa: E402


def advance(session, steps):
    for _ in range(steps):
        session.update(session.step_interval + 1e-6)


def flood(level, start):
    seen, stack = {start}, [start]
    while stack:
        c, r = stack.pop()
        for dc, dr in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            n = (c + dc, r + dr)
            if 0 <= n[0] < COLS and 0 <= n[1] < ROWS and n not in seen and n not in level.walls:
                seen.add(n)
                stack.append(n)
    return seen


class LevelTests(unittest.TestCase):
    def test_mazes_are_fully_connected(self):
        for number in range(1, 16):
            for seed in range(25):
                level = maze_level(number, seed=seed)
                self.assertNotIn(level.spawn, level.walls)
                open_cells = {(c, r) for c in range(COLS) for r in range(ROWS)} - level.walls
                self.assertEqual(flood(level, level.spawn), open_cells, (number, seed))

    def test_portals_are_on_open_cells(self):
        for seed in range(25):
            level = maze_level(7, seed=seed)
            for a, b in level.portals:
                self.assertNotIn(a, level.walls)
                self.assertNotIn(b, level.walls)
                self.assertEqual(level.portal_map[a], b)


class SessionTests(unittest.TestCase):
    def test_waits_for_first_input(self):
        s = Session("Classic", "Medium", seed=1)
        advance(s, 5)
        self.assertEqual(s.snake.head, SPAWN)
        s.turn(RIGHT)
        advance(s, 3)
        self.assertEqual(s.snake.head, (SPAWN[0] + 3, SPAWN[1]))

    def test_grows_to_start_length(self):
        s = Session("Classic", "Easy", seed=2)
        s.apple = None
        s.turn(UP)
        advance(s, START_LENGTH + 2)
        self.assertEqual(len(s.snake.body), START_LENGTH)

    def test_rapid_reverse_is_rejected(self):
        s = Session("Classic", "Easy", seed=3)
        s.apple = None
        s.turn(RIGHT)
        advance(s, 5)
        # Up then immediately Left would reverse into the neck in a naive
        # implementation; both turns must be applied on separate steps.
        s.turn(UP)
        s.turn(LEFT)
        s.turn(RIGHT)  # reverse of LEFT, ignored
        advance(s, 2)
        self.assertEqual(s.state, "playing")
        self.assertEqual(s.snake.direction, LEFT)

    def test_wraps_in_classic(self):
        s = Session("Classic", "Easy", seed=4)
        s.apple = None
        s.turn(RIGHT)
        advance(s, COLS)
        self.assertEqual(s.snake.head, SPAWN)
        self.assertEqual(s.state, "playing")

    def test_eating_scores_and_combos(self):
        s = Session("Classic", "Medium", seed=5)
        s.turn(RIGHT)
        s.apple = Item("apple", (SPAWN[0] + 1, SPAWN[1]))
        advance(s, 1)
        self.assertEqual(s.score, 15)  # 10 * 1.5
        s.apple = Item("apple", (SPAWN[0] + 2, SPAWN[1]))
        advance(s, 1)
        self.assertEqual(s.combo, 2)
        self.assertEqual(s.score, 15 + 30)

    def test_wall_costs_a_life_in_maze(self):
        s = Session("Maze", "Easy", seed=6)
        s.apple = None
        s.turn(DOWN)
        advance(s, ROWS)
        self.assertEqual(s.lives, LIVES - 1)
        s.update(2.0)  # death animation
        self.assertEqual(s.state, "ready")

    def test_game_over_after_last_life(self):
        s = Session("Maze", "Easy", seed=7)
        for _ in range(LIVES):
            s.apple = None
            s.turn(UP)
            advance(s, ROWS)
            s.update(2.0)
        self.assertEqual(s.state, "over")
        self.assertEqual(s.end_reason, "lives")

    def test_gate_advances_level(self):
        s = Session("Maze", "Easy", seed=8)
        s.turn(RIGHT)
        s.apples_in_level = s.quota - 1
        s.apple = Item("apple", (SPAWN[0] + 1, SPAWN[1]))
        advance(s, 1)
        self.assertIsNotNone(s.gate)
        s.gate.cell = (SPAWN[0] + 2, SPAWN[1])
        advance(s, 1)
        self.assertEqual(s.state, "level_clear")
        s.update(5.0)
        self.assertEqual(s.level_no, 2)
        self.assertEqual(s.state, "ready")

    def test_portal_teleports(self):
        s = Session("Maze", "Easy", seed=9)
        s.apple = None
        s.level.portal_map = {(SPAWN[0] + 1, SPAWN[1]): (5, ROWS // 2)}
        s.turn(RIGHT)
        advance(s, 1)
        self.assertEqual(s.snake.head, (5, ROWS // 2))

    def test_blitz_runs_out_of_time(self):
        s = Session("Blitz", "Easy", seed=10)
        s.turn(UP)
        for _ in range(int(BLITZ_TIME * 20) + 200):
            if s.state == "over":
                break
            s.update(0.05)
            if s.state == "ready":
                s.turn(UP)
            if s.state == "playing" and not s.snake.queue:
                s.turn(LEFT if s.snake.direction in (UP, DOWN) else UP)
        self.assertEqual(s.state, "over")
        self.assertEqual(s.end_reason, "time")

    def test_ghost_passes_through_self(self):
        s = Session("Classic", "Easy", seed=11)
        s.apple = None
        s.turn(RIGHT)
        s.snake.grow_pending = 6
        advance(s, 8)
        s.effects["ghost"] = 100
        for d in (DOWN, LEFT, UP):
            s.turn(d)
            advance(s, 1)
        self.assertEqual(s.state, "playing")


class StoreTests(unittest.TestCase):
    def test_local_board_keeps_best_per_player(self):
        with tempfile.TemporaryDirectory() as tmp:
            store = Store(os.path.join(tmp, "p.json"))
            self.assertEqual(store.add_local_score("Easy", "ann", 50), 1)
            self.assertEqual(store.add_local_score("Easy", "bob", 80), 1)
            self.assertEqual(store.add_local_score("Easy", "ann", 30), 2)
            self.assertEqual(store.local_scores("Easy"), [("bob", 80), ("ann", 50)])
            self.assertEqual(store.personal_best("ann", "Easy"), 50)
            reloaded = Store(os.path.join(tmp, "p.json"))
            self.assertEqual(reloaded.local_scores("Easy"), [("bob", 80), ("ann", 50)])


if __name__ == "__main__":
    unittest.main()
