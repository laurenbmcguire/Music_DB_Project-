-- ============================================================
-- queries.sql — analytical query library (SQLite)
-- ============================================================
-- Each query is tagged with a -- name: marker so analytics.py
-- can load them by name. Demonstrates JOINs, aggregation, CTEs,
-- and window functions.
-- ============================================================

-- name: top_tracks
-- Top 10 most-played tracks with their artist and genre.
SELECT track, artist, genre, plays
FROM v_track_play_counts
ORDER BY plays DESC
LIMIT 10;

-- name: top_artists
-- Top 10 artists by unique listeners (reach), with total plays.
SELECT artist, genre, unique_listeners, total_plays
FROM v_artist_popularity
ORDER BY unique_listeners DESC
LIMIT 10;

-- name: genre_share
-- Share of total plays by genre.
SELECT ar.genre,
       COUNT(l.listen_id) AS plays,
       ROUND(100.0 * COUNT(l.listen_id) / (SELECT COUNT(*) FROM listens), 1) AS pct
FROM listens l
JOIN tracks  t  ON t.track_id  = l.track_id
JOIN albums  al ON al.album_id = t.album_id
JOIN artists ar ON ar.artist_id = al.artist_id
GROUP BY ar.genre
ORDER BY plays DESC;

-- name: plays_by_day
-- Daily play volume over the listening window.
SELECT substr(listened_at, 1, 10) AS day,
       COUNT(*) AS plays
FROM listens
GROUP BY day
ORDER BY day;

-- name: completion_by_genre
-- Completion rate (finished plays / total plays) by genre.
SELECT ar.genre,
       COUNT(*)                                   AS plays,
       ROUND(100.0 * SUM(l.completed) / COUNT(*), 1) AS completion_pct
FROM listens l
JOIN tracks  t  ON t.track_id  = l.track_id
JOIN albums  al ON al.album_id = t.album_id
JOIN artists ar ON ar.artist_id = al.artist_id
GROUP BY ar.genre
ORDER BY completion_pct DESC;

-- name: subscription_engagement
-- Average plays per user by subscription tier.
SELECT u.subscription,
       COUNT(DISTINCT u.user_id)                       AS users,
       COUNT(l.listen_id)                              AS plays,
       ROUND(1.0 * COUNT(l.listen_id) / COUNT(DISTINCT u.user_id), 1) AS plays_per_user
FROM users u
LEFT JOIN listens l ON l.user_id = u.user_id
GROUP BY u.subscription
ORDER BY plays_per_user DESC;

-- name: power_listeners
-- Top 10 users by play count, with their #1 genre. (CTE + window fn)
WITH user_genre AS (
    SELECT l.user_id, ar.genre, COUNT(*) AS plays,
           ROW_NUMBER() OVER (PARTITION BY l.user_id ORDER BY COUNT(*) DESC) AS rk
    FROM listens l
    JOIN tracks  t  ON t.track_id  = l.track_id
    JOIN albums  al ON al.album_id = t.album_id
    JOIN artists ar ON ar.artist_id = al.artist_id
    GROUP BY l.user_id, ar.genre
)
SELECT u.display_name, u.country, u.subscription,
       tot.plays AS total_plays, ug.genre AS top_genre
FROM (SELECT user_id, COUNT(*) AS plays FROM listens GROUP BY user_id) tot
JOIN users u       ON u.user_id = tot.user_id
JOIN user_genre ug ON ug.user_id = tot.user_id AND ug.rk = 1
ORDER BY tot.plays DESC
LIMIT 10;

-- name: artist_rank_within_genre
-- Rank artists within their genre by plays (window fn); show the
-- #1 and #2 artist per genre.
WITH ranked AS (
    SELECT ar.genre, ar.name AS artist, COUNT(l.listen_id) AS plays,
           RANK() OVER (PARTITION BY ar.genre ORDER BY COUNT(l.listen_id) DESC) AS genre_rank
    FROM artists ar
    JOIN albums  al ON al.artist_id = ar.artist_id
    JOIN tracks  t  ON t.album_id   = al.album_id
    LEFT JOIN listens l ON l.track_id = t.track_id
    GROUP BY ar.artist_id
)
SELECT genre, genre_rank, artist, plays
FROM ranked
WHERE genre_rank <= 2
ORDER BY genre, genre_rank;
