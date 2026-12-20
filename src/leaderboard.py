"""Leaderboard facade: global board when online, this device's board otherwise.

Scores are always recorded locally first and queued for upload, so nothing is
lost if the game is closed mid-upload or played offline; the queue is flushed
the next time a connection succeeds.
"""

import logging
import threading
import time

from src.database import Database

REFRESH_AFTER = 30.0


class Leaderboard:
    def __init__(self, store):
        self.store = store
        self.db = Database()
        self._cache = None
        self._fetched_at = 0.0
        self._lock = threading.Lock()
        self._sync_lock = threading.Lock()
        self.fetching = False
        if self.db.configured:
            self.status = "connecting"
            threading.Thread(target=self._connect, daemon=True).start()
        else:
            self.status = "offline"

    # -------------------------------------------------------------- threads
    def _connect(self):
        self.db.connect()
        self.status = "online" if self.db.connected else "offline"
        if self.db.connected:
            self._sync()

    def _sync(self):
        if not self._sync_lock.acquire(blocking=False):
            return
        try:
            self.fetching = True
            for entry in self.store.pending():
                if self.db.add_score(*entry):
                    self.store.remove_pending(entry)
            rows = self.db.get_all_top_scores(10)
            if rows is not None:
                board = {}
                for name, score, category in rows:
                    board.setdefault(category, []).append((name, score))
                with self._lock:
                    self._cache = board
                    self._fetched_at = time.time()
        except Exception:
            logging.exception("Leaderboard sync failed")
        finally:
            self.fetching = False
            self._sync_lock.release()

    def _sync_async(self):
        threading.Thread(target=self._sync, daemon=True).start()

    # --------------------------------------------------------------- public
    @property
    def online(self):
        return self.status == "online"

    def refresh(self, force=False):
        if self.online and (force or time.time() - self._fetched_at > REFRESH_AFTER):
            self._sync_async()

    def scores(self, category):
        """Returns (rows, source) where source is 'global' or 'local'."""
        with self._lock:
            if self.online and self._cache is not None:
                return list(self._cache.get(category, [])), "global"
        return self.store.local_scores(category), "local"

    def global_rank(self, name, category):
        with self._lock:
            if not self._cache:
                return None
            for i, (n, _) in enumerate(self._cache.get(category, [])):
                if n == name:
                    return i + 1
        return None

    @property
    def configured(self):
        return self.db.configured

    def is_pending(self, name, score, category):
        """True while this score is still waiting to be uploaded."""
        return (name, score, category) in self.store.pending()

    def personal_best(self, name, category):
        return self.store.personal_best(name, category)

    def submit(self, name, score, category):
        previous = self.store.personal_best(name, category)
        local_rank = self.store.add_local_score(category, name, score)
        if score > 0 and self.db.configured:
            self.store.add_pending(name, score, category)
            if self.online:
                self._sync_async()
        return {
            "new_best": score > previous and score > 0,
            "previous_best": previous,
            "local_rank": local_rank,
        }
