CREATE TABLE IF NOT EXISTS players (
    id            text PRIMARY KEY,
    email         text NOT NULL,
    username      text NOT NULL,
    game_tag      text NOT NULL UNIQUE,
    avatar        text NOT NULL DEFAULT 'fox',
    password_hash text NOT NULL,
    recovery_hash text,
    created_at    timestamptz NOT NULL DEFAULT now(),
    updated_at    timestamptz NOT NULL DEFAULT now(),
    CONSTRAINT players_username_shape CHECK (username ~ '^[A-Za-z0-9_]{3,20}$'),
    CONSTRAINT players_tag_shape CHECK (game_tag ~ '^TQ-[0-9A-Z]{6}$')
);
ALTER TABLE players ADD COLUMN IF NOT EXISTS recovery_hash text;
CREATE UNIQUE INDEX IF NOT EXISTS players_email_unique ON players (lower(email));
CREATE UNIQUE INDEX IF NOT EXISTS players_username_unique ON players (lower(username));

CREATE OR REPLACE FUNCTION players_game_tag_fixed() RETURNS trigger AS $$
BEGIN
    IF NEW.game_tag IS DISTINCT FROM OLD.game_tag THEN
        RAISE EXCEPTION 'The Game ID cannot be changed.';
    END IF;
    RETURN NEW;
END
$$ LANGUAGE plpgsql;
DROP TRIGGER IF EXISTS players_game_tag_fixed ON players;
CREATE TRIGGER players_game_tag_fixed BEFORE UPDATE OF game_tag ON players
    FOR EACH ROW EXECUTE FUNCTION players_game_tag_fixed();

CREATE TABLE IF NOT EXISTS sessions (
    token_hash text PRIMARY KEY,
    player_id  text NOT NULL REFERENCES players (id) ON DELETE CASCADE,
    created_at timestamptz NOT NULL DEFAULT now(),
    expires_at timestamptz NOT NULL
);
CREATE INDEX IF NOT EXISTS sessions_player ON sessions (player_id);

CREATE TABLE IF NOT EXISTS password_resets (
    token_hash text PRIMARY KEY,
    player_id  text NOT NULL REFERENCES players (id) ON DELETE CASCADE,
    created_at timestamptz NOT NULL DEFAULT now(),
    expires_at timestamptz NOT NULL,
    used_at    timestamptz
);
CREATE INDEX IF NOT EXISTS password_resets_player ON password_resets (player_id);

CREATE TABLE IF NOT EXISTS games (
    id          text PRIMARY KEY,
    player_id   text NOT NULL REFERENCES players (id) ON DELETE CASCADE,
    secret_id   text NOT NULL,
    category    text NOT NULL,
    status      text NOT NULL DEFAULT 'playing' CHECK (status IN ('playing', 'won', 'lost')),
    used        integer NOT NULL DEFAULT 0 CHECK (used BETWEEN 0 AND 20),
    hinted      boolean NOT NULL DEFAULT false,
    score       integer NOT NULL DEFAULT 0,
    history     jsonb NOT NULL DEFAULT '[]'::jsonb,
    created_at  timestamptz NOT NULL DEFAULT now(),
    updated_at  timestamptz NOT NULL DEFAULT now(),
    finished_at timestamptz
);
CREATE INDEX IF NOT EXISTS games_player_recent ON games (player_id, created_at DESC);
CREATE INDEX IF NOT EXISTS games_finished ON games (finished_at) WHERE status <> 'playing';
