import json
import logging
import os
import re
import sys
import threading
from pathlib import Path

from dotenv import load_dotenv

APP_NAME = "TwentyQuestions"
APP_SLUG = "twenty-questions"
DEFAULT_MODEL = "gpt-4o-mini"
INSTALLED = bool(getattr(sys, "frozen", False)) or os.environ.get("TWENTY_INSTALLED") == "1"
ROOT = Path(__file__).resolve().parents[1]
RESOURCES = Path(getattr(sys, "_MEIPASS", ROOT))
SAVED_NAMES = ("OPENAI_API_KEY", "OPENAI_MODEL", "MAIL_ADDRESS", "SMTP_HOST", "SMTP_PORT", "SMTP_USER",
               "SMTP_PASSWORD", "SMTP_STARTTLS", "MAIL_FROM")

if not INSTALLED:
    load_dotenv(ROOT / ".env")

logging.basicConfig(level=logging.WARNING, format="%(asctime)s %(levelname)s %(name)s: %(message)s")

_lock = threading.Lock()

def data_dir():
    override = os.environ.get("TWENTY_DATA_DIR", "").strip()
    if override:
        folder = Path(override)
    elif not INSTALLED:
        folder = ROOT / ".data"
    elif sys.platform == "win32":
        folder = Path(os.environ.get("APPDATA") or Path.home() / "AppData" / "Roaming") / APP_NAME
    elif sys.platform == "darwin":
        folder = Path.home() / "Library" / "Application Support" / APP_NAME
    else:
        folder = Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config") / APP_SLUG
    folder.mkdir(parents=True, exist_ok=True)
    return folder

def settings_path():
    return data_dir() / "settings.json"

def saved():
    try:
        data = json.loads(settings_path().read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return {key: str(value) for key, value in data.items() if key in SAVED_NAMES and value is not None}

def save(changes: dict):
    with _lock:
        data = saved()
        for key, value in changes.items():
            if key not in SAVED_NAMES:
                continue
            if value is None or str(value).strip() == "":
                data.pop(key, None)
            else:
                data[key] = str(value).strip()
        path = settings_path()
        temp = path.with_suffix(".tmp")
        handle = os.open(temp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
        with os.fdopen(handle, "w", encoding="utf-8") as file:
            json.dump(data, file, indent=2)
        os.chmod(temp, 0o600)
        os.replace(temp, path)
        os.chmod(path, 0o600)
    return data

def source(name: str):
    if os.environ.get(name, "").strip():
        return "env"
    if saved().get(name, "").strip():
        return "settings"
    return None

def optional(name: str, default: str = ""):
    value = os.environ.get(name, "").strip()
    if value:
        return value
    return saved().get(name, "").strip() or default

def setting(name: str):
    value = optional(name)
    if not value:
        raise RuntimeError(f"{name} is not set. Add it to {ROOT / '.env'} or the game's Settings.")
    return value

def flag(name: str, default: bool = False):
    value = optional(name)
    return default if not value else value.lower() in ("1", "true", "yes", "on")

def has_key():
    return bool(optional("OPENAI_API_KEY"))

def is_practice():
    return not has_key() and (not INSTALLED or flag("TWENTY_PRACTICE"))

def needs_setup():
    return not has_key() and not is_practice()

def openai_settings():
    return {"api_key": setting("OPENAI_API_KEY"), "model": optional("OPENAI_MODEL", DEFAULT_MODEL)}

def database_url():
    return optional("DATABASE_URL") or f"sqlite:///{(data_dir() / 'twenty.db').as_posix()}"

def mail_enabled():
    return bool(optional("SMTP_HOST"))

def prices():
    try:
        return {"input": float(setting("OPENAI_PRICE_INPUT_PER_M")),
                "output": float(setting("OPENAI_PRICE_OUTPUT_PER_M"))}
    except (RuntimeError, ValueError):
        return None

def clean_text(text: str):
    return re.sub(r"\s+", " ", re.sub(r"[\x00-\x08\x0b-\x1f\x7f]", "", text)).strip()
