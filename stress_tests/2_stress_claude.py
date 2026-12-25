"""Step 2. Runs Claude's strategy through judge.py with changed costs, timing, size and trades.

Run:  python stress_tests/2_stress_claude.py                (every test, a few minutes)
      python stress_tests/2_stress_claude.py yen_short      (only tests whose name contains "yen_short")
"""
import os
import subprocess
import sys
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
ROOT, DATA = HERE.parent, HERE / "data"
SRC = (ROOT / "strategies" / "claude.py").read_text(encoding="utf-8")
MARKETS = pd.read_csv(ROOT / "data" / "markets.csv")
PAIRS = ["USDJPY", "EURUSD"]

LINES = {n: next(l for l in SRC.splitlines(True) if l.startswith(f'    ("{n}"'))
         for n in ("yen_buy", "yen_short", "euro_short")}
OWN_SIZE = [("SIZE_TIMES = 2.26", "SIZE_TIMES = 1.0")]
NO_SWITCH = [("SWITCH = {False: 500, True: 140}", "SWITCH = {False: 10**9, True: 10**9}")]
LATE = [("(9, 30), (9, 55)", "(9, 35), (9, 55)"), ("(9, 55), (10, 30)", "(10, 0), (10, 30)"),
        ("(9, 0), (13, 0)", "(9, 5), (13, 0)")]


def only(name):
    return [(line, "") for n, line in LINES.items() if n != name]


# name: (spread multiple, commission multiple, extra pips per round trip, text changes in claude.py)
TESTS = {
    "baseline": (1, 1, 0, []),
    "commission_x2": (1, 2, 0, []),
    "all_costs_x2": (2, 2, 0, []),
    "slippage_0.5_pip": (1, 1, 0.5, []),
    "slippage_1.0_pip": (1, 1, 1.0, []),
    "slippage_1.5_pip": (1, 1, 1.5, []),
    "own_size": (1, 1, 0, OWN_SIZE),
    "own_size_slippage_0.5": (1, 1, 0.5, OWN_SIZE),
    "no_safety_switch": (1, 1, 0, NO_SWITCH),
    "entry_5_min_late": (1, 1, 0, LATE),
    "only_euro_short": (1, 1, 0, only("euro_short")),
    "only_yen_buy": (1, 1, 0, only("yen_buy")),
    "only_yen_short": (1, 1, 0, only("yen_short")),
    "only_yen_short_slip_0.5": (1, 1, 0.5, only("yen_short")),
    "only_yen_short_slip_1.0": (1, 1, 1.0, only("yen_short")),
    "only_yen_short_slip_1.5": (1, 1, 1.5, only("yen_short")),
    "only_yen_short_slip_2.0": (1, 1, 2.0, only("yen_short")),
}
PERIODS = {"train": ["--to", "2021-01-01"], "unseen": ["--from", "2021-01-01", "--to", "2026-08-12"]}


def swap(text, old, new):
    if old not in text:
        raise SystemExit(f"claude.py has changed, cannot find: {old!r}")
    return text.replace(old, new)


def prepare(name, spread, commission, slip, edits):
    """Writes a changed copy of the strategy, and a data folder with the same costs for the judge."""
    usd, eur, com = 0.001 * spread + 0.01 * slip, 0.00001 * spread + 0.0001 * slip, 3.5 * commission
    s = swap(SRC, 'SPREAD = {"USDJPY": 0.001, "EURUSD": 0.00001}', f'SPREAD = {{"USDJPY": {usd!r}, "EURUSD": {eur!r}}}')
    s = swap(s, "COMMISSION = 3.5 /", f"COMMISSION = {com!r} /")
    for old, new in edits:
        s = swap(s, old, new)
    file = HERE / "variants" / f"{name}.py"
    file.parent.mkdir(exist_ok=True)
    file.write_text(s, encoding="utf-8")
    folder = HERE / f"data_{name}"
    folder.mkdir(exist_ok=True)
    for f in ("EURUSD_M5.csv", "USDJPY_M5.csv", "fx_daily.csv"):
        (folder / f).unlink(missing_ok=True)
        os.link(DATA / f, folder / f)             # a hard link: takes no extra disk space
    m = MARKETS.copy()
    m.loc[m.market == "USDJPY", "spread_fixed"] = usd
    m.loc[m.market == "EURUSD", "spread_fixed"] = eur
    m.loc[m.market.isin(PAIRS), "commission_usd_per_lot"] = com
    m.to_csv(folder / "markets.csv", index=False)
    return file, folder


if not (DATA / "USDJPY_M5.csv").exists():
    raise SystemExit("Run 1_build_fx_data.py first.")
want = sys.argv[1] if len(sys.argv) > 1 else ""
print(f"{'test':26}{'period':8}{'end value':>11}{'a year':>9}{'max DD':>8}{'Calmar':>8}{'trades':>8}")
for name, spec in TESTS.items():
    if want not in name:
        continue
    file, folder = prepare(name, *spec)
    for period, args in PERIODS.items():
        out = HERE / "results" / period
        r = subprocess.run([sys.executable, "-W", "ignore", str(ROOT / "judge.py"), "run", str(file), "--data",
                            str(folder), "--no-log", "--out", str(out)] + args, capture_output=True, text=True)
        if r.returncode:
            raise SystemExit(r.stdout + r.stderr)
        result = next(l for l in r.stdout.splitlines() if l.startswith("Result")).split()
        trades = next(l for l in r.stdout.splitlines() if l.startswith("Trades")).split()[2]
        print(f"{name:26}{period:8}{result[4]:>11}{result[result.index('CAGR') + 1]:>9}"
              f"{result[result.index('drawdown') + 1]:>8}{result[result.index('Calmar') + 1]:>8}{trades:>8}", flush=True)
