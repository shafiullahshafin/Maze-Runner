"""Game-wide constants and tuning values."""

CAPTION = "Maze Runner"
VERSION = "2.3.0"

# --- Layout -----------------------------------------------------------------
CELL = 20
COLS = 40
ROWS = 30
HUD_HEIGHT = 56
FIELD_W = COLS * CELL
FIELD_H = ROWS * CELL
SCREEN_WIDTH = FIELD_W
SCREEN_HEIGHT = FIELD_H + HUD_HEIGHT
FPS = 60

# --- Modes & difficulty -----------------------------------------------------
MODES = ["Classic", "Maze", "Blitz"]
MODE_INFO = {
    "Classic": "Endless arena where the edges wrap around. Survive, grow and chain combos.",
    "Maze": "Shifting walls and portals. Eat the apple quota to open the exit gate, then escape.",
    "Blitz": "60 seconds on the clock. Every apple buys time, every crash costs it.",
}
DIFFICULTIES = ["Easy", "Medium", "Hard"]
DIFFICULTY_SETTINGS = {
    #          cells/sec   gain per apple   speed cap          score multiplier
    "Easy":   {"speed": 7.0,  "accel": 0.08, "max_speed": 11.0, "multiplier": 1.0},
    "Medium": {"speed": 9.5,  "accel": 0.12, "max_speed": 15.0, "multiplier": 1.5},
    "Hard":   {"speed": 12.5, "accel": 0.16, "max_speed": 20.0, "multiplier": 2.0},
}


def category_key(mode, difficulty):
    """Leaderboard category. Classic keeps the bare difficulty name so scores
    recorded by earlier versions of the game remain on the same board."""
    return difficulty if mode == "Classic" else f"{mode}-{difficulty}"


ALL_CATEGORIES = [category_key(m, d) for m in MODES for d in DIFFICULTIES]

# --- Gameplay ---------------------------------------------------------------
START_LENGTH = 4
LIVES = 3
APPLE_POINTS = 10
GOLDEN_POINTS = 50
SHRINK_POINTS = 20
POWER_POINTS = 5
LEVEL_BONUS = 100
COMBO_WINDOW = 3.0
MAX_COMBO = 5
GHOST_TIME = 6.0
SLOW_TIME = 6.0
SLOW_FACTOR = 0.6
BONUS_TTL = 8.0
BONUS_DELAY = (7.0, 13.0)
DEATH_TIME = 1.0
LEVEL_CLEAR_TIME = 2.0
BLITZ_TIME = 60.0
BLITZ_APPLE_TIME = 2.0
BLITZ_GOLD_TIME = 5.0
BLITZ_DEATH_PENALTY = 5.0

POWER_UPS = {
    "golden": ("Golden Apple", "Big points and extra growth"),
    "ghost": ("Ghost", "Phase through walls and your tail"),
    "slow": ("Slow-Mo", "Time slows down for a while"),
    "shrink": ("Snip", "Cuts a third off your tail"),
}

USERNAME_MAX = 15
