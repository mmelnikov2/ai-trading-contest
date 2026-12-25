"""Step 3. The raw edge of each of Claude's trades, in basis points (0.01%) per trade, BEFORE costs and stop loss.
Costs in the contest are about 0.4 basis points. t above 2 means "probably not luck".

Run:  python stress_tests/3_edge_by_trade.py
"""
from pathlib import Path

import numpy as np
import pandas as pd

DATA = Path(__file__).resolve().parent / "data"
DATES = {5, 10, 15, 20, 25, 30}
opens = {}
for pair in ("EURUSD", "USDJPY"):
    d = pd.read_csv(DATA / f"{pair}_M5.csv", usecols=["time", "open"])
    opens[pair] = pd.Series(d.open.values, index=pd.to_datetime(d.time, utc=True))


def moves(pair, zone, start, end, side):
    """The move from minute `start` to minute `end` of every local weekday."""
    o = opens[pair].copy()
    o.index = o.index.tz_convert(zone)
    minute = o.index.hour * 60 + o.index.minute
    a, b = o[minute == start], o[minute == end]
    a.index, b.index = a.index.date, b.index.date
    r = (side * 1e4 * np.log(b / a)).dropna()
    r.index = pd.to_datetime(r.index)
    return r[r.index.weekday < 5]


def payday(d):
    day = pd.Timedelta(days=1)
    return d.day in DATES or (d.weekday() == 4 and ((d + day).day in DATES or (d + 2 * day).day in DATES))


def show(r):
    return f"{r.mean():+.2f} (t {r.mean() / r.std() * len(r) ** 0.5:+.1f}, n {len(r)})"


PERIODS = {"2012-2020": ("2012", "2020"), "2021-2026": ("2021", "2026"), "2023-2026": ("2023", "2026")}
for name, args in {"yen_buy": ("USDJPY", "Asia/Tokyo", 570, 595, 1),
                   "yen_short": ("USDJPY", "Asia/Tokyo", 595, 630, -1),
                   "euro_short": ("EURUSD", "Europe/London", 540, 780, -1)}.items():
    r = moves(*args)
    print("\n" + name)
    if name != "euro_short":
        pay = np.array([payday(d) for d in r.index])
        for label, (a, b) in PERIODS.items():
            print(f"  {label}  paydays {show(r[pay].loc[a:b])}   other days {show(r[~pay].loc[a:b])}")
        r = r[pay]
    else:
        for label, (a, b) in PERIODS.items():
            print(f"  {label}  every weekday {show(r.loc[a:b])}")
    print("  by year:", r.groupby(r.index.year).mean().round(2).to_dict())

print("\nPlacebo: short EURUSD for 4 hours, by London start hour (the strategy uses 9)")
for h in range(0, 20):
    r = moves("EURUSD", "Europe/London", h * 60, h * 60 + 240, -1)
    print(f"  {h:02}:00  2012-2020 {show(r.loc['2012':'2020'])}   2021-2026 {show(r.loc['2021':'2026'])}")
