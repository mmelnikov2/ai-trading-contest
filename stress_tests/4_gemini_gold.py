"""Step 4. Runs only the gold part of Gemini's strategy, on Dukascopy gold.
The S&P 500 and Nikkei parts need CFD price files that have no free copy here.

Run:  python stress_tests/4_gemini_gold.py
"""
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
s = (ROOT / "strategies" / "gemini.py").read_text(encoding="utf-8")
old = 'EQUITIES = ("US500", "JP225")'
if old not in s:
    raise SystemExit("gemini.py has changed")
file = HERE / "variants" / "gemini_gold.py"
file.parent.mkdir(exist_ok=True)
file.write_text(s.replace(old, "EQUITIES = ()"), encoding="utf-8")
for name, args in {"train": ["--to", "2021-01-01"], "unseen": ["--from", "2021-01-01", "--to", "2026-08-12"]}.items():
    r = subprocess.run([sys.executable, "-W", "ignore", str(ROOT / "judge.py"), "run", str(file), "--data",
                        str(HERE / "data"), "--no-log", "--out", str(HERE / "results" / name)] + args,
                       capture_output=True, text=True)
    if r.returncode:
        raise SystemExit(r.stdout + r.stderr)
    print(name, next(l for l in r.stdout.splitlines() if l.startswith("Result")))
