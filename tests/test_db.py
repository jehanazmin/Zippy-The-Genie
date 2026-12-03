import sqlite3

import pytest

from twenty import accounts
from twenty.db import Database

@pytest.fixture
def db(tmp_path):
    database = Database(f"sqlite:///{(tmp_path / 'test.db').as_posix()}")
    database.open()
    yield database
    database.close()

def add(db, name, email=None, tag=None):
    with db.tx() as tx:
        return tx.create_player(email or f"{name}@example.com", name, tag or accounts.new_game_tag(), "fox", "hash", None)

def test_email_and_username_unique_ignoring_case(db):
    add(db, "Alice")
    for email, name in (("ALICE@example.com", "other"), ("new@example.com", "aLiCe")):
        with pytest.raises(sqlite3.IntegrityError) as error:
            add(db, name, email)
        assert db.unique_field(error.value) in ("email", "username")

def test_game_id_cannot_change(db):
    player = add(db, "bob_1")
    with pytest.raises(sqlite3.DatabaseError):
        with db.tx() as tx:
            tx.run("UPDATE players SET game_tag = 'TQ-ZZZZZZ' WHERE id = %s", (player["id"],))
    with db.tx() as tx:
        assert tx.player_by_id(player["id"])["game_tag"] == player["game_tag"]
        assert tx.update_player(player["id"], username="bob_2")["username"] == "bob_2"

def test_sessions_and_resets(db):
    player = add(db, "cara")
    with db.tx() as tx:
        tx.create_session("t1", player["id"], 30)
        tx.create_session("t2", player["id"], 30)
        assert tx.player_for_session("t1")["username"] == "cara"
        tx.delete_sessions(player["id"], keep="t1")
        assert tx.player_for_session("t2") is None
        tx.create_reset("r1", player["id"], 30)
        assert tx.use_reset("r1") == player["id"]
        assert tx.use_reset("r1") is None
        tx.create_reset("r2", player["id"], -1)
        assert tx.use_reset("r2") is None

def test_games_stats_and_leaderboard(db):
    alice, bob = add(db, "alice"), add(db, "bob")
    with db.tx() as tx:
        for player, used, score in ((alice, 5, 200), (bob, 8, 170), (bob, 12, 115)):
            game_id = tx.create_game(player["id"], "moon", "place")
            tx.save_game(game_id, {"status": "won", "used": used, "hinted": False, "score": score,
                                   "history": [{"who": "you", "text": "Is it big?"}]})
        playing = tx.create_game(alice["id"], "pizza", "food")
        assert tx.current_game(alice["id"])["id"] == playing
        tx.forfeit_games(alice["id"])
        assert tx.current_game(alice["id"]) is None
        board = tx.leaderboard("all", alice["id"])
        assert [row["username"] for row in board["rows"]] == ["bob", "alice"]
        assert board["me"]["username"] == "alice" and board["me"]["rank"] == 2
        assert tx.leaderboard("week", None)["me"] is None
        assert tx.stats(bob["id"]) == {"played": 2, "wins": 2, "points": 285, "best": 8}
        recent = tx.recent_games(alice["id"])
        assert len(recent) == 2 and {game["status"] for game in recent} == {"won", "lost"}

def test_rollback_on_error(db):
    with pytest.raises(RuntimeError):
        with db.tx() as tx:
            tx.create_player("x@example.com", "xavier", accounts.new_game_tag(), "fox", "h", None)
            raise RuntimeError("stop")
    with db.tx() as tx:
        assert tx.player_by_email("x@example.com") is None
