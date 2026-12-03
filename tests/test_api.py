import os
import stat
import sys
import uuid

import pytest

pytest.importorskip("fastapi")
pytest.importorskip("langgraph.checkpoint.sqlite")

from fastapi.testclient import TestClient

from twenty import api, graph, mailer, settings
from twenty.db import Database
from twenty.llm import KeyProblem

HEADERS = {"X-Twenty": "1"}

@pytest.fixture
def client(tmp_path):
    url = os.environ.get("TEST_DATABASE_URL") or f"sqlite:///{(tmp_path / 'api.db').as_posix()}"
    with TestClient(api.create_app(Database(url)), base_url="http://localhost") as test_client:
        yield test_client

def register(client, name=None):
    name = name or "p" + uuid.uuid4().hex[:10]
    response = client.post("/api/auth/register", headers=HEADERS,
                           json={"email": f"{name}@example.com", "username": name, "password": "secret123"})
    assert response.status_code == 201, response.text
    return response.json()

def test_only_local_page_may_write(client):
    assert client.post("/api/auth/login", json={"login": "x", "password": "y"}).status_code == 403
    assert client.post("/api/auth/login", headers=HEADERS | {"Origin": "https://evil.example"},
                       json={"login": "x", "password": "y"}).status_code == 403
    assert client.get("/api/health", headers={"Host": "evil.example"}).status_code == 403
    assert client.get("/api/health").json()["ok"] is True
    assert client.get("/api/no-such-thing").status_code == 404

def test_register_login_unique_ignoring_case(client):
    me = register(client)
    assert me["game_tag"].startswith("TQ-") and "recovery_code" in me
    again = client.post("/api/auth/register", headers=HEADERS,
                        json={"email": me["email"].upper(), "username": "someone_new", "password": "secret123"})
    assert again.status_code == 400 and "email" in again.json()["detail"]
    again = client.post("/api/auth/register", headers=HEADERS,
                        json={"email": "fresh@example.com", "username": me["username"].upper(), "password": "secret123"})
    assert again.status_code == 400 and "username" in again.json()["detail"]
    client.post("/api/auth/logout", headers=HEADERS)
    assert client.get("/api/me").status_code == 401
    assert client.post("/api/auth/login", headers=HEADERS,
                       json={"login": me["email"], "password": "wrong123"}).status_code == 401
    assert client.post("/api/auth/login", headers=HEADERS,
                       json={"login": me["username"].upper(), "password": "secret123"}).status_code == 200

def test_username_and_password_change(client):
    me = register(client)
    new_name = "n" + uuid.uuid4().hex[:10]
    changed = client.patch("/api/me", headers=HEADERS, json={"username": new_name, "avatar": "owl"}).json()
    assert changed["username"] == new_name and changed["game_tag"] == me["game_tag"]
    assert client.post("/api/me/password", headers=HEADERS, json={"current": "bad", "new": "newpass123"}).status_code == 400
    assert client.post("/api/me/password", headers=HEADERS,
                       json={"current": "secret123", "new": "newpass123"}).status_code == 200

def test_game_is_saved_and_secret_hidden(client):
    register(client)
    game = client.post("/api/games", headers=HEADERS).json()
    assert game["answer"] is None
    view = client.post(f"/api/games/{game['id']}/ask", headers=HEADERS, json={"text": "Is it alive?"}).json()
    assert view["used"] == 1
    assert view["answer"] is None and view["answer_id"] is None
    assert client.get("/api/games/current").json()["id"] == game["id"]
    assert client.post(f"/api/games/{game['id']}/ask", headers=HEADERS, json={"text": "x"}).status_code == 409

def test_win_reaches_leaderboard(client):
    me = register(client)
    game = client.post("/api/games", headers=HEADERS).json()
    from twenty.rules import SECRETS
    for secret in SECRETS:
        view = client.post(f"/api/games/{game['id']}/guess", headers=HEADERS, json={"text": secret["name"]}).json()
        if view["status"] == "won":
            break
    assert view["status"] == "won" and view["score"] > 0
    board = client.get("/api/leaderboard").json()
    assert board["me"]["username"] == me["username"] and board["me"]["points"] == view["score"]
    assert client.get("/api/games/recent").json()[0]["status"] == "won"

def test_other_players_game_is_hidden(client):
    register(client)
    game = client.post("/api/games", headers=HEADERS).json()
    client.post("/api/auth/logout", headers=HEADERS)
    register(client)
    assert client.get(f"/api/games/{game['id']}").status_code == 404

def test_second_move_while_busy_is_refused(client):
    register(client)
    game = client.post("/api/games", headers=HEADERS).json()
    from twenty.store import DbStore
    original = DbStore.lock_for
    held = __import__("threading").Lock()
    held.acquire()
    DbStore.lock_for = lambda self, game_id: held
    try:
        busy = client.post(f"/api/games/{game['id']}/ask", headers=HEADERS, json={"text": "Is it big?"})
    finally:
        DbStore.lock_for = original
    assert busy.status_code == 409

def test_recover_with_code(client):
    me = register(client)
    client.post("/api/auth/logout", headers=HEADERS)
    wrong = client.post("/api/auth/recover", headers=HEADERS,
                        json={"login": me["username"], "code": "AAAA-AAAA-AAAA-AAAA", "password": "brandnew123"})
    assert wrong.status_code == 400
    ok = client.post("/api/auth/recover", headers=HEADERS,
                     json={"login": me["email"], "code": me["recovery_code"].lower(), "password": "brandnew123"})
    assert ok.status_code == 200 and ok.json()["recovery_code"] != me["recovery_code"]
    again = client.post("/api/auth/recover", headers=HEADERS,
                        json={"login": me["email"], "code": me["recovery_code"], "password": "another123"})
    assert again.status_code == 400

def test_forgot_password_off_without_email(client):
    assert client.post("/api/auth/forgot", headers=HEADERS, json={"email": "a@example.com"}).status_code == 409
    assert client.get("/api/setup/status").json()["email_on"] is False

def test_forgot_password_email_link_works(client, monkeypatch):
    me = register(client)
    client.post("/api/auth/logout", headers=HEADERS)
    monkeypatch.setenv("SMTP_HOST", "smtp.example.com")
    sent = {}
    monkeypatch.setattr(mailer, "send_reset_email", lambda to, username, link: sent.update(to=to, link=link))
    response = client.post("/api/auth/forgot", headers=HEADERS | {"Origin": "http://localhost:3010"},
                           json={"email": me["email"]})
    assert response.status_code == 200 and sent["to"] == me["email"]
    assert sent["link"].startswith("http://localhost:3010/reset-password?token=")
    token = sent["link"].split("token=")[1]
    assert client.post("/api/auth/reset", headers=HEADERS, json={"token": token, "password": "resetpass1"}).status_code == 200
    assert client.post("/api/auth/reset", headers=HEADERS, json={"token": token, "password": "resetpass2"}).status_code == 400

def test_setup_saves_key_privately_and_masks_it(client, monkeypatch):
    monkeypatch.setattr(api, "test_key", lambda key, model: None)
    key = "sk-test-" + "a" * 30 + "WXYZ"
    assert client.post("/api/setup/save", headers=HEADERS, json={"key": key, "skip_email": True}).status_code == 400
    tested = client.post("/api/setup/test-key", headers=HEADERS, json={"key": key})
    assert tested.status_code == 200 and key not in tested.text
    saved = client.post("/api/setup/save", headers=HEADERS, json={"key": key, "skip_email": True})
    assert saved.status_code == 200 and saved.json()["key_hint"] == "…WXYZ" and key not in saved.text
    assert key not in client.get("/api/setup/status").text
    path = settings.settings_path()
    assert settings.saved()["OPENAI_API_KEY"] == key
    if sys.platform != "win32":
        assert stat.S_IMODE(path.stat().st_mode) == 0o600

def test_setup_email_guess_and_skip(client, monkeypatch):
    monkeypatch.setattr(api, "test_key", lambda key, model: None)
    sent = {}
    monkeypatch.setattr(mailer, "send_test_email", lambda server: sent.update(server))
    tested = client.post("/api/setup/test-email", headers=HEADERS, json={"email": "me@gmail.com", "password": "app pass"})
    assert tested.status_code == 200 and sent["host"] == "smtp.gmail.com"
    status = client.post("/api/setup/save", headers=HEADERS, json={"email": "me@gmail.com", "password": "app pass"}).json()
    assert status["email_on"] is True and "app pass" not in str(status)
    status = client.post("/api/setup/save", headers=HEADERS, json={"skip_email": True}).json()
    assert status["email_on"] is False

def test_installed_game_asks_for_key_first(client, monkeypatch):
    register(client)
    monkeypatch.setattr(settings, "INSTALLED", True)
    assert client.get("/api/setup/status").json()["needs_setup"] is True
    refused = client.post("/api/games", headers=HEADERS)
    assert refused.status_code == 428 and refused.json()["setup"] is True

def test_rejected_key_reopens_setup_and_costs_nothing(client, monkeypatch):
    register(client)
    game = client.post("/api/games", headers=HEADERS).json()
    def rejected(*args, **kwargs):
        raise KeyProblem("OpenAI rejected the API key. Check it in Settings.")
    monkeypatch.setattr(graph, "ask_json", rejected)
    response = client.post(f"/api/games/{game['id']}/ask", headers=HEADERS, json={"text": "Is it big?"})
    assert response.status_code == 428 and response.json()["setup"] is True
    assert client.get(f"/api/games/{game['id']}").json()["used"] == 0

def test_built_page_is_served(tmp_path):
    web = tmp_path / "web"
    (web / "_nuxt").mkdir(parents=True)
    (web / "index.html").write_text("<html>game</html>")
    (web / "_nuxt" / "app.js").write_text("console.log(1)")
    url = f"sqlite:///{(tmp_path / 'web.db').as_posix()}"
    with TestClient(api.create_app(Database(url), web_dir=web), base_url="http://127.0.0.1") as client:
        assert client.get("/").text == "<html>game</html>"
        assert client.get("/leaderboard").text == "<html>game</html>"
        assert client.get("/_nuxt/app.js").text == "console.log(1)"
        assert client.get("/../../etc/passwd").text == "<html>game</html>"
        assert client.get("/api/nope").status_code == 404
