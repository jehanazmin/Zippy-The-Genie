import hashlib
import logging
import threading
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Literal
from urllib.parse import urlsplit

from fastapi import Depends, FastAPI, HTTPException, Request, Response
from fastapi.responses import FileResponse, JSONResponse
from pydantic import BaseModel, Field

from twenty import accounts, mailer, rules, settings
from twenty.db import Database
from twenty.llm import KeyProblem, ModelDown, test_key
from twenty.store import Busy, DbStore, NotFound

log = logging.getLogger("twenty.api")

COOKIE = "tq_session"
SESSION_DAYS = 30
RESET_MINUTES = 30
SAFE_METHODS = {"GET", "HEAD", "OPTIONS"}
LOCAL_HOSTS = {"localhost", "127.0.0.1", "::1", "[::1]"}
LOCAL_CLIENTS = {"127.0.0.1", "::1", "localhost", "testclient"}

login_limiter = accounts.Limiter(10, 15 * 60)
forgot_limiter = accounts.Limiter(3, 15 * 60)
reset_limiter = accounts.Limiter(10, 15 * 60)
recover_limiter = accounts.Limiter(5, 15 * 60)
setup_limiter = accounts.Limiter(30, 15 * 60)

class SetupNeeded(RuntimeError):
    pass

class Credentials(BaseModel):
    email: str = Field(max_length=254)
    username: str = Field(max_length=20)
    password: str = Field(max_length=128)

class Login(BaseModel):
    login: str = Field(max_length=254)
    password: str = Field(max_length=128)

class Forgot(BaseModel):
    email: str = Field(max_length=254)

class Reset(BaseModel):
    token: str = Field(max_length=200)
    password: str = Field(max_length=128)

class Recover(BaseModel):
    login: str = Field(max_length=254)
    code: str = Field(max_length=40)
    password: str = Field(max_length=128)

class PasswordCheck(BaseModel):
    password: str = Field(max_length=128)

class ProfileChange(BaseModel):
    username: str | None = Field(default=None, max_length=20)
    avatar: str | None = Field(default=None, max_length=20)

class PasswordChange(BaseModel):
    current: str = Field(max_length=128)
    new: str = Field(max_length=128)

class Line(BaseModel):
    text: str = Field(max_length=1000)

class KeyTest(BaseModel):
    key: str = Field(default="", max_length=300)
    model: str = Field(default="", max_length=100)

class MailSetup(BaseModel):
    email: str = Field(default="", max_length=254)
    password: str = Field(default="", max_length=300)
    host: str = Field(default="", max_length=253)
    port: int | None = Field(default=None, ge=1, le=65535)

class SetupSave(MailSetup):
    key: str = Field(default="", max_length=300)
    model: str = Field(default="", max_length=100)
    skip_email: bool = False

def fingerprint(secret: str):
    return hashlib.sha256(secret.encode()).hexdigest()

def masked(secret: str):
    return f"…{secret[-4:]}" if secret else None

def is_local_origin(value: str | None):
    if not value:
        return True
    try:
        return urlsplit(value).hostname in LOCAL_HOSTS
    except ValueError:
        return False

def web_folder():
    for folder in (settings.RESOURCES / "web", settings.ROOT / "frontend" / ".output" / "public"):
        if (folder / "index.html").is_file():
            return folder
    return None

def create_app(db: Database | None = None, web_dir: Path | None = None):
    state: dict = {}
    tested_keys: set[str] = set()
    tested_lock = threading.Lock()

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        database = db or Database()
        database.open()
        state["db"] = database
        state["store"] = DbStore(database)
        if settings.is_practice():
            log.warning("No OpenAI key: the host runs in free practice mode.")
        yield
        database.close()

    app = FastAPI(title="Twenty Questions", docs_url=None, redoc_url=None, openapi_url=None, lifespan=lifespan)

    @app.middleware("http")
    async def local_only(request: Request, call_next):
        try:
            host = urlsplit("//" + request.headers.get("host", "")).hostname or ""
        except ValueError:
            host = ""
        if host not in LOCAL_HOSTS:
            return JSONResponse({"detail": "This game only answers on localhost."}, status_code=403)
        if request.method not in SAFE_METHODS:
            if request.headers.get("x-twenty") != "1" or not is_local_origin(request.headers.get("origin")):
                return JSONResponse({"detail": "Requests must come from the game page."}, status_code=403)
        return await call_next(request)

    @app.exception_handler(rules.BadMove)
    async def bad_move(_: Request, error: rules.BadMove):
        return JSONResponse({"detail": str(error)}, status_code=409)

    @app.exception_handler(Busy)
    async def busy(_: Request, error: Busy):
        return JSONResponse({"detail": str(error)}, status_code=409)

    @app.exception_handler(accounts.AccountError)
    async def bad_account(_: Request, error: accounts.AccountError):
        return JSONResponse({"detail": str(error)}, status_code=400)

    @app.exception_handler(NotFound)
    async def not_found(_: Request, error: NotFound):
        return JSONResponse({"detail": str(error)}, status_code=404)

    @app.exception_handler(SetupNeeded)
    async def setup_needed(_: Request, error: SetupNeeded):
        return JSONResponse({"detail": str(error), "setup": True}, status_code=428)

    @app.exception_handler(KeyProblem)
    async def key_problem(_: Request, error: KeyProblem):
        return JSONResponse({"detail": str(error), "setup": True}, status_code=428)

    @app.exception_handler(ModelDown)
    async def model_down(_: Request, error: ModelDown):
        return JSONResponse({"detail": str(error)}, status_code=503)

    def database() -> Database:
        return state["db"]

    def store() -> DbStore:
        return state["store"]

    def require_setup():
        if settings.needs_setup():
            raise SetupNeeded("Add your OpenAI API key to play.")

    def require_local(request: Request):
        client = request.client.host if request.client else ""
        if client not in LOCAL_CLIENTS:
            raise HTTPException(403, "Settings can only be changed on this computer.")
        if not setup_limiter.allow("setup"):
            raise HTTPException(429, "Too many tries. Wait a few minutes.")

    def public(player: dict):
        return {"id": player["id"], "email": player["email"], "username": player["username"],
                "game_tag": player["game_tag"], "avatar": player["avatar"], "created_at": player["created_at"]}

    def start_session(response: Response, player_id: str):
        token = accounts.new_token()
        with database().tx() as tx:
            tx.create_session(accounts.token_hash(token), player_id, SESSION_DAYS)
        response.set_cookie(COOKIE, token, max_age=SESSION_DAYS * 86400, httponly=True, samesite="lax",
                            secure=settings.flag("COOKIE_SECURE"), path="/")

    def current_player(request: Request):
        token = request.cookies.get(COOKIE)
        if not token:
            raise HTTPException(401, "Please log in.")
        with database().tx() as tx:
            player = tx.player_for_session(accounts.token_hash(token))
        if player is None:
            raise HTTPException(401, "Your session has ended. Please log in again.")
        return player

    def clash(error: Exception):
        field = database().unique_field(error)
        if field == "email":
            return accounts.AccountError("That email already has an account. Try logging in.")
        if field == "username":
            return accounts.AccountError("That username is taken. Try another one.")
        return None

    def page_address(request: Request):
        origin = request.headers.get("origin")
        if origin and is_local_origin(origin):
            return origin.rstrip("/")
        return settings.optional("FRONTEND_URL") or str(request.base_url).rstrip("/")

    def mail_server(body: MailSetup):
        email = body.email.strip()
        if email:
            accounts.check_email(email)
        guessed = mailer.guess_server(email) if email else None
        host = body.host.strip() or (guessed[0] if guessed else "")
        port = body.port or (guessed[1] if guessed else 587)
        password = body.password or (settings.optional("SMTP_PASSWORD")
                                     if email and email.lower() == settings.optional("SMTP_USER").lower() else "")
        return {"host": host, "port": port, "user": email, "password": password, "starttls": True, "sender": email}

    @app.get("/api/health")
    def health():
        return {"ok": True, "practice": settings.is_practice()}

    @app.get("/api/setup/status")
    def setup_status():
        key = settings.optional("OPENAI_API_KEY")
        mail_user = settings.optional("SMTP_USER") or settings.optional("MAIL_ADDRESS")
        return {"needs_setup": settings.needs_setup(), "practice": settings.is_practice(),
                "installed": settings.INSTALLED, "key_hint": masked(key), "key_source": settings.source("OPENAI_API_KEY"),
                "model": settings.optional("OPENAI_MODEL", settings.DEFAULT_MODEL),
                "email_on": settings.mail_enabled(), "email": mail_user or None,
                "smtp_host": settings.optional("SMTP_HOST") or None,
                "smtp_port": int(settings.optional("SMTP_PORT", "587"))}

    @app.post("/api/setup/test-key")
    def setup_test_key(body: KeyTest, request: Request):
        require_local(request)
        key = body.key.strip() or settings.optional("OPENAI_API_KEY")
        if not key:
            raise HTTPException(400, "Paste your OpenAI API key first.")
        try:
            test_key(key, body.model.strip() or settings.optional("OPENAI_MODEL", settings.DEFAULT_MODEL))
        except (KeyProblem, ModelDown) as error:
            raise HTTPException(400, str(error)) from None
        with tested_lock:
            tested_keys.add(fingerprint(key))
        return {"ok": True, "detail": "The key works!", "key_hint": masked(key)}

    @app.post("/api/setup/test-email")
    def setup_test_email(body: MailSetup, request: Request):
        require_local(request)
        server = mail_server(body)
        if not server["user"] or not server["password"]:
            raise HTTPException(400, "Type the email address and its app password first.")
        if not server["host"]:
            raise HTTPException(400, "We could not guess the mail server. Use 'Other provider' to type it in.")
        try:
            mailer.send_test_email(server)
        except mailer.MailProblem as error:
            raise HTTPException(400, str(error)) from None
        return {"ok": True, "detail": f"Test email sent to {server['user']}. Check the inbox."}

    @app.post("/api/setup/save")
    def setup_save(body: SetupSave, request: Request):
        require_local(request)
        changes: dict = {}
        key = body.key.strip()
        if key:
            with tested_lock:
                if fingerprint(key) not in tested_keys:
                    raise HTTPException(400, "Press Test key first.")
            changes["OPENAI_API_KEY"] = key
        elif not settings.has_key() and not settings.is_practice():
            raise HTTPException(400, "An OpenAI API key is required.")
        if body.model.strip():
            changes["OPENAI_MODEL"] = body.model.strip()
        if body.skip_email:
            changes |= {name: None for name in ("MAIL_ADDRESS", "SMTP_HOST", "SMTP_PORT", "SMTP_USER",
                                                "SMTP_PASSWORD", "SMTP_STARTTLS", "MAIL_FROM")}
        elif body.email.strip():
            server = mail_server(body)
            if not server["password"]:
                raise HTTPException(400, "Type the app password for that email, or press Skip email.")
            if not server["host"]:
                raise HTTPException(400, "We could not guess the mail server. Use 'Other provider' to type it in.")
            changes |= {"MAIL_ADDRESS": server["user"], "SMTP_HOST": server["host"], "SMTP_PORT": server["port"],
                        "SMTP_USER": server["user"], "SMTP_PASSWORD": server["password"], "SMTP_STARTTLS": "true",
                        "MAIL_FROM": server["user"]}
        settings.save(changes)
        return setup_status()

    @app.post("/api/auth/register", status_code=201)
    def register(body: Credentials, response: Response):
        email = accounts.check_email(body.email)
        username = accounts.check_username(body.username)
        password_hash = accounts.hash_password(accounts.check_password(body.password))
        avatar = accounts.AVATARS[sum(map(ord, username)) % len(accounts.AVATARS)]
        code = accounts.new_recovery_code()
        player = None
        for _ in range(8):
            try:
                with database().tx() as tx:
                    player = tx.create_player(email, username, accounts.new_game_tag(), avatar, password_hash,
                                              accounts.recovery_hash(code))
                break
            except database().integrity_errors() as error:
                problem = clash(error)
                if problem:
                    raise problem from None
        if player is None:
            raise HTTPException(503, "Could not create a Game ID. Please try again.")
        start_session(response, player["id"])
        return public(player) | {"recovery_code": code}

    @app.post("/api/auth/login")
    def login(body: Login, response: Response):
        name = body.login.strip()
        if not login_limiter.allow(name):
            raise HTTPException(429, "Too many tries. Wait 15 minutes and try again.")
        with database().tx() as tx:
            player = tx.player_by_login(name)
        matches = accounts.verify_password(body.password, player["password_hash"] if player else accounts.DUMMY_HASH)
        if player is None or not matches:
            raise HTTPException(401, "That login and password do not match.")
        start_session(response, player["id"])
        return public(player)

    @app.post("/api/auth/logout")
    def logout(request: Request, response: Response):
        token = request.cookies.get(COOKIE)
        if token:
            with database().tx() as tx:
                tx.delete_session(accounts.token_hash(token))
        response.delete_cookie(COOKIE, path="/")
        return {"ok": True}

    @app.post("/api/auth/forgot")
    def forgot(body: Forgot, request: Request):
        if not settings.mail_enabled():
            raise HTTPException(409, "Password reset by email is off. Add an email in Settings, "
                                     "or use your recovery code.")
        email = body.email.strip()
        message = {"ok": True, "detail": "If that email has an account, a reset link is on its way."}
        if not forgot_limiter.allow(email):
            return message
        with database().tx() as tx:
            player = tx.player_by_email(email)
            if player is None:
                return message
            token = accounts.new_token()
            tx.create_reset(accounts.token_hash(token), player["id"], RESET_MINUTES)
        link = f"{page_address(request)}/reset-password?token={token}"
        try:
            mailer.send_reset_email(player["email"], player["username"], link)
        except mailer.MailProblem as error:
            log.warning("Could not send a reset email: %s", error)
        return message

    @app.post("/api/auth/reset")
    def reset(body: Reset, request: Request, response: Response):
        if not reset_limiter.allow(request.client.host if request.client else "unknown"):
            raise HTTPException(429, "Too many tries. Wait 15 minutes and try again.")
        password_hash = accounts.hash_password(accounts.check_password(body.password))
        with database().tx() as tx:
            player_id = tx.use_reset(accounts.token_hash(body.token))
            if player_id is None:
                raise HTTPException(400, "This reset link has expired or was already used. Ask for a new one.")
            player = tx.update_player(player_id, password_hash=password_hash)
            tx.delete_sessions(player_id)
            tx.expire_resets(player_id)
        start_session(response, player["id"])
        return public(player)

    @app.post("/api/auth/recover")
    def recover(body: Recover, response: Response):
        name = body.login.strip()
        if not recover_limiter.allow(name):
            raise HTTPException(429, "Too many tries. Wait 15 minutes and try again.")
        password_hash = accounts.hash_password(accounts.check_password(body.password))
        code = accounts.new_recovery_code()
        with database().tx() as tx:
            player = tx.player_by_login(name)
            if not accounts.recovery_matches(body.code, player["recovery_hash"] if player else None):
                raise HTTPException(400, "That login and recovery code do not match.")
            player = tx.update_player(player["id"], password_hash=password_hash, recovery_hash=accounts.recovery_hash(code))
            tx.delete_sessions(player["id"])
            tx.expire_resets(player["id"])
        start_session(response, player["id"])
        return public(player) | {"recovery_code": code}

    @app.get("/api/me")
    def me(player=Depends(current_player)):
        with database().tx() as tx:
            stats = tx.stats(player["id"])
        return public(player) | {"stats": stats, "has_recovery_code": player["recovery_hash"] is not None}

    @app.patch("/api/me")
    def change_profile(body: ProfileChange, player=Depends(current_player)):
        username = accounts.check_username(body.username) if body.username is not None else player["username"]
        avatar = accounts.check_avatar(body.avatar) if body.avatar is not None else player["avatar"]
        try:
            with database().tx() as tx:
                updated = tx.update_player(player["id"], username=username, avatar=avatar)
        except database().integrity_errors() as error:
            raise clash(error) or accounts.AccountError("That change clashes with another player.") from None
        return public(updated)

    @app.post("/api/me/password")
    def change_password(body: PasswordChange, player=Depends(current_player)):
        if not accounts.verify_password(body.current, player["password_hash"]):
            raise accounts.AccountError("Your current password is not right.")
        if body.current == body.new:
            raise accounts.AccountError("Pick a new password that is different from the old one.")
        password_hash = accounts.hash_password(accounts.check_password(body.new))
        with database().tx() as tx:
            tx.update_player(player["id"], password_hash=password_hash)
            tx.delete_sessions(player["id"], keep=player["token_hash"])
        return {"ok": True, "detail": "Password changed. Other devices were logged out."}

    @app.post("/api/me/recovery-code")
    def new_recovery_code(body: PasswordCheck, player=Depends(current_player)):
        if not accounts.verify_password(body.password, player["password_hash"]):
            raise accounts.AccountError("Your password is not right.")
        code = accounts.new_recovery_code()
        with database().tx() as tx:
            tx.update_player(player["id"], recovery_hash=accounts.recovery_hash(code))
        return {"recovery_code": code}

    @app.post("/api/games", status_code=201)
    def new_game(player=Depends(current_player)):
        require_setup()
        return store().create_for(player["id"])

    @app.get("/api/games/current")
    def current_game(player=Depends(current_player)):
        return store().current_for(player["id"])

    @app.get("/api/games/recent")
    def recent_games(player=Depends(current_player)):
        return store().recent_for(player["id"])

    @app.get("/api/games/{game_id}")
    def one_game(game_id: str, player=Depends(current_player)):
        return store().view_for(game_id, player["id"])

    @app.post("/api/games/{game_id}/ask")
    def ask(game_id: str, body: Line, player=Depends(current_player)):
        require_setup()
        return store().play_for(game_id, player["id"], {"action": "ask", "text": rules.clean_line(body.text)})

    @app.post("/api/games/{game_id}/guess")
    def guess(game_id: str, body: Line, player=Depends(current_player)):
        require_setup()
        return store().play_for(game_id, player["id"], {"action": "guess", "text": rules.clean_line(body.text)})

    @app.post("/api/games/{game_id}/hint")
    def hint(game_id: str, player=Depends(current_player)):
        require_setup()
        return store().play_for(game_id, player["id"], {"action": "hint"})

    @app.get("/api/leaderboard")
    def leaderboard(request: Request, period: Literal["all", "week"] = "all"):
        try:
            player_id = current_player(request)["id"]
        except HTTPException:
            player_id = None
        with database().tx() as tx:
            return tx.leaderboard(period, player_id)

    @app.api_route("/api/{rest:path}", methods=["GET", "POST", "PUT", "PATCH", "DELETE"])
    def unknown_api(rest: str):
        raise HTTPException(404, "Not found.")

    folder = web_dir or web_folder()
    if folder is not None:
        root = folder.resolve()

        @app.get("/{path:path}", include_in_schema=False)
        def page(path: str):
            target = (root / path).resolve()
            if path and target.is_file() and target.is_relative_to(root):
                return FileResponse(target)
            fallback = root / "200.html"
            return FileResponse(fallback if fallback.is_file() else root / "index.html")

    return app

app = create_app()

def run(host: str | None = None, port: int | None = None):
    import uvicorn
    uvicorn.run(app, host=host or settings.optional("API_HOST", "127.0.0.1"),
                port=port or int(settings.optional("API_PORT", "8401")))

if __name__ == "__main__":
    run()
