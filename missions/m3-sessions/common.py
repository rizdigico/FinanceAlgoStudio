"""Shared helpers for the m3-sessions descriptive work (no trials, no engine)."""
from __future__ import annotations

import numpy as np
import pandas as pd

from rizalgo.data.store import load_bars

DISC_END = "2021-01-01"
LOCAL_TZ = {"US500": "America/New_York", "USTEC": "America/New_York", "UK100": "Europe/London",
            "JP225": "Asia/Tokyo", "DE40": "Europe/Berlin", "XAUUSD": "Europe/London",
            "EURUSD": "Europe/London"}


def frame(symbol: str, freq: str = "1m", start: str | None = None, end: str | None = DISC_END) -> pd.DataFrame:
    """Mid OHLC frame indexed by UTC bar-open time, plus local-time columns. Lockbox is sealed by the loader."""
    b = load_bars(symbol, freq, start=start, end=end)
    idx = pd.to_datetime(b.ts, unit="ns", utc=True)
    df = pd.DataFrame({"o": b.mid_o, "h": b.mid_h, "l": b.mid_l, "c": b.mid_c}, index=idx)
    loc = df.index.tz_convert(LOCAL_TZ[symbol])
    df["lhour"] = loc.hour + loc.minute / 60.0
    df["lmin"] = loc.hour * 60 + loc.minute
    df["ldate"] = loc.date
    df["wd"] = loc.dayofweek
    df["year"] = df.index.year
    return df


def md_table(df: pd.DataFrame) -> str:
    """Minimal DataFrame -> markdown (tabulate is not installed)."""
    d = df.copy()
    d.index = [str(i) if not isinstance(i, tuple) else " / ".join(map(str, i)) for i in d.index]
    cols = [d.index.name or ""] + [str(c) for c in d.columns]
    out = ["| " + " | ".join(cols) + " |", "|" + "---|" * len(cols)]
    for i, row in d.iterrows():
        cells = []
        for v in row.values:
            cells.append("" if (isinstance(v, float) and np.isnan(v)) or v is None else str(v))
        out.append("| " + " | ".join([str(i)] + cells) + " |")
    return "\n".join(out)
