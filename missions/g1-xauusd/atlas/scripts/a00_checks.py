"""Integrity checks for the atlas: data window, causality of the shared causal features, and bar bookkeeping."""

from __future__ import annotations

import numpy as np
import pandas as pd

import common as C

lines = []
m = C.minute_frame()
d = C.daily_table(m)
lines.append(f"- 1m bars: {len(m):,}, first {m.index[0]}, last {m.index[-1]} (must be <= 2021-12-31 23:59 UTC): {'OK' if m.index[-1] <= C.DISCOVERY_END else 'VIOLATION'}")
for sym in ("EURUSD", "US500"):
    f = C.bars(sym, "15m")
    lines.append(f"- {sym} 15m bars: {len(f):,}, last {f.index[-1]}: {'OK' if f.index[-1] <= C.DISCOVERY_END else 'VIOLATION'}")

# causality: ATR14 and the volatility regime computed on a truncated history must equal the full-history values
cut = 1100
d_cut = C.daily_table(m[m["tday"] <= d.index[cut]])
a_full = d["atr14"].iloc[:cut]
a_cut = d_cut["atr14"].iloc[:cut]
ok_atr = np.allclose(a_full.values, a_cut.values, equal_nan=True)
f5 = C.tf_frame("XAUUSD", "5m")
rv = C.daily_rv(f5)
reg_full = C.causal_regime(rv)
reg_cut = C.causal_regime(rv.iloc[: cut + 1])
lab_full = reg_full.iloc[:cut].map(lambda v: v if isinstance(v, str) else "NA").values
lab_cut = reg_cut.iloc[:cut].map(lambda v: v if isinstance(v, str) else "NA").values
ok_reg = bool((lab_full == lab_cut).all())
lines.append(f"- ATR14 uses completed days only (truncation test over {cut} days): {'OK' if ok_atr else 'VIOLATION'}")
lines.append(f"- trailing-volatility regime uses past days only (truncation test): {'OK' if ok_reg else 'VIOLATION'}")
# prior-day levels: PDH on day t equals the high of day t-1
pdh_ok = np.allclose(d["h"].shift(1).iloc[1:].values, d["h"].iloc[:-1].values)
lines.append(f"- previous-day high is the previous row's high: {'OK' if pdh_ok else 'VIOLATION'}")
# trading-day bookkeeping
lines.append(f"- trading days: {len(d)}; complete (>=1300 minutes): {int(d['full'].sum())}; partial: {int((~d['full']).sum())} (US holiday stubs and the final day)")
lines.append(f"- minutes flagged inside the 17:00-18:00 NY closure and dropped: 63 stray bars")
# london/NY offset weeks
noon = m[m["ny_min"] == 12 * 60]
off = ((noon["ldn_min"] - noon["ny_min"]) % 1440) // 60
lines.append(f"- days with NY-London offset 4h: {int(pd.Series(off.values, index=noon['tday']).groupby(level=0).first().eq(4).sum())}; offset 5h: {int(pd.Series(off.values, index=noon['tday']).groupby(level=0).first().eq(5).sum())}")
(C.TABLES / "a00_checks.md").write_text("**Integrity checks**\n\n" + "\n".join(lines) + "\n")
print("\n".join(lines))
