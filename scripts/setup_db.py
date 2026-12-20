"""One-time database setup for the global leaderboard. Run it as the database
owner, never ship the owner credentials with the game.

It creates the `scores` table and a `submit_score` function, and creates or
updates a limited login role for the game that can only:
  * read the leaderboard (SELECT on scores)
  * submit a score through submit_score(), which validates the input and can
    only ever raise a player's best score

The game role cannot insert, update or delete rows directly, change the
schema, or touch anything else in the database.

Usage (from the project root):
    python scripts/setup_db.py

Owner credentials come from DB_ADMIN_USER / DB_ADMIN_PASSWORD if set,
otherwise from DB_USER / DB_PASSWORD in .env. On success the script rewrites
DB_USER / DB_PASSWORD in .env with the game role's credentials. A new random
password is generated on every run.
"""

import os
import secrets
import string
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

import psycopg2  # noqa: E402
from psycopg2 import sql  # noqa: E402
from dotenv import load_dotenv  # noqa: E402

from src.constants import ALL_CATEGORIES, USERNAME_MAX  # noqa: E402

GAME_ROLE = "maze_runner_game"
MAX_SCORE = 1_000_000
ENV_PATH = os.path.join(ROOT, ".env")

SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS scores (
    id SERIAL PRIMARY KEY,
    username VARCHAR(50) NOT NULL,
    score INTEGER NOT NULL,
    difficulty VARCHAR(20) DEFAULT 'Medium',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
ALTER TABLE scores ADD COLUMN IF NOT EXISTS difficulty VARCHAR(20) DEFAULT 'Medium';
CREATE UNIQUE INDEX IF NOT EXISTS idx_scores_user_diff ON scores (username, difficulty);
"""

FUNCTION_SQL = """
CREATE OR REPLACE FUNCTION public.submit_score(p_username text, p_score integer, p_category text)
RETURNS void
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = public, pg_temp
AS $fn$
BEGIN
    IF p_username IS NULL OR p_username !~ %(name_re)s THEN
        RAISE EXCEPTION 'invalid username';
    END IF;
    IF p_score IS NULL OR p_score < 0 OR p_score > %(max_score)s THEN
        RAISE EXCEPTION 'invalid score';
    END IF;
    IF p_category IS NULL OR NOT (p_category = ANY (%(categories)s::text[])) THEN
        RAISE EXCEPTION 'invalid category';
    END IF;
    INSERT INTO scores (username, score, difficulty) VALUES (p_username, p_score, p_category)
    ON CONFLICT (username, difficulty)
    DO UPDATE SET score = GREATEST(scores.score, EXCLUDED.score),
                  created_at = CASE WHEN EXCLUDED.score > scores.score
                                    THEN CURRENT_TIMESTAMP ELSE scores.created_at END;
END;
$fn$;
REVOKE ALL ON FUNCTION public.submit_score(text, integer, text) FROM PUBLIC;
"""


def update_env(user, password):
    values = {"DB_USER": user, "DB_PASSWORD": password}
    lines = open(ENV_PATH).read().splitlines() if os.path.exists(ENV_PATH) else []
    out = []
    for line in lines:
        key = line.split("=", 1)[0]
        if key in values:
            line = f"{key}={values.pop(key)}"
        out.append(line)
    out += [f"{key}={value}" for key, value in values.items()]
    with open(ENV_PATH, "w") as fh:
        fh.write("\n".join(out) + "\n")


def main():
    load_dotenv(ENV_PATH)
    admin_user = os.getenv("DB_ADMIN_USER") or os.getenv("DB_USER")
    admin_password = os.getenv("DB_ADMIN_PASSWORD") or os.getenv("DB_PASSWORD")
    if admin_user == GAME_ROLE and not os.getenv("DB_ADMIN_USER"):
        sys.exit(".env already holds the game role. Set DB_ADMIN_USER and DB_ADMIN_PASSWORD "
                 "to the owner credentials (reset them in the Neon console if needed).")
    params = dict(
        host=os.getenv("DB_HOST"), port=os.getenv("DB_PORT", "5432"),
        dbname=os.getenv("DB_NAME", "neondb"), user=admin_user, password=admin_password,
        sslmode=os.getenv("DB_SSLMODE", "require"), connect_timeout=15,
    )
    if not params["host"]:
        sys.exit("DB_HOST is not set.")

    alphabet = string.ascii_letters + string.digits
    game_password = "".join(secrets.choice(alphabet) for _ in range(32))

    conn = psycopg2.connect(**params)
    try:
        with conn.cursor() as cur:
            cur.execute(SCHEMA_SQL)
            cur.execute(FUNCTION_SQL, {
                "name_re": f"^[A-Za-z0-9_-]{{1,{USERNAME_MAX}}}$",
                "max_score": MAX_SCORE,
                "categories": ALL_CATEGORIES,
            })

            cur.execute("SELECT 1 FROM pg_roles WHERE rolname = %s", (GAME_ROLE,))
            verb = "ALTER" if cur.fetchone() else "CREATE"
            cur.execute(sql.SQL(verb + " ROLE {} WITH LOGIN PASSWORD %s NOSUPERUSER NOCREATEDB "
                                "NOCREATEROLE NOINHERIT CONNECTION LIMIT 25")
                        .format(sql.Identifier(GAME_ROLE)), (game_password,))
            role = sql.Identifier(GAME_ROLE)
            cur.execute(sql.SQL("ALTER ROLE {} SET statement_timeout = '5s'").format(role))
            cur.execute(sql.SQL("GRANT CONNECT ON DATABASE {} TO {}")
                        .format(sql.Identifier(params["dbname"]), role))
            cur.execute(sql.SQL("GRANT USAGE ON SCHEMA public TO {}").format(role))
            cur.execute(sql.SQL("REVOKE ALL ON ALL TABLES IN SCHEMA public FROM {}").format(role))
            cur.execute(sql.SQL("REVOKE CREATE ON SCHEMA public FROM {}").format(role))
            cur.execute(sql.SQL("GRANT SELECT ON scores TO {}").format(role))
            cur.execute(sql.SQL("GRANT EXECUTE ON FUNCTION public.submit_score(text, integer, text) TO {}")
                        .format(role))
        conn.commit()
    finally:
        conn.close()

    update_env(GAME_ROLE, game_password)
    print(f"Done. Role '{GAME_ROLE}' {'updated' if verb == 'ALTER' else 'created'}; "
          ".env now holds the game role's credentials.")


if __name__ == "__main__":
    main()
