import json
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")

from src.achievements import ACHIEVEMENTS, newly_earned  # noqa: E402
from src.levels import SPAWN  # noqa: E402
from src.session import RIGHT, Item, Session  # noqa: E402
from src.storage import Store  # noqa: E402


def advance(session, steps):
    for _ in range(steps):
        session.update(session.step_interval + 1e-6)


class AchievementTests(unittest.TestCase):
    def test_ids_are_unique(self):
        ids = [a.id for a in ACHIEVEMENTS]
        self.assertEqual(len(ids), len(set(ids)))

    def test_nothing_earned_at_start(self):
        s = Session("Classic", "Easy", seed=1)
        self.assertEqual(newly_earned(s, {}, set()), [])

    def test_first_bite_and_unlock_once(self):
        s = Session("Classic", "Easy", seed=2)
        s.turn(RIGHT)
        s.apple = Item("apple", (SPAWN[0] + 1, SPAWN[1]))
        advance(s, 1)
        earned = [a.id for a in newly_earned(s, {}, set())]
        self.assertIn("first_bite", earned)
        self.assertNotIn("first_bite", [a.id for a in newly_earned(s, {}, {"first_bite"})])

    def test_flawless_maze_clear(self):
        s = Session("Maze", "Easy", seed=3)
        s.turn(RIGHT)
        s.apples_in_level = s.quota - 1
        s.apple = Item("apple", (SPAWN[0] + 1, SPAWN[1]))
        advance(s, 1)
        s.gate.cell = (SPAWN[0] + 2, SPAWN[1])
        advance(s, 1)
        earned = {a.id for a in newly_earned(s, {}, set())}
        self.assertTrue({"escape_artist", "flawless"} <= earned)

    def test_career_totals_count(self):
        s = Session("Classic", "Easy", seed=4)
        s.apples = 3
        earned = {a.id for a in newly_earned(s, {"apples": 97}, set())}
        self.assertIn("centurion", earned)

    def test_store_unlock_is_idempotent(self):
        with tempfile.TemporaryDirectory() as tmp:
            store = Store(os.path.join(tmp, "p.json"))
            self.assertTrue(store.unlock("first_bite"))
            self.assertFalse(store.unlock("first_bite"))
            self.assertIn("first_bite", Store(os.path.join(tmp, "p.json")).unlocked())


class MigrationTests(unittest.TestCase):
    def test_v2_settings_are_migrated(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "p.json")
            with open(path, "w") as fh:
                json.dump({"settings": {"theme": "Neon", "sound": False, "shake": False}}, fh)
            s = Store(path).settings
            self.assertEqual(s["volume"], 0)
            self.assertTrue(s["reduced_motion"])
            self.assertNotIn("sound", s)
            self.assertNotIn("shake", s)


class GamepadTests(unittest.TestCase):
    def test_controller_events_become_keys(self):
        import pygame
        from src.gamepad import Gamepads
        pads = Gamepads()
        if not pads.available:
            self.skipTest("SDL GameController API not available")
        ev = pygame.event.Event(pygame.CONTROLLERBUTTONDOWN, button=pygame.CONTROLLER_BUTTON_A, instance_id=0)
        self.assertEqual(pads.translate(ev)[0].key, pygame.K_RETURN)
        push = pygame.event.Event(pygame.CONTROLLERAXISMOTION, axis=pygame.CONTROLLER_AXIS_LEFTX,
                                  value=-30000, instance_id=0)
        self.assertEqual(pads.translate(push)[0].key, pygame.K_LEFT)
        self.assertEqual(pads.translate(push), [])        # held: no repeat
        self.assertIsNone(pads.translate(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_a)))


if __name__ == "__main__":
    unittest.main()
