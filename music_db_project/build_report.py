"""
build_report.py
===============
Builds a single self-contained HTML report (charts embedded as base64)
summarizing the database and its analytics.

Run:  python build_report.py
Out:  music_report.html
"""

import base64
import json
from pathlib import Path

s = json.load(open("analytics_summary.json"))
tot = s["totals"]


def img(name):
    data = base64.b64encode(Path(f"charts/{name}.png").read_bytes()).decode()
    return f'<img src="data:image/png;base64,{data}" loading="lazy">'


def rows(records, cols, fmts=None):
    fmts = fmts or {}
    out = ""
    for r in records:
        cells = "".join(f"<td>{fmts.get(c, str)(r[c])}</td>" for c in cols)
        out += f"<tr>{cells}</tr>"
    return out


top_tracks_rows = rows(
    s["top_tracks"][:8], ["track", "artist", "genre", "plays"],
    {"plays": lambda v: f"{v:,}"})
sub_rows = rows(
    s["subscription_engagement"],
    ["subscription", "users", "plays", "plays_per_user"],
    {"users": lambda v: f"{v:,}", "plays": lambda v: f"{v:,}"})

HTML = f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Music Streaming Analytics — SQL + Python</title>
<style>
 :root{{--ink:#16161a;--muted:#6b7280;--line:#e7e7ec;--bg:#0f1115;--accent:#1DB954;--card:#fff;}}
 *{{box-sizing:border-box;}}
 body{{margin:0;font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,Helvetica,Arial,sans-serif;color:var(--ink);background:#f5f6f8;line-height:1.6;}}
 .hero{{background:linear-gradient(135deg,#0f1115,#1e2330 60%,#1DB954);color:#fff;padding:64px 24px 58px;text-align:center;}}
 .hero h1{{margin:0 0 10px;font-size:2.5rem;letter-spacing:-.5px;}}
 .hero p{{max-width:680px;margin:0 auto;opacity:.9;font-size:1.06rem;}}
 .tag{{display:inline-block;background:rgba(29,185,84,.2);border:1px solid rgba(29,185,84,.5);padding:5px 14px;border-radius:999px;font-size:.78rem;letter-spacing:.5px;text-transform:uppercase;margin-bottom:18px;}}
 .wrap{{max-width:980px;margin:0 auto;padding:0 24px 64px;}}
 .kpis{{display:grid;grid-template-columns:repeat(5,1fr);gap:14px;margin:-34px 0 32px;}}
 .kpi{{background:var(--card);border:1px solid var(--line);border-radius:14px;padding:18px 12px;text-align:center;box-shadow:0 4px 18px rgba(15,20,40,.07);}}
 .kpi .v{{font-size:1.5rem;font-weight:700;color:var(--accent);}}
 .kpi .l{{font-size:.72rem;color:var(--muted);text-transform:uppercase;letter-spacing:.3px;}}
 section{{background:var(--card);border:1px solid var(--line);border-radius:16px;padding:30px;margin:22px 0;box-shadow:0 2px 10px rgba(15,20,40,.04);}}
 h2{{font-size:1.35rem;margin:0 0 4px;}} .sub{{color:var(--muted);margin:0 0 20px;font-size:.95rem;}}
 img{{width:100%;height:auto;border-radius:10px;border:1px solid var(--line);}}
 .grid2{{display:grid;grid-template-columns:1fr 1fr;gap:20px;align-items:start;}}
 table{{width:100%;border-collapse:collapse;font-size:.92rem;}}
 th,td{{padding:10px 12px;border-bottom:1px solid var(--line);text-align:left;}}
 th{{background:#f0f2f5;font-size:.78rem;text-transform:uppercase;letter-spacing:.3px;color:#41506e;}}
 td:last-child,th:last-child{{text-align:right;}}
 pre{{background:#0f1115;color:#e6e6e6;border-radius:10px;padding:16px 18px;overflow:auto;font-size:.82rem;line-height:1.5;}}
 .pill{{display:inline-block;background:#eef6f0;color:#0c7a39;border:1px solid #cde8d6;border-radius:6px;padding:1px 8px;font-size:.8rem;margin:2px;}}
 .callout{{display:flex;gap:14px;padding:16px 18px;border-radius:12px;background:#eef6f0;border:1px solid #cde8d6;margin:14px 0;}}
 .footer{{text-align:center;color:var(--muted);font-size:.84rem;padding:28px 24px;}}
 code{{background:#eef1f6;padding:1px 7px;border-radius:6px;font-size:.85rem;}}
 @media(max-width:760px){{.kpis{{grid-template-columns:repeat(2,1fr);}}.grid2{{grid-template-columns:1fr;}}.hero h1{{font-size:1.9rem;}}}}
</style></head>
<body>
 <div class="hero">
   <div class="tag">SQLite · SQL · Python · pandas</div>
   <h1>Music Streaming Analytics</h1>
   <p>A relational database and analytics stack — normalized schema, {tot['listens']:,}
      synthetic listening events, an analytical SQL query library, charts, and a
      query CLI — all reproducible from one command.</p>
 </div>
 <div class="wrap">
   <div class="kpis">
     <div class="kpi"><div class="v">{tot['users']:,}</div><div class="l">Users</div></div>
     <div class="kpi"><div class="v">{tot['artists']:,}</div><div class="l">Artists</div></div>
     <div class="kpi"><div class="v">{tot['tracks']:,}</div><div class="l">Tracks</div></div>
     <div class="kpi"><div class="v">{tot['listens']:,}</div><div class="l">Listens</div></div>
     <div class="kpi"><div class="v">{s['overall_completion']:.0f}%</div><div class="l">Completion</div></div>
   </div>

   <section>
     <h2>1 · The data model</h2>
     <p class="sub">Seven tables in third normal form, linked by foreign keys</p>
     <p>Customers stream tracks that belong to albums by artists; users build playlists,
        and every play is recorded in a <code>listens</code> fact table. The schema enforces
        referential integrity with foreign keys, uses <code>CHECK</code> constraints on
        enumerated fields, and adds indexes on every hot query path plus two reporting views.</p>
     <pre>users ─┐
       ├──&lt; playlists ──&lt; playlist_tracks &gt;── tracks &gt;── albums &gt;── artists
       └──&lt; listens &gt;─────────────────────────────┘   (fact table: {tot['listens']:,} rows)</pre>
     <p>
       <span class="pill">PRIMARY KEY</span><span class="pill">FOREIGN KEY</span>
       <span class="pill">CHECK constraints</span><span class="pill">6 indexes</span>
       <span class="pill">2 views</span><span class="pill">window functions</span>
       <span class="pill">CTEs</span>
     </p>
   </section>

   <section>
     <h2>2 · What people listen to</h2>
     <p class="sub">Genre mix and the most-played tracks</p>
     <div class="grid2"><div>{img('g1_genre_share')}</div><div>{img('g2_top_tracks')}</div></div>
     <table><thead><tr><th>Track</th><th>Artist</th><th>Genre</th><th>Plays</th></tr></thead>
       <tbody>{top_tracks_rows}</tbody></table>
   </section>

   <section>
     <h2>3 · The long tail</h2>
     <p class="sub">A classic streaming dynamic — a small slice of the catalog drives most plays</p>
     {img('g6_long_tail')}
     <div class="callout"><div>&#127911;</div><div>
       <b>The top 10% of tracks account for {s['top10pct_play_share']:.0f}% of all plays.</b>
       This long-tail shape is exactly what real catalogs show, and it's why recommendation
       and discovery features matter so much for the remaining catalog.</div></div>
   </section>

   <section>
     <h2>4 · Engagement &amp; behavior</h2>
     <p class="sub">How listening varies by tier, time, and genre</p>
     <div class="grid2"><div>{img('g3_plays_by_day')}</div><div>{img('g4_subscription_engagement')}</div></div>
     <table><thead><tr><th>Subscription</th><th>Users</th><th>Plays</th><th>Plays / user</th></tr></thead>
       <tbody>{sub_rows}</tbody></table>
     <div style="margin-top:20px">{img('g5_completion_by_genre')}</div>
   </section>

   <section>
     <h2>5 · Query it yourself</h2>
     <p class="sub">A parameterized CLI sits on top of the same database</p>
     <pre>$ python cli.py top-tracks --genre Rock --limit 5
$ python cli.py artist "Cosmic City"
$ python cli.py user 42
$ python cli.py search velvet
$ python cli.py stats</pre>
     <p>The analytics layer also showcases advanced SQL — <code>RANK() OVER (PARTITION BY genre)</code>
        to rank artists within their genre, and CTEs with <code>ROW_NUMBER()</code> to find each
        power-listener's #1 genre.</p>
   </section>

   <div class="footer">
     Built with Python · sqlite3 · pandas · matplotlib · Reproducible via
     <code>python run_all.py</code> · Synthetic data, seeded for exact reproduction.
   </div>
 </div>
</body></html>"""

Path("music_report.html").write_text(HTML, encoding="utf-8")
print(f"Wrote music_report.html ({len(HTML)/1024:.0f} KB, charts embedded)")
