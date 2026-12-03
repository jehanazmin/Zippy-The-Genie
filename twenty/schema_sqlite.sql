CREATE TABLE IF NOT EXISTS players (
    id            TEXT PRIMARY KEY,
    email         TEXT NOT NULL UNIQUE COLLATE NOCASE,
    username      TEXT NOT NULL UNIQUE COLLATE NOCASE,
    game_tag      TEXT NOT NULL UNIQUE,
    avatar        TEXT NOT NULL DEFAULT 'fox',
    password_hash TEXT NOT NULL,
    recovery_hash TEXT,
    created_at    TEXT NOT NULL,
    updated_at    TEXT NOT NULL,
    CHECK (length(username) BETWEEN 3 AND 20 AND username NOT GLOB '*[^A-Za-z0-9_]*'),
    CHECK (game_tag GLOB 'TQ-[0-9A-Z][0-9A-Z][0-9A-Z][0-9A-Z][0-9A-Z][0-9A-Z]')
);

CREATE TRIGGER IF NOT EXISTS players_game_tag_fixed
BEFORE UPDATE OF game_tag ON players
WHEN NEW.game_tag IS NOT OLD.game_tag
BEGIN
    SELECT RAISE(ABORT, 'The Game ID cannot be changed.');
END;

CREATE TABLE IF NOT EXISTS sessions (
    token_hash TEXT PRIMARY KEY,
    player_id  TEXT NOT NULL REFERENCES players (id) ON DELETE CASCADE,
    created_at TEXT NOT NULL,
    expires_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS sessions_player ON sessions (player_id);

CREATE TABLE IF NOT EXISTS password_resets (
    token_hash TEXT PRIMARY KEY,
    player_id  TEXT NOT NULL REFERENCES players (id) ON DELETE CASCADE,
    created_at TEXT NOT NULL,
    expires_at TEXT NOT NULL,
    used_at    TEXT
);
CREATE INDEX IF NOT EXISTS password_resets_player ON password_resets (player_id);

CREATE TABLE IF NOT EXISTS games (
    id          TEXT PRIMARY KEY,
    player_id   TEXT NOT NULL REFERENCES players (id) ON DELETE CASCADE,
    secret_id   TEXT NOT NULL,
    category    TEXT NOT NULL,
    status      TEXT NOT NULL DEFAULT 'playing' CHECK (status IN ('playing', 'won', 'lost')),
    used        INTEGER NOT NULL DEFAULT 0 CHECK (used BETWEEN 0 AND 20),
    hinted      INTEGER NOT NULL DEFAULT 0,
    score       INTEGER NOT NULL DEFAULT 0,
    history     TEXT NOT NULL DEFAULT '[]',
    created_at  TEXT NOT NULL,
    updated_at  TEXT NOT NULL,
    finished_at TEXT
);
CREATE INDEX IF NOT EXISTS games_player_recent ON games (player_id, created_at DESC);
CREATE INDEX IF NOT EXISTS games_finished ON games (finished_at) WHERE status <> 'playing';
