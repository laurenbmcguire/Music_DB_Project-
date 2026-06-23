-- ============================================================
-- schema.sql — Music streaming relational schema (SQLite)
-- ============================================================
-- Normalized design (3NF) with primary keys, foreign keys,
-- helpful indexes, and reporting views.
-- ============================================================

PRAGMA foreign_keys = ON;

DROP VIEW  IF EXISTS v_track_play_counts;
DROP VIEW  IF EXISTS v_artist_popularity;
DROP TABLE IF EXISTS listens;
DROP TABLE IF EXISTS playlist_tracks;
DROP TABLE IF EXISTS playlists;
DROP TABLE IF EXISTS tracks;
DROP TABLE IF EXISTS albums;
DROP TABLE IF EXISTS artists;
DROP TABLE IF EXISTS users;

-- ---- core entities -----------------------------------------
CREATE TABLE users (
    user_id        INTEGER PRIMARY KEY,
    display_name   TEXT    NOT NULL,
    country        TEXT    NOT NULL,
    subscription   TEXT    NOT NULL CHECK (subscription IN ('free','premium','family')),
    signup_date    TEXT    NOT NULL          -- ISO date
);

CREATE TABLE artists (
    artist_id      INTEGER PRIMARY KEY,
    name           TEXT    NOT NULL,
    genre          TEXT    NOT NULL,
    country        TEXT    NOT NULL
);

CREATE TABLE albums (
    album_id       INTEGER PRIMARY KEY,
    artist_id      INTEGER NOT NULL REFERENCES artists(artist_id),
    title          TEXT    NOT NULL,
    release_year   INTEGER NOT NULL
);

CREATE TABLE tracks (
    track_id       INTEGER PRIMARY KEY,
    album_id       INTEGER NOT NULL REFERENCES albums(album_id),
    title          TEXT    NOT NULL,
    duration_sec   INTEGER NOT NULL CHECK (duration_sec > 0)
);

-- ---- playlists (many-to-many with tracks) ------------------
CREATE TABLE playlists (
    playlist_id    INTEGER PRIMARY KEY,
    user_id        INTEGER NOT NULL REFERENCES users(user_id),
    name           TEXT    NOT NULL,
    created_date   TEXT    NOT NULL
);

CREATE TABLE playlist_tracks (
    playlist_id    INTEGER NOT NULL REFERENCES playlists(playlist_id),
    track_id       INTEGER NOT NULL REFERENCES tracks(track_id),
    position       INTEGER NOT NULL,
    PRIMARY KEY (playlist_id, track_id)
);

-- ---- the big fact table: listening events ------------------
CREATE TABLE listens (
    listen_id      INTEGER PRIMARY KEY,
    user_id        INTEGER NOT NULL REFERENCES users(user_id),
    track_id       INTEGER NOT NULL REFERENCES tracks(track_id),
    listened_at    TEXT    NOT NULL,          -- ISO datetime
    ms_played      INTEGER NOT NULL,
    completed      INTEGER NOT NULL CHECK (completed IN (0,1))
);

-- ---- indexes for the hot query paths -----------------------
CREATE INDEX idx_albums_artist      ON albums(artist_id);
CREATE INDEX idx_tracks_album       ON tracks(album_id);
CREATE INDEX idx_listens_track      ON listens(track_id);
CREATE INDEX idx_listens_user       ON listens(user_id);
CREATE INDEX idx_listens_time       ON listens(listened_at);
CREATE INDEX idx_pltracks_track     ON playlist_tracks(track_id);

-- ---- reporting views ---------------------------------------
CREATE VIEW v_track_play_counts AS
SELECT t.track_id, t.title AS track, ar.name AS artist, ar.genre,
       COUNT(l.listen_id) AS plays,
       SUM(l.completed)   AS completed_plays
FROM tracks t
JOIN albums  al ON al.album_id  = t.album_id
JOIN artists ar ON ar.artist_id = al.artist_id
LEFT JOIN listens l ON l.track_id = t.track_id
GROUP BY t.track_id;

CREATE VIEW v_artist_popularity AS
SELECT ar.artist_id, ar.name AS artist, ar.genre,
       COUNT(DISTINCT l.user_id) AS unique_listeners,
       COUNT(l.listen_id)        AS total_plays
FROM artists ar
JOIN albums  al ON al.artist_id = ar.artist_id
JOIN tracks  t  ON t.album_id   = al.album_id
LEFT JOIN listens l ON l.track_id = t.track_id
GROUP BY ar.artist_id;
