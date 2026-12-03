import pytest

pytest.importorskip("langgraph")

from twenty import graph, rules
from twenty.game import Store
from twenty.llm import BadReply

def test_question_and_secret_hidden():
    store = Store()
    game = store.create("elephant")
    view = store.play(game, {"action": "ask", "text": "Does it have a trunk?"})
    assert view["history"][-1] == {"who": "host", "text": "yes"}
    assert "elephant" not in str(view).lower()

def test_wrong_guess_costs_and_right_guess_wins():
    store = Store()
    game = store.create("bicycle")
    assert store.play(game, {"action": "guess", "text": "a car"})["used"] == 1
    view = store.play(game, {"action": "guess", "text": "the bike"})
    assert view["status"] == "won" and view["answer"] == "bicycle" and view["score"] > 0

def test_twenty_questions_then_lost():
    store = Store()
    game = store.create("moon")
    for _ in range(rules.MAX_QUESTIONS):
        view = store.play(game, {"action": "ask", "text": "Is it a fruit?"})
    assert view["status"] == "lost" and view["answer"] == "moon"
    with pytest.raises(rules.BadMove):
        store.play(game, {"action": "ask", "text": "Is it big?"})

def test_hint_rules(monkeypatch):
    store = Store()
    game = store.create("penguin")
    with pytest.raises(rules.BadMove):
        store.play(game, {"action": "hint"})
    for _ in range(rules.HINT_AFTER):
        store.play(game, {"action": "ask", "text": "Is it a fruit?"})
    monkeypatch.setattr(graph, "ask_json", lambda *a, **k: graph.Hint(hint="It is a penguin."))
    view = store.play(game, {"action": "hint"})
    assert "penguin" not in view["history"][-1]["text"].lower()
    with pytest.raises(rules.BadMove):
        store.play(game, {"action": "hint"})

def test_bad_reply_becomes_unclear(monkeypatch):
    def broken(*args, **kwargs):
        raise BadReply("nope")
    monkeypatch.setattr(graph, "ask_json", broken)
    store = Store()
    game = store.create("pizza")
    assert store.play(game, {"action": "ask", "text": "Is it hot?"})["history"][-1]["text"] == "unclear"
