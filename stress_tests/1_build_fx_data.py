"""Step 1. Downloads 1-minute Dukascopy bars from a public Hugging Face copy (about 350 MB)
and builds the files judge.py needs, in stress_tests/data/:
EURUSD_M5.csv, USDJPY_M5.csv, XAUUSD_D1.csv, fx_daily.csv, markets.csv

Run:  python stress_tests/1_build_fx_data.py
"""
import shutil
import urllib.request
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
RAW, OUT = HERE / "downloads", HERE / "data"
URL = ("https://huggingface.co/datasets/Rogendo/forex-dukas-copy/resolve/main/"
       "cache/{}_1min_20080101_20260812.parquet")
NY = "America/New_York"
AGG = dict(open="first", high="max", low="min", close="last", volume="sum")
FMT = "%Y-%m-%d %H:%M:%S"

RAW.mkdir(exist_ok=True)
OUT.mkdir(exist_ok=True)
closes = {}
for pair in ("EURUSD", "USDJPY", "XAUUSD"):
    f = RAW / f"{pair}.parquet"
    if not f.exists():
        print("downloading", pair)
        part = f.with_suffix(".part")
        urllib.request.urlretrieve(URL.format(pair), part)
        part.replace(f)
    d = pd.read_parquet(f).set_index("timestamp").sort_index()
    d = d[d.index >= ("2011-12-01" if pair == "XAUUSD" else "2012-01-01")]
    # Drop weekend bars: Friday 17:00 to Sunday 17:00 New York.
    ny = d.index.tz_convert(NY)
    closed = (ny.weekday == 5) | ((ny.weekday == 4) & (ny.hour >= 17)) | ((ny.weekday == 6) & (ny.hour < 17))
    d = d[~closed]
    # A trading day runs from 17:00 to 17:00 New York.
    day = (d.index.tz_convert(NY).tz_localize(None) + pd.Timedelta(hours=7)).normalize()
    daily = d.groupby(day).agg(AGG)
    daily = daily[daily.index.weekday < 5]
    closes[pair] = daily.close
    if pair == "XAUUSD":
        opens = (daily.index - pd.Timedelta(hours=7)).tz_localize(NY).tz_convert("UTC")
        daily.index = opens.strftime(FMT)
        daily.index.name = "time"
        daily.to_csv(OUT / "XAUUSD_D1.csv")
    else:
        m5 = d.resample("5min").agg(AGG).dropna(subset=["open"])
        m5.index = m5.index.strftime(FMT)
        m5.index.name = "time"
        m5.to_csv(OUT / f"{pair}_M5.csv")
    print(pair, "ready")

fx = pd.DataFrame(dict(EUR=closes["EURUSD"], JPY=1 / closes["USDJPY"])).dropna()
fx.index = fx.index.strftime("%Y-%m-%d")
fx.index.name = "date"
fx.to_csv(OUT / "fx_daily.csv")
shutil.copy(HERE.parent / "data" / "markets.csv", OUT / "markets.csv")
print("done:", OUT)
