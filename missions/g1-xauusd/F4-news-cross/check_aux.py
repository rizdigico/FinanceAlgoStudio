"""Spot checks of the aux alignment: value equals the other asset's last CLOSED bar, NaN inside the
EURUSD data gap (2020-10-23 .. 2020-11-15), and where the gap lies."""
import sys
import numpy as np
sys.path.insert(0, "/home/user/RizAlgoStudio/missions/g1-xauusd/F4-news-cross")
import f4lib as F

prov = F.provider()
for freq in ("5m", "15m", "1h"):
    md = prov.dev("XAUUSD", freq)
    b = md.bars
    e = prov.base.dev("EURUSD", freq).bars
    aux = md.aux["eur_c"]
    gb = F.bar_ns(freq)
    rng = np.random.default_rng(1)
    bad = 0
    for i in rng.integers(100, len(b) - 100, 3000):
        if np.isnan(aux[i]):
            continue
        close = b.ts[i] + gb
        j = np.searchsorted(e.ts + gb, close, side="right") - 1
        bad += int(aux[i] != e.mid_c[j])
    d = b.ts.astype("datetime64[ns]")
    gap = (d >= np.datetime64("2020-10-26")) & (d < np.datetime64("2020-11-13"))
    nan_in_gap = float(np.isnan(aux[gap]).mean())
    nan_total = float(np.isnan(aux).mean())
    # largest data gap in the EURUSD series itself
    et = e.ts
    gaps = np.diff(et)
    k = int(np.argmax(gaps))
    us = md.aux["us_c"]
    print(f"{freq}: mismatches vs last-closed-bar {bad}/3000; NaN share inside 2020-10-26..11-13 {nan_in_gap:.3f}; "
          f"NaN share overall eur {nan_total:.4f} us500 {float(np.isnan(us).mean()):.4f}; "
          f"largest EURUSD gap {np.datetime64(int(et[k]),'ns')} -> {np.datetime64(int(et[k+1]),'ns')}")
