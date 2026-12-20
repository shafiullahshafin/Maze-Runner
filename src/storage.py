"""Local persistence: settings, player profile, offline scores and career stats."""

import copy
import json
import logging
import os
import sys
import threading
import time

from src.constants import ALL_CATEGORIES

APP_DIR_NAME = "MazeRunner"
LOCAL_BOARD_SIZE = 10

DEFAULTS = {
    "version": 2,
    "username": "",
    "settings": {
        "theme": "Midnight",
        "volume": 80,             # 0-100
        "grid": True,
        "reduced_motion": False,  # no screen shake or flashes, fewer particles
        "fullscreen": False,
        "mode": "Classic",
        "difficulty": "Medium",
    },
    "scores": {},    # category -> [[name, score], ...] (best per name, sorted)
    "bests": {},     # name -> {category: score}
    "pending": [],   # scores not yet uploaded to the global leaderboard
    "achievements": {},  # achievement id -> unix time unlocked
    "stats": {
        "games": 0,
        "apples": 0,
        "time": 0.0,
        "best_combo": 0,
        "best_level": 0,
        "best_length": 0,
    },
}


def data_dir():
    """Per-user writable directory for this app."""
    if sys.platform == "darwin":
        base = os.path.expanduser("~/Library/Application Support")
    elif os.name == "nt":
        base = os.environ.get("APPDATA") or os.path.expanduser("~")
    else:
        base = os.environ.get("XDG_DATA_HOME") or os.path.expanduser("~/.local/share")
    path = os.path.join(base, APP_DIR_NAME)
    os.makedirs(path, exist_ok=True)
    return path


def _merge(defaults, loaded):
    out = copy.deepcopy(defaults)
    for key, value in loaded.items():
        if isinstance(out.get(key), dict) and isinstance(value, dict):
            out[key] = _merge(out[key], value)
        else:
            out[key] = value
    return out


class Store:
    def __init__(self, path=None):
        self.path = path or os.path.join(data_dir(), "profile.json")
        self._lock = threading.RLock()
        self.data = self._load()

    # -- io ------------------------------------------------------------------
    def _load(self):
        try:
            with open(self.path, "r", encoding="utf-8") as fh:
                raw = json.load(fh)
            data = _merge(DEFAULTS, raw)
            # migrate settings from version 2.0
            old = raw.get("settings", {})
            if "volume" not in old and old.get("sound") is False:
                data["settings"]["volume"] = 0
            if "reduced_motion" not in old and old.get("shake") is False:
                data["settings"]["reduced_motion"] = True
            for key in ("sound", "shake"):
                data["settings"].pop(key, None)
            return data
        except FileNotFoundError:
            return copy.deepcopy(DEFAULTS)
        except (OSError, ValueError):
            logging.exception("Profile unreadable, starting fresh")
            return copy.deepcopy(DEFAULTS)

    def save(self):
        with self._lock:
            tmp = self.path + ".tmp"
            try:
                with open(tmp, "w", encoding="utf-8") as fh:
                    json.dump(self.data, fh, indent=2)
                os.replace(tmp, self.path)
            except OSError:
                logging.exception("Could not save profile")

    # -- settings ------------------------------------------------------------
    @property
    def settings(self):
        return self.data["settings"]

    def set_setting(self, key, value):
        with self._lock:
            self.data["settings"][key] = value
            self.save()

    @property
    def username(self):
        return self.data.get("username", "")

    @username.setter
    def username(self, value):
        with self._lock:
            self.data["username"] = value
            self.save()

    # -- scores --------------------------------------------------------------
    def local_scores(self, category):
        with self._lock:
            return [tuple(row) for row in self.data["scores"].get(category, [])]

    def personal_best(self, name, category):
        with self._lock:
            return self.data["bests"].get(name, {}).get(category, 0)

    def add_local_score(self, category, name, score):
        """Record a finished run. Returns the player's rank on this device's
        board for the category (1-based), or None if not on the board."""
        with self._lock:
            bests = self.data["bests"].setdefault(name, {})
            bests[category] = max(bests.get(category, 0), score)

            board = {n: s for n, s in self.data["scores"].get(category, [])}
            if score > 0:
                board[name] = max(board.get(name, 0), score)
            rows = sorted(board.items(), key=lambda r: (-r[1], r[0]))[:LOCAL_BOARD_SIZE]
            self.data["scores"][category] = [list(r) for r in rows]
            self.save()
            for i, (n, _) in enumerate(rows):
                if n == name:
                    return i + 1
            return None

    # -- pending global uploads ---------------------------------------------
    def add_pending(self, name, score, category):
        with self._lock:
            self.data["pending"].append([name, score, category])
            self.save()

    def pending(self):
        with self._lock:
            return [tuple(p) for p in self.data["pending"]]

    def remove_pending(self, entry):
        with self._lock:
            entry = list(entry)
            if entry in self.data["pending"]:
                self.data["pending"].remove(entry)
                self.save()

    # -- career stats --------------------------------------------------------
    @property
    def stats(self):
        return self.data["stats"]

    def record_game(self, apples, time_played, max_combo, level, length):
        with self._lock:
            s = self.data["stats"]
            s["games"] += 1
            s["apples"] += apples
            s["time"] += time_played
            s["best_combo"] = max(s["best_combo"], max_combo)
            s["best_level"] = max(s["best_level"], level)
            s["best_length"] = max(s["best_length"], length)
            self.save()

    # -- achievements --------------------------------------------------------
    def unlocked(self):
        with self._lock:
            return dict(self.data["achievements"])

    def unlock(self, achievement_id):
        """Returns True if this call unlocked it for the first time."""
        with self._lock:
            if achievement_id in self.data["achievements"]:
                return False
            self.data["achievements"][achievement_id] = int(time.time())
            self.save()
            return True


__all__ = ["Store", "data_dir", "ALL_CATEGORIES"]
