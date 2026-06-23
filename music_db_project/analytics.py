"""
analytics.py
============
Runs the named queries in queries.sql against music.db, prints the results,
saves charts to charts/, and writes a metrics summary to analytics_summary.json
(consumed by build_report.py).

Run:  python analytics.py
"""

import json
import re
import sqlite3
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

DB = "music.db"
ACCENT = "#1DB954"   # spotify-ish green
INK = "#1c1c22"
PALETTE = ["#1DB954", "#4C72B0", "#E8A33D", "#DD5144", "#9B59B6",
           "#16A2B8", "#E67E22", "#7F8C8D"]
plt.rcParams.update({
    "figure.dpi": 130, "savefig.bbox": "tight", "font.family": "DejaVu Sans",
    "axes.edgecolor": "#CCCCCC", "axes.grid": True, "grid.color": "#EEEEEE",
    "axes.axisbelow": True, "axes.titlesize": 13, "axes.titleweight": "bold",
    "axes.titlecolor": INK,
})


def load_queries(path="queries.sql"):
    """Parse `-- name: x` blocks into {name: sql}."""
    text = open(path).read()
    blocks = re.split(r"--\s*name:\s*", text)[1:]
    out = {}
    for b in blocks:
        name = b.splitlines()[0].strip()
        sql = "\n".join(b.splitlines()[1:]).strip()
        out[name] = sql
    return out


con = sqlite3.connect(DB)
Q = load_queries()
summary = {}


def run(name):
    df = pd.read_sql_query(Q[name], con)
    print(f"\n# {name}\n" + df.to_string(index=False, max_rows=10))
    return df


def save(fig, name):
    fig.savefig(f"charts/{name}.png")
    plt.close(fig)
    print(f"  chart: {name}.png")


# 1. genre share (pie) ----------------------------------------------------
g = run("genre_share")
fig, ax = plt.subplots(figsize=(6, 5.5))
ax.pie(g["plays"], labels=g["genre"], autopct="%1.0f%%", startangle=90,
       colors=PALETTE, wedgeprops=dict(edgecolor="white", linewidth=1.5),
       textprops=dict(fontsize=9, color=INK))
ax.set_title("Share of Plays by Genre")
save(fig, "g1_genre_share")
summary["genre_share"] = g.to_dict("records")

# 2. top tracks (barh) ----------------------------------------------------
t = run("top_tracks")
fig, ax = plt.subplots(figsize=(8, 4.8))
lbl = [f"{r.track} — {r.artist}" for r in t.itertuples()]
ax.barh(lbl[::-1], t["plays"][::-1], color=ACCENT)
ax.set_xlabel("Plays")
ax.set_title("Top 10 Tracks by Plays")
ax.grid(axis="y")
save(fig, "g2_top_tracks")
summary["top_tracks"] = t.to_dict("records")

# 3. daily plays (line) ---------------------------------------------------
d = run("plays_by_day")
d["day"] = pd.to_datetime(d["day"])
fig, ax = plt.subplots(figsize=(9, 4))
ax.plot(d["day"], d["plays"], color=ACCENT, linewidth=1.4)
ax.fill_between(d["day"], d["plays"], color=ACCENT, alpha=0.12)
roll = d["plays"].rolling(7, min_periods=1).mean()
ax.plot(d["day"], roll, color="#4C72B0", linewidth=2.2, label="7-day average")
ax.set_ylabel("Plays per day")
ax.set_title("Daily Listening Volume (2024 H1)")
ax.legend(frameon=False)
save(fig, "g3_plays_by_day")

# 4. subscription engagement (bar) ---------------------------------------
s = run("subscription_engagement")
fig, ax = plt.subplots(figsize=(6.5, 4))
bars = ax.bar(s["subscription"], s["plays_per_user"], color=PALETTE[:len(s)])
for b, v in zip(bars, s["plays_per_user"]):
    ax.text(b.get_x() + b.get_width()/2, v + 1, f"{v:.0f}",
            ha="center", fontsize=11, weight="bold", color=INK)
ax.set_ylabel("Avg plays per user")
ax.set_title("Engagement by Subscription Tier")
save(fig, "g4_subscription_engagement")
summary["subscription_engagement"] = s.to_dict("records")

# 5. completion rate by genre (barh) -------------------------------------
c = run("completion_by_genre")
fig, ax = plt.subplots(figsize=(7, 4.5))
ax.barh(c["genre"][::-1], c["completion_pct"][::-1], color="#4C72B0")
for i, v in enumerate(c["completion_pct"][::-1]):
    ax.text(v + 0.3, i, f"{v:.0f}%", va="center", fontsize=10, weight="bold")
ax.set_xlabel("Completion rate (%)")
ax.set_xlim(0, max(c["completion_pct"]) * 1.15)
ax.set_title("Track Completion Rate by Genre")
ax.grid(axis="y")
save(fig, "g5_completion_by_genre")
summary["completion_by_genre"] = c.to_dict("records")

# 6. long-tail popularity curve (the 'hits vs catalog' story) ------------
pop = pd.read_sql_query(
    "SELECT plays FROM v_track_play_counts ORDER BY plays DESC", con)
pop["rank"] = range(1, len(pop) + 1)
pop["cum_pct"] = pop["plays"].cumsum() / pop["plays"].sum() * 100
fig, ax = plt.subplots(figsize=(8, 4.5))
ax.plot(pop["rank"], pop["cum_pct"], color=ACCENT, linewidth=2.5)
top10 = int(len(pop) * 0.10)
share_top10 = pop.loc[pop["rank"] <= top10, "plays"].sum() / pop["plays"].sum() * 100
ax.axvline(top10, color="#DD5144", linestyle="--", linewidth=1.3)
ax.text(top10 * 1.05, 40, f"Top 10% of tracks\n= {share_top10:.0f}% of all plays",
        color="#DD5144", fontsize=10, weight="bold")
ax.set_xlabel("Track rank (most to least played)")
ax.set_ylabel("Cumulative % of plays")
ax.set_title("The Long Tail: A Few Hits Dominate")
save(fig, "g6_long_tail")
summary["top10pct_play_share"] = round(float(share_top10), 1)

# 7. extra tabular insights (no chart) -----------------------------------
run("power_listeners")
run("artist_rank_within_genre")
run("top_artists")

# ---- headline metrics ---------------------------------------------------
summary["totals"] = {
    "users": con.execute("SELECT COUNT(*) FROM users").fetchone()[0],
    "artists": con.execute("SELECT COUNT(*) FROM artists").fetchone()[0],
    "tracks": con.execute("SELECT COUNT(*) FROM tracks").fetchone()[0],
    "listens": con.execute("SELECT COUNT(*) FROM listens").fetchone()[0],
    "playlists": con.execute("SELECT COUNT(*) FROM playlists").fetchone()[0],
}
summary["overall_completion"] = round(
    con.execute("SELECT 100.0*SUM(completed)/COUNT(*) FROM listens").fetchone()[0], 1)

con.close()
with open("analytics_summary.json", "w") as f:
    json.dump(summary, f, indent=2)
print("\nWrote analytics_summary.json")
