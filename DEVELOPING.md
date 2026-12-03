# Developing Twenty Questions

Players use the installer (see [README.md](README.md)). This file is for people who change the code.

## Getting the code

- **Collaborator:** the owner adds you under **Settings, Collaborators** on GitHub. Accept the invitation (email or
  github.com/notifications), then `git clone <https://github.com/jehanazmin/Twenty-Questions-Game>`.
- **Outside contributor:** fork the repository on GitHub, clone your fork, and open a pull request to the original.

## Run it from source

You need **Python 3.12**, **Node.js 22 LTS** (20 or newer works), and Docker **only** if you want Postgres or the test
mailbox. Run every command in the project folder. The game needs two terminal windows.

1. Copy the settings template and fill in your key. Never share or commit `.env`.

   | Windows (PowerShell) | Linux / macOS |
   |---|---|
   | `Copy-Item .env.example .env` | `cp .env.example .env` |

   Set `OPENAI_API_KEY=` and `OPENAI_MODEL=` (for example `gpt-6-luna`).
   Leave the key empty to use **practice mode**: a simple built-in host with no model and no cost.

2. *Optional, only for Postgres or testing email:* `docker compose up -d --wait`, then in `.env` set
   `DATABASE_URL=postgresql://DB_USER:DB_PASSWORD@localhost:5432/DB_NAME` and/or
   `SMTP_HOST=localhost`, `SMTP_PORT=1025`, `SMTP_STARTTLS=false`. Mail appears at http://localhost:8025.
   Without this, the game uses an SQLite file in `.data/` and email reset is off.

3. Install the backend once:

   | Windows (PowerShell) | Linux / macOS |
   |---|---|
   | `py -3.12 -m venv .venv` | `python3.12 -m venv .venv` |
   | `.\.venv\Scripts\python.exe -m pip install -r requirements.txt` | `.venv/bin/python -m pip install -r requirements.txt` |

   For Postgres use `requirements-postgres.txt` instead.

4. **Terminal 1:** start the backend (http://127.0.0.1:8401).

   | Windows (PowerShell) | Linux / macOS |
   |---|---|
   | `.\.venv\Scripts\python.exe -m twenty.api` | `.venv/bin/python -m twenty.api` |

5. **Terminal 2:** start the page (`npm install` the first time).

   ```
   cd frontend
   npm install
   npm run dev
   ```

6. Open **http://localhost:3010**.

To try the installed-game behaviour (first-run pop-up, settings file) from source, set `TWENTY_INSTALLED=1` before
starting the backend. Settings then go to your real data folder (see README).

## Tests

| Windows (PowerShell) | Linux / macOS |
|---|---|
| `.\.venv\Scripts\python.exe -m pytest -q` | `.venv/bin/python -m pytest -q` |

The tests use practice mode and stand-ins for OpenAI and email, so they cost nothing and send nothing. API tests use a
temporary SQLite file. To run them against Postgres too, set `TEST_DATABASE_URL` to an empty test database.
All tests must pass before you open a pull request.

## Cost and speed report

`python -m twenty.report --runs 20` plays 20 scripted games against the real model (about 380 paid calls) and writes
`reports/cost_report_<date>_<time>.md` and `.csv`. Set `OPENAI_PRICE_INPUT_PER_M` and `OPENAI_PRICE_OUTPUT_PER_M` in
`.env` first. Copy the two files to `submission/cost_report.md` and `submission/cost_report.csv`. The report uses an in-memory game store, so it does not touch the database or the leaderboard.

## Build the installer

Each installer is built **on its own operating system**: PyInstaller does not cross-compile.

**Automatically (recommended):** push a version tag. GitHub Actions (`.github/workflows/release.yml`) runs the tests,
builds on Windows and Ubuntu 22.04, and attaches the files to a GitHub Release.

```
git tag v1.0.0
git push origin v1.0.0
```

**By hand**, on the system you are building for:

1. Install the build tools: `python -m pip install -r requirements.txt -r installer/requirements-build.txt`.
   Windows also needs [Inno Setup 6](https://jrsoftware.org/isinfo.php). Linux needs `dpkg-deb` and `curl`
   (both standard on Ubuntu); the build downloads `appimagetool` itself.
2. Run `python installer/build.py --version 1.0.0`.

The script builds the page (`nuxt generate`), bundles Python, the libraries and the page with PyInstaller
(`installer/twenty.spec`), **refuses to continue if it finds a `.env`, a database or anything that looks like an API key**,
and then packages:

| System | Tool | Output in `dist/` |
|---|---|---|
| Windows | Inno Setup (`installer/windows/TwentyQuestions.iss`) | `TwentyQuestions-Setup-1.0.0.exe` |
| Linux | `dpkg-deb` and `appimagetool` (`installer/linux/build_linux.sh`) | `TwentyQuestions-1.0.0-amd64.deb`, `TwentyQuestions-1.0.0.AppImage` |

Test the result on a clean machine (no Python, Node.js or Docker) before publishing.

## Working rules

1. Never work on `main`: `git switch -c feature/<short-name>`, commit small, push the branch, open a pull request.
2. Never commit `.env`, `.data/`, `reports/`, `node_modules/`, `build/`, `dist/`, installer files or a key.
   Before you push, both of these must print nothing:

   ```
   git ls-files | grep -E '(^|/)\.env$'
   git grep -n -I -E "sk-[A-Za-z0-9_-]{20,}"
   ```

   (PowerShell: `git ls-files | Select-String -Pattern '(^|/)\.env$'`.)
3. A pull request says what changed and how you checked it. Another team member reviews it before it is merged.
4. New settings go in `.env.example` with an empty value. The real value stays in your own `.env`, or for the installed game
   in the player's `settings.json`. If the pop-up should be able to set it, add it to `SAVED_NAMES` in `twenty/settings.py`.

## Where things live

| To change | Edit |
|---|---|
| The secrets, their facts, the 20-question and hint rules, scoring | `twenty/rules.py` |
| The host's prompts and the game flow (ask, guess, hint, out of questions) | `twenty/graph.py` |
| Which model is called, error messages for bad keys, how calls are timed | `twenty/llm.py`, `twenty/meter.py` |
| The free practice host | `twenty/practice.py` |
| Password hashing, Game IDs, recovery codes, avatars | `twenty/accounts.py` |
| Database tables and every SQL query (SQLite and Postgres) | `twenty/schema_sqlite.sql`, `twenty/schema_postgres.sql`, `twenty/db.py` |
| Saving games and the per-game move lock | `twenty/store.py` (on top of `twenty/game.py`) |
| Settings loading, the data folder, `settings.json` | `twenty/settings.py` |
| Web endpoints, setup endpoints, serving the built page | `twenty/api.py`, then allow the path in `frontend/server/api/[...path].ts` |
| Password-reset and test emails | `twenty/mailer.py` |
| The launcher window of the installed game | `twenty/launcher.py` |
| The game screen, effects and sounds | `frontend/app/pages/play.vue`, `frontend/app/components/`, `frontend/app/composables/useSound.ts` |
| The first-run pop-up and Settings page | `frontend/app/components/SetupForm.vue`, `SetupDialog.vue`, `frontend/app/pages/settings.vue` |
| Page styles | `frontend/app/assets/css/main.css` |
| Installer scripts, icons and the release workflow | `installer/`, `.github/workflows/release.yml` |
