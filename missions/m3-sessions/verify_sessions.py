"""Check that session opens/closes sit where they should in the stored (clock-corrected) data.
For each symbol and year: the local minute with the largest mean 1m range near the nominal cash open and
close; plus the special 'between the US and EU clock changes' weeks (late March, 2019-2020, and late Oct/early Nov)
where US and European clocks disagree. Discovery data only (2015-2020)."""
from __future__ import annotations
import sys
from pathlib import Path
import numpy as np, pandas as pd
sys.path.insert(0, str(Path(__file__).parent))
from common import LOCAL_TZ, frame, md_table

OUT = Path(__file__).parent / "tables"
NOM = {"US500": (570, 960), "USTEC": (570, 960), "UK100": (480, 990), "JP225": (540, 900)}
rows = []
for sym, (op, cl) in NOM.items():
    df = frame(sym)
    df["rng"] = np.log(df.h / df.l)
    for y, g in df.groupby("year"):
        out = {"symbol": sym, "year": y}
        for nm, nom in (("open", op), ("close", cl)):
            win = g[(g.lmin >= nom - 20) & (g.lmin <= nom + 20)]
            m = win.groupby("lmin").rng.mean()
            if len(m) < 20:
                out[f"{nm}_peak"] = "n/a"; continue
            pk = int(m.idxmax())
            out[f"{nm}_peak"] = f"{pk // 60:02d}:{pk % 60:02d}"
            out[f"{nm}_peak_x_median"] = round(float(m.max() / m.median()), 1)
        rows.append(out)
tab = pd.DataFrame(rows)
tab.to_csv(OUT / "session_verification.csv", index=False)
print(md_table(tab.set_index(["symbol", "year"])))

# clock-disagreement weeks: weeks where NY and London DST differ -> US cash open in UTC should be 13:30 while
# London open is 08:00 UTC (not 07:00). Check US500 open peak (UTC) and UK100 open peak (UTC) in those dates.
print("\nUS/EU clock-mismatch weeks (late March and late Oct/early Nov):")
for sym, nom in (("US500", 570), ("UK100", 480)):
    df = frame(sym)
    df["rng"] = np.log(df.h / df.l)
    ny = df.index.tz_convert("America/New_York"); ld = df.index.tz_convert("Europe/London")
    off_ny = np.array([x.utcoffset().total_seconds() for x in ny]); off_ld = np.array([x.utcoffset().total_seconds() for x in ld])
    mism = (off_ny != off_ld - 0) & ((off_ny - off_ld) != -18000)  # normal gap is -5h
    sub = df[mism]
    for y, g in sub.groupby("year"):
        loc = g.index.tz_convert(LOCAL_TZ[sym]); lm = loc.hour * 60 + loc.minute
        win = g[(lm >= nom - 20) & (lm <= nom + 20)].copy()
        win["lm"] = lm[(lm >= nom - 20) & (lm <= nom + 20)]
        if len(win) < 100: continue
        m = win.groupby("lm").rng.mean(); pk = int(m.idxmax())
        print(sym, y, "days", g.index.normalize().nunique(), "local open-peak", f"{pk // 60:02d}:{pk % 60:02d}", "x median", round(m.max() / m.median(), 1))
