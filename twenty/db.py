import json
import re
import sqlite3
import uuid
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
from pathlib import Path

from twenty.settings import database_url

HERE = Path(__file__).resolve().parent
STAMP = "%Y-%m-%dT%H:%M:%S.%fZ"
PLAYER_FIELDS = {"username", "avatar", "password_hash", "recovery_hash"}

def utcnow():
    return datetime.now(timezone.utc)

def _dict_row(cursor, row):
    return {column[0]: value for column, value in zip(cursor.description, row)}

class Database:
    def __init__(self, url: str | None = None):
        self.url = url or database_url()
        self.kind = "postgres" if self.url.startswith(("postgresql://", "postgres://")) else "sqlite"
        self.pool = None
        self.graph_pool = None
        self.graph_conn = None
        if self.kind == "sqlite":
            self.path = re.sub(r"^sqlite:/{2,3}", "", self.url) if self.url.startswith("sqlite:") else self.url
            if self.url.startswith("sqlite:////"):
                self.path = "/" + self.path.lstrip("/")

    def open(self):
        if self.kind == "sqlite":
            Path(self.path).parent.mkdir(parents=True, exist_ok=True)
            conn = sqlite3.connect(self.path)
            try:
                conn.execute("PRAGMA journal_mode = WAL")
                conn.executescript((HERE / "schema_sqlite.sql").read_text(encoding="utf-8"))
                conn.commit()
            finally:
                conn.close()
            return
        from psycopg.rows import dict_row
        from psycopg_pool import ConnectionPool
        self.pool = ConnectionPool(self.url, min_size=1, max_size=10, open=False, kwargs={"row_factory": dict_row})
        self.graph_pool = ConnectionPool(self.url, min_size=1, max_size=10, open=False,
                                         kwargs={"autocommit": True, "prepare_threshold": 0, "row_factory": dict_row})
        self.pool.open(wait=True)
        self.graph_pool.open(wait=True)
        with self.pool.connection() as conn:
            conn.execute((HERE / "schema_postgres.sql").read_text(encoding="utf-8"))

    def close(self):
        if self.graph_conn is not None:
            self.graph_conn.close()
        if self.graph_pool is not None:
            self.graph_pool.close()
        if self.pool is not None:
            self.pool.close()

    def checkpointer(self):
        if self.kind == "sqlite":
            from langgraph.checkpoint.sqlite import SqliteSaver
            self.graph_conn = sqlite3.connect(self.path, check_same_thread=False)
            saver = SqliteSaver(self.graph_conn)
        else:
            from langgraph.checkpoint.postgres import PostgresSaver
            saver = PostgresSaver(self.graph_pool)
        saver.setup()
        return saver

    @contextmanager
    def tx(self):
        if self.kind == "sqlite":
            conn = sqlite3.connect(self.path, timeout=15, isolation_level=None)
            conn.row_factory = _dict_row
            try:
                conn.execute("PRAGMA foreign_keys = ON")
                conn.execute("BEGIN IMMEDIATE")
                try:
                    yield Tx(self, conn)
                    conn.execute("COMMIT")
                except BaseException:
                    conn.execute("ROLLBACK")
                    raise
            finally:
                conn.close()
        else:
            with self.pool.connection() as conn:
                yield Tx(self, conn)

    def stamp(self, moment: datetime):
        return moment.astimezone(timezone.utc).strftime(STAMP) if self.kind == "sqlite" else moment

    def as_json(self, value):
        if self.kind == "sqlite":
            return json.dumps(value)
        from psycopg.types.json import Jsonb
        return Jsonb(value)

    def unique_field(self, error: Exception):
        if self.kind == "sqlite":
            found = re.search(r"UNIQUE constraint failed: \w+\.(\w+)", str(error))
            return found.group(1) if found else None
        name = getattr(getattr(error, "diag", None), "constraint_name", "") or ""
        return next((field for field in ("email", "username", "game_tag") if field in name), None)

    def integrity_errors(self):
        if self.kind == "sqlite":
            return (sqlite3.IntegrityError,)
        import psycopg
        return (psycopg.errors.IntegrityError,)

    def failure_errors(self):
        if self.kind == "sqlite":
            return (sqlite3.IntegrityError, sqlite3.DatabaseError)
        import psycopg
        return (psycopg.errors.IntegrityError, psycopg.errors.RaiseException)

def _text(value):
    if value is None or isinstance(value, str):
        return value
    if isinstance(value, datetime):
        return value.astimezone(timezone.utc).strftime(STAMP)
    return str(value)

def _player(row):
    if row is None:
        return None
    return {**row, "id": str(row["id"]), "created_at": _text(row["created_at"]),
            "updated_at": _text(row["updated_at"])}

def _game(row):
    if row is None:
        return None
    history = row.get("history")
    if isinstance(history, str):
        history = json.loads(history)
    return {**row, "id": str(row["id"]), "player_id": str(row["player_id"]), "hinted": bool(row.get("hinted")),
            "history": history, "created_at": _text(row.get("created_at")),
            "finished_at": _text(row.get("finished_at"))}

class Tx:
    def __init__(self, db: Database, conn):
        self.db = db
        self.conn = conn

    def run(self, sql: str, params=()):
        if self.db.kind == "sqlite":
            sql = sql.replace("%s", "?")
        return self.conn.execute(sql, tuple(params))

    def one(self, sql: str, params=()):
        return self.run(sql, params).fetchone()

    def all(self, sql: str, params=()):
        return self.run(sql, params).fetchall()

    def now(self):
        return self.db.stamp(utcnow())

    def later(self, **delta):
        return self.db.stamp(utcnow() + timedelta(**delta))

    def create_player(self, email, username, game_tag, avatar, password_hash, recovery_hash):
        now = self.now()
        self.run("INSERT INTO players (id, email, username, game_tag, avatar, password_hash, recovery_hash, "
                 "created_at, updated_at) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)",
                 (str(uuid.uuid4()), email, username, game_tag, avatar, password_hash, recovery_hash, now, now))
        return self.player_by_email(email)

    def player_by_id(self, player_id):
        return _player(self.one("SELECT * FROM players WHERE id = %s", (str(player_id),)))

    def player_by_email(self, email):
        return _player(self.one("SELECT * FROM players WHERE lower(email) = lower(%s)", (email,)))

    def player_by_login(self, name):
        return _player(self.one("SELECT * FROM players WHERE lower(email) = lower(%s) OR lower(username) = lower(%s)",
                                (name, name)))

    def update_player(self, player_id, **fields):
        names = [name for name in fields if name in PLAYER_FIELDS]
        if names:
            assignments = ", ".join(f"{name} = %s" for name in names)
            self.run(f"UPDATE players SET {assignments}, updated_at = %s WHERE id = %s",
                     (*[fields[name] for name in names], self.now(), str(player_id)))
        return self.player_by_id(player_id)

    def create_session(self, token_hash, player_id, days):
        self.run("INSERT INTO sessions (token_hash, player_id, created_at, expires_at) VALUES (%s, %s, %s, %s)",
                 (token_hash, str(player_id), self.now(), self.later(days=days)))

    def player_for_session(self, token_hash):
        row = self.one("SELECT p.*, s.token_hash FROM sessions s JOIN players p ON p.id = s.player_id "
                       "WHERE s.token_hash = %s AND s.expires_at > %s", (token_hash, self.now()))
        return _player(row)

    def delete_session(self, token_hash):
        self.run("DELETE FROM sessions WHERE token_hash = %s", (token_hash,))

    def delete_sessions(self, player_id, keep: str | None = None):
        if keep:
            self.run("DELETE FROM sessions WHERE player_id = %s AND token_hash <> %s", (str(player_id), keep))
        else:
            self.run("DELETE FROM sessions WHERE player_id = %s", (str(player_id),))

    def create_reset(self, token_hash, player_id, minutes):
        self.run("INSERT INTO password_resets (token_hash, player_id, created_at, expires_at) VALUES (%s, %s, %s, %s)",
                 (token_hash, str(player_id), self.now(), self.later(minutes=minutes)))

    def use_reset(self, token_hash):
        now = self.now()
        row = self.one("SELECT player_id FROM password_resets WHERE token_hash = %s AND used_at IS NULL "
                       "AND expires_at > %s", (token_hash, now))
        if row is None:
            return None
        self.run("UPDATE password_resets SET used_at = %s WHERE token_hash = %s", (now, token_hash))
        return str(row["player_id"])

    def expire_resets(self, player_id):
        self.run("UPDATE password_resets SET used_at = %s WHERE player_id = %s AND used_at IS NULL",
                 (self.now(), str(player_id)))

    def forfeit_games(self, player_id):
        now = self.now()
        self.run("UPDATE games SET status = 'lost', score = 0, finished_at = %s, updated_at = %s "
                 "WHERE player_id = %s AND status = 'playing'", (now, now, str(player_id)))

    def create_game(self, player_id, secret_id, category):
        game_id = str(uuid.uuid4())
        now = self.now()
        self.run("INSERT INTO games (id, player_id, secret_id, category, history, created_at, updated_at) "
                 "VALUES (%s, %s, %s, %s, %s, %s, %s)",
                 (game_id, str(player_id), secret_id, category, self.db.as_json([]), now, now))
        return game_id

    def game(self, game_id):
        return _game(self.one("SELECT * FROM games WHERE id = %s", (str(game_id),)))

    def game_for(self, game_id, player_id):
        return _game(self.one("SELECT * FROM games WHERE id = %s AND player_id = %s", (str(game_id), str(player_id))))

    def current_game(self, player_id):
        return _game(self.one("SELECT * FROM games WHERE player_id = %s AND status = 'playing' "
                              "ORDER BY created_at DESC LIMIT 1", (str(player_id),)))

    def save_game(self, game_id, view: dict):
        now = self.now()
        finished = now if view["status"] != "playing" else None
        self.run("UPDATE games SET status = %s, used = %s, hinted = %s, score = %s, history = %s, updated_at = %s, "
                 "finished_at = %s WHERE id = %s",
                 (view["status"], view["used"], bool(view["hinted"]), view["score"], self.db.as_json(view["history"]),
                  now, finished, str(game_id)))

    def recent_games(self, player_id, limit=10):
        rows = self.all("SELECT id, player_id, secret_id, category, status, used, hinted, score, created_at, finished_at "
                        "FROM games WHERE player_id = %s AND status <> 'playing' ORDER BY finished_at DESC LIMIT %s",
                        (str(player_id), limit))
        return [_game(row) for row in rows]

    def stats(self, player_id):
        row = self.one("SELECT count(*) AS played, "
                       "count(*) FILTER (WHERE status = 'won') AS wins, "
                       "coalesce(sum(score), 0) AS points, "
                       "min(used) FILTER (WHERE status = 'won') AS best "
                       "FROM games WHERE player_id = %s AND status <> 'playing'", (str(player_id),))
        return {key: (int(value) if value is not None else None) for key, value in row.items()}

    def leaderboard(self, period: str, player_id, limit=50):
        since = " AND g.finished_at >= %s" if period == "week" else ""
        params = [self.db.stamp(utcnow() - timedelta(days=7))] if period == "week" else []
        rows = self.all(f"""
            WITH totals AS (
                SELECT p.id AS player_id, p.username, p.game_tag, p.avatar,
                       coalesce(sum(g.score), 0) AS points,
                       count(*) FILTER (WHERE g.status = 'won') AS wins,
                       count(*) AS played,
                       min(g.used) FILTER (WHERE g.status = 'won') AS best
                FROM games g JOIN players p ON p.id = g.player_id
                WHERE g.status <> 'playing'{since}
                GROUP BY p.id, p.username, p.game_tag, p.avatar
            ), ranked AS (
                SELECT totals.*, rank() OVER (ORDER BY points DESC, wins DESC,
                       CASE WHEN best IS NULL THEN 1 ELSE 0 END, best ASC) AS rank
                FROM totals
            )
            SELECT * FROM ranked WHERE rank <= %s OR player_id = %s ORDER BY rank, username
        """, (*params, limit, str(player_id) if player_id else None))
        me = str(player_id) if player_id else None
        clean = [{"username": row["username"], "game_tag": row["game_tag"], "avatar": row["avatar"],
                  "points": int(row["points"]), "wins": int(row["wins"]), "played": int(row["played"]),
                  "best": int(row["best"]) if row["best"] is not None else None, "rank": int(row["rank"]),
                  "me": str(row["player_id"]) == me} for row in rows]
        return {"period": period, "rows": [row for row in clean if row["rank"] <= limit][:limit],
                "me": next((row for row in clean if row["me"]), None)}
