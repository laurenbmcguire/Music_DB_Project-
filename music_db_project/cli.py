"""
cli.py
======
A small command-line interface for querying music.db. Uses parameterized
queries (safe from SQL injection) throughout.

Examples:
    python cli.py top-tracks --limit 5
    python cli.py top-tracks --genre Rock
    python cli.py artist "Cosmic City"
    python cli.py user 42
    python cli.py search velvet
    python cli.py stats
"""

import argparse
import sqlite3
import textwrap

DB = "music.db"


def connect():
    con = sqlite3.connect(DB)
    con.row_factory = sqlite3.Row
    return con


def _print(rows, cols):
    if not rows:
        print("  (no results)")
        return
    widths = [max(len(str(c)), max(len(str(r[c])) for r in rows)) for c in cols]
    line = "  ".join(c.ljust(w) for c, w in zip(cols, widths))
    print(line)
    print("-" * len(line))
    for r in rows:
        print("  ".join(str(r[c]).ljust(w) for c, w in zip(cols, widths)))


def cmd_top_tracks(con, args):
    sql = """
        SELECT track, artist, genre, plays
        FROM v_track_play_counts
        WHERE (:genre IS NULL OR genre = :genre)
        ORDER BY plays DESC LIMIT :limit
    """
    rows = con.execute(sql, {"genre": args.genre, "limit": args.limit}).fetchall()
    _print(rows, ["track", "artist", "genre", "plays"])


def cmd_artist(con, args):
    sql = """
        SELECT ar.name AS artist, ar.genre, ar.country,
               COUNT(DISTINCT al.album_id) AS albums,
               COUNT(DISTINCT t.track_id)  AS tracks,
               COUNT(l.listen_id)          AS plays,
               COUNT(DISTINCT l.user_id)   AS listeners
        FROM artists ar
        LEFT JOIN albums  al ON al.artist_id = ar.artist_id
        LEFT JOIN tracks  t  ON t.album_id   = al.album_id
        LEFT JOIN listens l  ON l.track_id   = t.track_id
        WHERE ar.name LIKE :q
        GROUP BY ar.artist_id
        ORDER BY plays DESC LIMIT 10
    """
    rows = con.execute(sql, {"q": f"%{args.name}%"}).fetchall()
    _print(rows, ["artist", "genre", "country", "albums", "tracks", "plays", "listeners"])


def cmd_user(con, args):
    u = con.execute("SELECT * FROM users WHERE user_id = ?", (args.user_id,)).fetchone()
    if not u:
        print(f"  no user with id {args.user_id}")
        return
    print(f"  {u['display_name']}  ({u['country']}, {u['subscription']}, "
          f"joined {u['signup_date']})")
    rows = con.execute("""
        SELECT ar.name AS artist, COUNT(*) AS plays
        FROM listens l
        JOIN tracks  t  ON t.track_id  = l.track_id
        JOIN albums  al ON al.album_id = t.album_id
        JOIN artists ar ON ar.artist_id = al.artist_id
        WHERE l.user_id = ?
        GROUP BY ar.artist_id ORDER BY plays DESC LIMIT 5
    """, (args.user_id,)).fetchall()
    print("  Top artists:")
    _print(rows, ["artist", "plays"])


def cmd_search(con, args):
    sql = """
        SELECT t.title AS track, ar.name AS artist, ar.genre
        FROM tracks t
        JOIN albums  al ON al.album_id  = t.album_id
        JOIN artists ar ON ar.artist_id = al.artist_id
        WHERE t.title LIKE :q
        ORDER BY t.title LIMIT :limit
    """
    rows = con.execute(sql, {"q": f"%{args.term}%", "limit": args.limit}).fetchall()
    _print(rows, ["track", "artist", "genre"])


def cmd_stats(con, args):
    for tbl in ["users", "artists", "albums", "tracks", "playlists", "listens"]:
        n = con.execute(f"SELECT COUNT(*) FROM {tbl}").fetchone()[0]
        print(f"  {tbl:12s} {n:>8,}")
    comp = con.execute("SELECT 100.0*SUM(completed)/COUNT(*) FROM listens").fetchone()[0]
    print(f"  completion   {comp:>7.1f}%")


def main():
    p = argparse.ArgumentParser(
        description="Query the music streaming database.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=textwrap.dedent(__doc__))
    sub = p.add_subparsers(dest="cmd", required=True)

    tt = sub.add_parser("top-tracks", help="most-played tracks")
    tt.add_argument("--limit", type=int, default=10)
    tt.add_argument("--genre", default=None)
    tt.set_defaults(func=cmd_top_tracks)

    ar = sub.add_parser("artist", help="artist profile (substring match)")
    ar.add_argument("name")
    ar.set_defaults(func=cmd_artist)

    us = sub.add_parser("user", help="user profile + top artists")
    us.add_argument("user_id", type=int)
    us.set_defaults(func=cmd_user)

    se = sub.add_parser("search", help="search tracks by title")
    se.add_argument("term")
    se.add_argument("--limit", type=int, default=15)
    se.set_defaults(func=cmd_search)

    st = sub.add_parser("stats", help="database summary")
    st.set_defaults(func=cmd_stats)

    args = p.parse_args()
    con = connect()
    args.func(con, args)
    con.close()


if __name__ == "__main__":
    main()
