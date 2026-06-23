"""
run_all.py
==========
One-command pipeline: build & seed DB -> run analytics + charts -> build report.

Run:  python run_all.py
"""
import subprocess
import sys

STEPS = [
    ("Building & seeding database", "build_db.py"),
    ("Running analytics + charts", "analytics.py"),
    ("Building HTML report", "build_report.py"),
]
for label, script in STEPS:
    print(f"\n{'='*60}\n{label}  ({script})\n{'='*60}")
    if subprocess.run([sys.executable, script]).returncode != 0:
        print(f"FAILED at {script}")
        sys.exit(1)
print("\nAll done. Open music_report.html  ·  try: python cli.py stats")
