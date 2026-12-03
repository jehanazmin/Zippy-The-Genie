import threading

from twenty import rules
from twenty.db import Database
from twenty.game import Store

class NotFound(LookupError):
    pass

class Busy(RuntimeError):
    pass

class DbStore(Store):
    def __init__(self, db: Database):
        super().__init__(db.checkpointer())
        self.db = db
        self.move_locks: dict[str, threading.Lock] = {}
        self.guard = threading.Lock()

    def lock_for(self, game_id: str):
        with self.guard:
            return self.move_locks.setdefault(game_id, threading.Lock())

    def secret_of(self, game_id: str):
        if game_id not in self.secrets:
            with self.db.tx() as tx:
                row = tx.game(game_id)
            if row is None:
                raise NotFound("Game not found.")
            self.secrets[game_id] = row["secret_id"]
        return self.secrets[game_id]

    def create_for(self, player_id: str, secret_id: str | None = None):
        secret = rules.BY_ID[secret_id or rules.pick_secret()]
        with self.db.tx() as tx:
            tx.forfeit_games(player_id)
            game_id = tx.create_game(player_id, secret["id"], secret["category"])
        self.secrets[game_id] = secret["id"]
        return self.view(game_id)

    def owned(self, game_id: str, player_id: str):
        with self.db.tx() as tx:
            row = tx.game_for(game_id, player_id)
        if row is None:
            raise NotFound("Game not found.")
        self.secrets[row["id"]] = row["secret_id"]
        return row

    def view_for(self, game_id: str, player_id: str):
        row = self.owned(game_id, player_id)
        view = self.view(game_id)
        if row["status"] != "playing" and view["status"] == "playing":
            secret = rules.BY_ID[row["secret_id"]]
            view |= {"status": row["status"], "hint_ready": False, "score": row["score"],
                     "answer": secret["name"], "answer_id": secret["id"]}
        return view

    def current_for(self, player_id: str):
        with self.db.tx() as tx:
            row = tx.current_game(player_id)
        if row is None:
            return None
        self.secrets[row["id"]] = row["secret_id"]
        return self.view(row["id"])

    def play_for(self, game_id: str, player_id: str, turn: dict):
        lock = self.lock_for(game_id)
        if not lock.acquire(blocking=False):
            raise Busy("Wait for the answer to your last move.")
        try:
            row = self.owned(game_id, player_id)
            if row["status"] != "playing":
                raise rules.BadMove("Game Over. Start a new one.")
            self.run(game_id, turn)
            view = self.view(game_id)
            with self.db.tx() as tx:
                tx.save_game(game_id, view)
            return view
        finally:
            lock.release()

    def recent_for(self, player_id: str, limit: int = 10):
        with self.db.tx() as tx:
            rows = tx.recent_games(player_id, limit)
        return [{key: row[key] for key in ("id", "secret_id", "category", "status", "used", "hinted", "score",
                                           "finished_at")} | {"answer": rules.BY_ID[row["secret_id"]]["name"]}
                for row in rows]
