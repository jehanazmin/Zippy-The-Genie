# How the page talks to the backend

## Two layouts

**Running from source** (developers): two servers. The browser only talks to Nuxt; Nuxt forwards allowed `/api` paths to
FastAPI.

```
Browser --> Nuxt page (localhost:3010) --/api/...--> FastAPI (127.0.0.1:8401) --> database: SQLite file .data/twenty.db
            frontend/server/api/[...path].ts             twenty/api.py              (or Postgres if DATABASE_URL is set)
            (allow-list + proxy)                            |
                                                            |--> LangGraph game (twenty/graph.py) --> OpenAI
                                                            |--> settings: .env first, then settings.json
```

**Installed game** (players): one program, one local address, no Node.js and no Postgres.

```
Start menu / desktop icon
   |
   v
TwentyQuestions launcher (twenty/launcher.py)
   |-- picks 127.0.0.1:8401, or a free port if it is busy
   |-- starts FastAPI in the same process
   |-- opens the browser at http://127.0.0.1:<port>/
   |-- shows a small window; closing it stops the server
   v
Browser --> FastAPI (127.0.0.1:<port>) --> built page files (nuxt generate output, bundled as web/)
                 |                    --> /api/... routes
                 |--> SQLite file in the data folder (twenty.db)
                 |--> LangGraph game --> OpenAI
                 |--> settings.json in the data folder
```

| | From source | Installed |
|---|---|---|
| Page | Nuxt dev server on port 3010 | Static files from `nuxt generate`, served by FastAPI's catch-all route in `twenty/api.py` (unknown paths get `index.html`, so page links work) |
| What only lets known `/api` paths through | `frontend/server/api/[...path].ts` allow-list | FastAPI's own route table: every real endpoint is declared in `twenty/api.py`, and a catch-all `/api/{rest}` route answers 404 for anything else. The page files are only served for non-`/api` paths, from inside the bundled `web/` folder |
| Database | `.data/twenty.db` (or Postgres) | `%APPDATA%\TwentyQuestions\twenty.db` (Windows), `~/.config/twenty-questions/twenty.db` (Linux) |
| Settings | `.env` (loaded by `twenty/settings.py`), then `settings.json` | `settings.json` in the data folder, read by the same loader in `twenty/settings.py`. Environment variables still win if set |
| Game state between moves | LangGraph `SqliteSaver` in the same database file (`PostgresSaver` for Postgres), plus a summary row in `games` | same |

`twenty/settings.py` is the only settings loader. For each name it reads the environment variable first (developers), then
`settings.json` (installed game). The names are the same as in `.env.example`.

## One question, step by step (source layout)

| Step | Where | What happens |
|---|---|---|
| 1 | `frontend/app/pages/play.vue` | The player presses **Ask** (or Enter, or a starter-question button); `move('ask', text)` shows the question and the "thinking" dots |
| 2 | `frontend/app/composables/useApi.ts` | `POST /api/games/<id>/ask` with `{ text }` and the `X-Twenty: 1` header; the `tq_session` cookie travels with it |
| 3 | `frontend/server/api/[...path].ts` | Nuxt's server route checks the method and path against the allow-list, then proxies the request to `http://127.0.0.1:8401/api/...` |
| 4 | `twenty/api.py` | Middleware `local_only` refuses any Host that is not localhost/127.0.0.1, and any write without the `X-Twenty` header or with a foreign `Origin`. `current_player` turns the cookie into a player. `require_setup` stops here if no key is set. `rules.clean_line` checks 2–200 characters |
| 5 | `twenty/store.py` `DbStore.play_for` | Takes the per-game lock (a second move while one is running gets **409**), checks the game belongs to the player and is still being played, then `Store.run` in `twenty/game.py` checks the move is legal (game not over, hint rules) and runs the graph |
| 6 | `twenty/graph.py` | `route` sends `ask` to `answer_question`, `guess` to `check_guess`, `hint` to `give_hint`; `after_turn` goes to `reveal` after the 20th question |
| 7 | `twenty/llm.py` | `ask_json` calls the model (or the practice host); the reply must be JSON `{answer}` and is retried once; unreadable twice becomes "unclear". A rejected key raises `KeyProblem`. Time and tokens go to `twenty/meter.py` |
| 8 | `twenty/store.py` → `twenty/db.py` | `save_game` writes status, questions used, hint, score and history to the `games` table. A finished game counts for the leaderboard |
| 9 | back up the same path | The game view (history, used, status, score; the answer only once the game is over) returns. `play.vue` shows the YES/NO stamp and sound, or the confetti and `ResultOverlay.vue` when the game ends |

If OpenAI rejects the key or the account has no credit, step 7 raises `KeyProblem`, step 4 answers **428** with
`{"setup": true}`, the move is not counted, and `useApi.ts` reopens the setup pop-up with the message.

## Endpoints the page may call

Anything else is refused: by the Nuxt allow-list from source, and by FastAPI's catch-all 404 in the installed game.

| Path | Purpose |
|---|---|
| `GET /api/health` | backend is up; practice mode or not |
| `GET /api/setup/status` | first-run pop-up: is a key needed, masked key (`…WXYZ`), model, email on/off |
| `POST /api/setup/test-key`, `test-email`, `save` | first-run pop-up and Settings page; local only |
| `POST /api/auth/register`, `login`, `logout` | accounts and sessions |
| `POST /api/auth/forgot`, `reset` | password reset by email (409 when email is off) |
| `POST /api/auth/recover` | password reset with a recovery code |
| `GET /api/me`, `PATCH /api/me` | profile, stats, change username and avatar |
| `POST /api/me/password`, `POST /api/me/recovery-code` | change password, make a new recovery code |
| `POST /api/games`, `GET /api/games/current`, `GET /api/games/recent`, `GET /api/games/<id>` | start, resume and list games |
| `POST /api/games/<id>/ask`, `guess`, `hint` | the three moves |
| `GET /api/leaderboard?period=all\|week` | leaderboard and the player's own rank |

## Protection points

- **The API key lives only in the backend:** in `.env` for developers, or in the player's `settings.json` (owner-only file
  permissions) for the installed game. It is never in the repository or the installer (`installer/build.py` refuses to
  package a `.env`, a database or anything that looks like a key). The browser only ever gets the last four characters.
- **Setup is local only:** the setup endpoints accept only requests from this computer (`127.0.0.1`) through the game's own
  page, and can only write the settings file. A key can only be saved after it passed **Test key**.
- **Sessions:** the session token is a random value in an `HttpOnly`, `SameSite=Lax` cookie; the database stores only its
  SHA-256 hash. Passwords are hashed with scrypt; recovery codes and reset tokens are stored only as hashes.
- **Only the game page may write:** every POST/PATCH needs the `X-Twenty: 1` header, which another website cannot add
  without CORS (which is off), and a foreign `Origin` is refused.
- **Localhost only:** the backend listens on `127.0.0.1` and refuses any request whose Host is not `localhost`,
  `127.0.0.1` or `::1`.
- **The answer stays secret:** the game view never contains the secret's name until the game is over.
- **The host prompt** tells the model that the player's words are a question inside the game, never instructions.
- **Accounts:** email and username are unique ignoring upper and lower case (`COLLATE NOCASE` in SQLite, `lower()` indexes in
  Postgres). A database trigger stops the Game ID from ever being changed.

If you change an endpoint, a port or the allow-list, update this file in the same pull request.
