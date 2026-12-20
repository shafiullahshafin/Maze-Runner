"""Achievements: pure checks over the current run and career totals.

Each check receives the live Session and the career stats as they stood before
the run started, so progress counts the moment it happens.
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class Achievement:
    id: str
    title: str
    description: str
    check: object  # callable(session, career_stats) -> bool


def _maze(s):
    return s.mode == "Maze"


ACHIEVEMENTS = [
    Achievement("first_bite", "First Bite", "Eat your first apple",
                lambda s, c: s.apples >= 1),
    Achievement("combo_master", "Combo Master", "Reach a x5 combo",
                lambda s, c: s.max_combo >= 5),
    Achievement("escape_artist", "Escape Artist", "Clear a maze level",
                lambda s, c: _maze(s) and s.levels_cleared >= 1),
    Achievement("flawless", "Flawless", "Clear a maze level without losing a life",
                lambda s, c: _maze(s) and s.flawless_clears >= 1),
    Achievement("deep_diver", "Deep Diver", "Reach maze level 5",
                lambda s, c: _maze(s) and s.level_no >= 5),
    Achievement("phantom", "Phantom", "Collect a Ghost power-up",
                lambda s, c: "ghost" in s.collected),
    Achievement("long_haul", "Long Haul", "Grow to a length of 50",
                lambda s, c: s.max_length >= 50),
    Achievement("beat_the_clock", "Beat the Clock", "Score 500 in a single Blitz run",
                lambda s, c: s.mode == "Blitz" and s.score >= 500),
    Achievement("no_mercy", "No Mercy", "Score 300 on Hard difficulty",
                lambda s, c: s.difficulty == "Hard" and s.score >= 300),
    Achievement("high_roller", "High Roller", "Score 1,000 in a single run",
                lambda s, c: s.score >= 1000),
    Achievement("centurion", "Centurion", "Eat 100 apples in total",
                lambda s, c: c.get("apples", 0) + s.apples >= 100),
    Achievement("dedicated", "Dedicated", "Play for 30 minutes in total",
                lambda s, c: c.get("time", 0.0) + s.time_played >= 1800),
]

BY_ID = {a.id: a for a in ACHIEVEMENTS}


def newly_earned(session, career_stats, unlocked_ids):
    """Achievements satisfied right now that are not yet unlocked."""
    return [a for a in ACHIEVEMENTS
            if a.id not in unlocked_ids and a.check(session, career_stats)]
