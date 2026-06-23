# Music Streaming Analytics — SQL Database + Python

A complete, reproducible **SQLite + Python** project: a normalized relational
schema, ~107K synthetic listening events, an analytical SQL query library,
Python-generated charts, a query CLI, and a self-contained HTML report.

## Highlights
- **7-table schema in 3NF** with primary/foreign keys, `CHECK` constraints, 6 indexes, 2 views
- **~107,000 listens** generated with a realistic power-law popularity curve
- **Analytical SQL** — JOINs, aggregation, CTEs, and window functions (`RANK() OVER (PARTITION BY …)`)
- **8 charts** + an interactive HTML report
- **A parameterized CLI** (injection-safe) to query the DB live

## Quick start
```bash
pip install -r requirements.txt
python run_all.py            # build DB -> analytics -> report
open music_report.html       # charts embedded, no server needed
```

Then explore the database from the command line:
```bash
python cli.py stats
python cli.py top-tracks --genre Rock --limit 5
python cli.py artist "Cosmic City"
python cli.py user 42
python cli.py search velvet
```

## Project layout
```
music_db_project/
├── schema.sql          # the relational schema (DDL): tables, keys, indexes, views
├── queries.sql         # named analytical query library (loaded by analytics.py)
├── build_db.py         # creates music.db and loads synthetic seed data
├── analytics.py        # runs the queries, prints results, saves charts
├── cli.py              # parameterized command-line query tool
├── build_report.py     # assembles the self-contained HTML report
├── run_all.py          # one-command orchestrator
├── requirements.txt
├── music.db            # the generated SQLite database (created by build_db.py)
└── charts/             # generated PNG charts
```

## The schema
```
users ─┐
       ├──< playlists ──< playlist_tracks >── tracks >── albums >── artists
       └──< listens >─────────────────────────────┘   (fact table)
```

## Notes
- Pure standard-library `sqlite3` for DB access; pandas only for analytics convenience.
- Fully seeded (`random.seed(42)`) — the database and all results reproduce exactly.
- Data is **synthetic**. Point the same scripts at a real database with this schema and they run unchanged.
