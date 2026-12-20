"""PostgreSQL access for the global leaderboard. Every call is blocking and is
expected to run on a background thread."""

import logging
import os
import sys
import time

try:
    import psycopg2
except ImportError:  # the game still runs fully offline without the driver
    psycopg2 = None

try:
    from dotenv import load_dotenv
except ImportError:
    load_dotenv = None

if getattr(sys, "frozen", False):
    _app_path = os.path.dirname(sys.executable)
else:
    _app_path = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

if load_dotenv:
    load_dotenv(os.path.join(_app_path, ".env"))

log = logging.getLogger(__name__)


class Database:
    def __init__(self):
        self.conn_params = {
            "host": os.getenv("DB_HOST", ""),
            "port": os.getenv("DB_PORT", "5432"),
            "database": os.getenv("DB_NAME", "mazerunner"),
            "user": os.getenv("DB_USER", "postgres"),
            "password": os.getenv("DB_PASSWORD", ""),
            "sslmode": os.getenv("DB_SSLMODE", "prefer"),
        }
        self.connected = False

    @property
    def configured(self):
        return psycopg2 is not None and bool(self.conn_params["host"])

    def _connect(self, timeout=8):
        try:
            return psycopg2.connect(**self.conn_params, connect_timeout=timeout)
        except psycopg2.Error as e:
            log.warning("Database connection failed: %s", e)
            return None

    def _run(self, fn, retries=2):
        """Run fn(cursor) in a fresh connection with a small retry budget."""
        for attempt in range(retries):
            conn = self._connect()
            if conn:
                try:
                    with conn.cursor() as cur:
                        result = fn(cur)
                    conn.commit()
                    return True, result
                except psycopg2.Error as e:
                    log.warning("Database query failed: %s", e)
                finally:
                    conn.close()
            if attempt < retries - 1:
                time.sleep(1 + attempt)
        return False, None

    def connect(self):
        """Check the leaderboard is reachable. The schema is created by
        scripts/setup_db.py, so the game only needs read access here."""
        if not self.configured:
            return

        def check(cur):
            cur.execute("SELECT 1 FROM scores LIMIT 1")

        ok, _ = self._run(check, retries=3)
        self.connected = ok
        log.info("Leaderboard database %s", "online" if ok else "unavailable")

    def add_score(self, username, score, category):
        """Submit through submit_score(), which validates the input and only
        ever raises a player's best score (see scripts/setup_db.py)."""
        if not self.connected:
            return False

        def submit(cur):
            cur.execute("SELECT submit_score(%s, %s, %s)", (username, score, category))

        ok, _ = self._run(submit)
        return ok

    def get_all_top_scores(self, limit=10):
        """Top `limit` rows of every category in a single round trip."""
        if not self.connected:
            return None

        def fetch(cur):
            cur.execute(
                """
                SELECT username, score, difficulty FROM (
                    SELECT username, score, difficulty,
                           ROW_NUMBER() OVER (PARTITION BY difficulty ORDER BY score DESC, created_at ASC) AS rn
                    FROM scores
                ) ranked
                WHERE rn <= %s
                ORDER BY difficulty, score DESC
                """,
                (limit,),
            )
            return cur.fetchall()

        ok, rows = self._run(fetch)
        return rows if ok else None
