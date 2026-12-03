import threading
import uuid

from langgraph.checkpoint.memory import InMemorySaver

from twenty import rules
from twenty.graph import build_graph

class Store:
    def __init__(self, checkpointer=None):
        self.graph = build_graph(checkpointer or InMemorySaver())
        self.secrets: dict[str, str] = {}
        self.locks: dict[str, threading.Lock] = {}
        self.latest_id: str | None = None

    def create(self, secret_id: str | None = None):
        game_id = uuid.uuid4().hex
        self.secrets[game_id] = secret_id or rules.pick_secret()
        self.locks[game_id] = threading.Lock()
        self.latest_id = game_id
        return game_id

    def secret_of(self, game_id: str):
        return self.secrets[game_id]

    def config(self, game_id: str):
        return {"configurable": {"thread_id": game_id}}

    def state(self, game_id: str):
        return self.graph.get_state(self.config(game_id)).values

    def check(self, game_id: str, turn: dict):
        values = self.state(game_id)
        if values.get("status") in ("won", "lost"):
            raise rules.BadMove("Game Over. Start a new one.")
        if turn["action"] == "hint":
            if values.get("hinted"):
                raise rules.BadMove("You have already used your hint.")
            if values.get("used", 0) < rules.HINT_AFTER:
                raise rules.BadMove(f"A hint unlocks after {rules.HINT_AFTER} questions.")

    def run(self, game_id: str, turn: dict):
        self.check(game_id, turn)
        self.graph.invoke({"turn": turn, "secret_id": self.secret_of(game_id)}, self.config(game_id))

    def play(self, game_id: str, turn: dict):
        self.run(game_id, turn)
        return self.view(game_id)

    def view(self, game_id: str, values: dict | None = None):
        values = self.state(game_id) if values is None else values
        secret = rules.BY_ID[self.secret_of(game_id)]
        status = values.get("status", "playing")
        used = values.get("used", 0)
        hinted = bool(values.get("hinted"))
        return {"id": game_id, "category": secret["category"], "history": values.get("history", []),
                "used": used, "max": rules.MAX_QUESTIONS, "status": status, "hinted": hinted,
                "hint_after": rules.HINT_AFTER,
                "hint_ready": status == "playing" and used >= rules.HINT_AFTER and not hinted,
                "score": rules.score(status, used, hinted),
                "answer": secret["name"] if status != "playing" else None,
                "answer_id": secret["id"] if status != "playing" else None}
