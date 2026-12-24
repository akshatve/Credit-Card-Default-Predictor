"""Run every experiment, then the locked test, then draw the charts (~1-2 min)."""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
PY = [sys.executable, "-W", "ignore"]
scripts = sorted((ROOT / "experiments").glob("[1-6]_*.py"))

subprocess.run(PY + [scripts[0]], check=True, stdout=subprocess.DEVNULL)  # also fetches data
jobs = [(s, subprocess.Popen(PY + [s], stdout=subprocess.DEVNULL)) for s in scripts[1:5]]
for script, job in jobs:
    if job.wait():
        sys.exit(f"{script.name} failed")
    print("done", script.name)
subprocess.run(PY + [scripts[5]], check=True, stdout=subprocess.DEVNULL)
subprocess.run(PY + [ROOT / "make_charts.py"], check=True)
