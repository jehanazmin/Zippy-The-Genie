import base64
import hashlib
import hmac
import re
import secrets
import threading
import time
from collections import defaultdict, deque

AVATARS = ("fox", "owl", "cat", "dog", "panda", "frog", "unicorn", "octopus", "rocket", "robot", "dino", "bee")
TAG_LETTERS = "23456789ABCDEFGHJKLMNPQRSTUVWXYZ"
USERNAME = re.compile(r"^[A-Za-z0-9_]{3,20}$")
EMAIL = re.compile(r"^[^@\s]{1,64}@[^@\s]+\.[^@\s]{2,}$")
SCRYPT = {"n": 2 ** 14, "r": 8, "p": 1}

class AccountError(ValueError):
    pass

def check_email(email: str):
    email = email.strip()
    if len(email) > 254 or not EMAIL.match(email):
        raise AccountError("Please enter a valid email address.")
    return email

def check_username(username: str):
    username = username.strip()
    if not USERNAME.match(username):
        raise AccountError("Usernames are 3 to 20 letters, numbers or underscores.")
    return username

def check_password(password: str):
    if not 8 <= len(password) <= 128:
        raise AccountError("Passwords are 8 to 128 characters.")
    if not (re.search(r"[A-Za-z]", password) and re.search(r"[0-9]", password)):
        raise AccountError("Use at least one letter and one number in your password.")
    return password

def check_avatar(avatar: str):
    if avatar not in AVATARS:
        raise AccountError("Pick one of the avatars on the list.")
    return avatar

def hash_password(password: str):
    salt = secrets.token_bytes(16)
    digest = hashlib.scrypt(password.encode(), salt=salt, dklen=32, maxmem=64 * 1024 * 1024, **SCRYPT)
    encode = lambda raw: base64.b64encode(raw).decode()
    return f"scrypt${SCRYPT['n']}${SCRYPT['r']}${SCRYPT['p']}${encode(salt)}${encode(digest)}"

def verify_password(password: str, stored: str):
    try:
        kind, n, r, p, salt, digest = stored.split("$")
        if kind != "scrypt":
            return False
        expected = base64.b64decode(digest)
        actual = hashlib.scrypt(password.encode(), salt=base64.b64decode(salt), n=int(n), r=int(r), p=int(p),
                                dklen=len(expected), maxmem=64 * 1024 * 1024)
    except (ValueError, TypeError):
        return False
    return hmac.compare_digest(actual, expected)

DUMMY_HASH = hash_password(secrets.token_urlsafe(16))

def new_token():
    return secrets.token_urlsafe(32)

def token_hash(token: str):
    return hashlib.sha256(token.encode()).hexdigest()

def new_game_tag():
    return "TQ-" + "".join(secrets.choice(TAG_LETTERS) for _ in range(6))

class Limiter:
    def __init__(self, limit: int, seconds: int):
        self.limit = limit
        self.seconds = seconds
        self.hits: dict[str, deque] = defaultdict(deque)
        self.lock = threading.Lock()

    def allow(self, key: str):
        now = time.monotonic()
        with self.lock:
            hits = self.hits[key.lower()]
            while hits and now - hits[0] > self.seconds:
                hits.popleft()
            if len(hits) >= self.limit:
                return False
            hits.append(now)
            return True

RECOVERY_GROUPS = 4
RECOVERY_GROUP_SIZE = 4

def new_recovery_code():
    raw = "".join(secrets.choice(TAG_LETTERS) for _ in range(RECOVERY_GROUPS * RECOVERY_GROUP_SIZE))
    return "-".join(raw[i:i + RECOVERY_GROUP_SIZE] for i in range(0, len(raw), RECOVERY_GROUP_SIZE))

def normal_recovery_code(code: str):
    return re.sub(r"[^0-9A-Z]", "", code.upper())

def recovery_hash(code: str):
    return hashlib.sha256(("recovery:" + normal_recovery_code(code)).encode()).hexdigest()

def recovery_matches(code: str, stored: str | None):
    actual = recovery_hash(code)
    return hmac.compare_digest(actual, stored or recovery_hash("missing")) and stored is not None
