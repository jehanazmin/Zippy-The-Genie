# Installer

Builds the player installer for the system you run it on. Full instructions: [DEVELOPING.md](../DEVELOPING.md#build-the-installer).

```
python -m pip install -r requirements.txt -r installer/requirements-build.txt
python installer/build.py --version 1.0.0
```

| File | Purpose |
|---|---|
| `build.py` | Builds the page, runs PyInstaller, checks for secrets, then packages for this system |
| `twenty.spec` | PyInstaller recipe: Python, libraries, the built page (`web/`) and the SQL schemas |
| `run_game.py` | Entry point of the installed program (`twenty.launcher.main`) |
| `windows/TwentyQuestions.iss` | Inno Setup script: Start menu and desktop shortcuts, "Also remove my data?" on uninstall |
| `linux/build_linux.sh` | Builds the `.deb` and the `.AppImage` |
| `linux/twenty-questions.desktop` | Applications-menu entry |
| `assets/` | Icons (`icon.svg` is the source) |

Nothing here contains a key, a password or a `.env`. Players type their key into the game's first-run pop-up.
