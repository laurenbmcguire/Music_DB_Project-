"""
build_db.py
===========
Creates the SQLite database from schema.sql and loads realistic, reproducible
synthetic seed data: users, artists, albums, tracks, playlists, and a large
listens fact table whose popularity follows a power-law (a few hits dominate).

Run:  python build_db.py
Out:  music.db
"""

import sqlite3
import random
from datetime import datetime, timedelta

random.seed(42)
DB = "music.db"

GENRES = ["Pop", "Hip-Hop", "Rock", "Electronic", "R&B", "Indie", "Jazz", "Country"]
COUNTRIES = ["US", "UK", "Canada", "Germany", "Brazil", "Japan", "Australia", "Sweden"]
SUBS = (["free"] * 5 + ["premium"] * 4 + ["family"] * 2)

ADJ = ["Midnight", "Golden", "Electric", "Velvet", "Neon", "Silent", "Cosmic",
       "Crimson", "Lonely", "Wild", "Frozen", "Sacred", "Broken", "Endless"]
NOUN = ["Echo", "Horizon", "Mirror", "Heart", "Dream", "Fire", "Rain", "City",
        "Ghost", "River", "Static", "Avenue", "Paradise", "Machine", "Gravity"]
FIRST = ["Luna", "Jay", "Aria", "Felix", "Nova", "Theo", "Mila", "Kai", "Iris",
         "Leo", "Zara", "Milo", "Cleo", "Axel", "Remy", "Sage"]
LAST = ["Vale", "Cross", "Stone", "Rivers", "Frost", "Knox", "Wilde", "Reyes",
        "Banks", "Sky", "Monroe", "Hart", "Lake", "Storm"]


def rname():
    return f"{random.choice(ADJ)} {random.choice(NOUN)}"


def build():
    con = sqlite3.connect(DB)
    con.executescript(open("schema.sql").read())
    cur = con.cursor()

    # ---- users ----------------------------------------------------------
    users = []
    start = datetime(2022, 1, 1)
    for uid in range(1, 1201):
        name = f"{random.choice(FIRST)} {random.choice(LAST)}"
        signup = start + timedelta(days=random.randint(0, 1000))
        users.append((uid, name, random.choice(COUNTRIES),
                      random.choice(SUBS), signup.date().isoformat()))
    cur.executemany("INSERT INTO users VALUES (?,?,?,?,?)", users)

    # ---- artists --------------------------------------------------------
    artists = []
    for aid in range(1, 121):
        artists.append((aid, rname(), random.choice(GENRES), random.choice(COUNTRIES)))
    cur.executemany("INSERT INTO artists VALUES (?,?,?,?)", artists)

    # ---- albums + tracks ------------------------------------------------
    albums, tracks = [], []
    album_id = track_id = 1
    track_pool = []  # (track_id, popularity_weight)
    for aid in range(1, 121):
        # popular artists get more albums
        artist_fame = random.random() ** 2  # skewed toward low
        n_albums = random.randint(1, 4)
        for _ in range(n_albums):
            year = random.randint(2010, 2024)
            albums.append((album_id, aid, rname(), year))
            for _ in range(random.randint(6, 12)):
                dur = random.randint(120, 320)
                tracks.append((track_id, album_id, rname(), dur))
                # track weight: artist fame * track luck (power law)
                weight = (artist_fame + 0.05) * (random.random() ** 3 + 0.02)
                track_pool.append((track_id, weight))
                track_id += 1
            album_id += 1
    cur.executemany("INSERT INTO albums VALUES (?,?,?,?)", albums)
    cur.executemany("INSERT INTO tracks VALUES (?,?,?,?)", tracks)

    track_ids = [t[0] for t in track_pool]
    weights = [t[1] for t in track_pool]

    # ---- playlists + playlist_tracks ------------------------------------
    playlists, pl_tracks = [], []
    pl_id = 1
    for uid in range(1, 1201):
        if random.random() < 0.55:  # ~55% of users make playlists
            for _ in range(random.randint(1, 3)):
                created = start + timedelta(days=random.randint(0, 1200))
                playlists.append((pl_id, uid, rname() + " Mix",
                                  created.date().isoformat()))
                chosen = random.choices(track_ids, weights=weights,
                                        k=random.randint(8, 25))
                seen = set()
                pos = 1
                for tid in chosen:
                    if tid in seen:
                        continue
                    seen.add(tid)
                    pl_tracks.append((pl_id, tid, pos))
                    pos += 1
                pl_id += 1
    cur.executemany("INSERT INTO playlists VALUES (?,?,?,?)", playlists)
    cur.executemany("INSERT INTO playlist_tracks VALUES (?,?,?)", pl_tracks)

    # ---- listens (fact table) -------------------------------------------
    track_dur = {t[0]: t[3] for t in tracks}
    listens = []
    listen_id = 1
    base = datetime(2024, 1, 1)
    for uid in range(1, 1201):
        # heavier users listen more (skewed)
        n = int(random.random() ** 2 * 250) + 5
        for _ in range(n):
            tid = random.choices(track_ids, weights=weights, k=1)[0]
            when = base + timedelta(
                days=random.randint(0, 180),
                seconds=random.randint(0, 86399))
            dur_ms = track_dur[tid] * 1000
            completed = 1 if random.random() < 0.7 else 0
            ms = dur_ms if completed else int(dur_ms * random.uniform(0.05, 0.85))
            listens.append((listen_id, uid, tid, when.isoformat(timespec="seconds"),
                            ms, completed))
            listen_id += 1
    cur.executemany("INSERT INTO listens VALUES (?,?,?,?,?,?)", listens)

    con.commit()

    # ---- summary --------------------------------------------------------
    def n(tbl):
        return cur.execute(f"SELECT COUNT(*) FROM {tbl}").fetchone()[0]
    print("Database built:", DB)
    for tbl in ["users", "artists", "albums", "tracks", "playlists",
                "playlist_tracks", "listens"]:
        print(f"  {tbl:18s} {n(tbl):>8,}")
    con.close()


if __name__ == "__main__":
    build()
