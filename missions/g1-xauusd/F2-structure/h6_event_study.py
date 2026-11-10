"""H6 descriptive event study (no strategy, no ledger): forward return after a displacement bar, in the displacement
direction (positive = continuation), minus the drift baseline (the unconditional mean forward return of ALL bars in the
same session x volatility cell, with the displacement's sign). t-statistics cluster by trading day. Discovery data only.
Cells examined: 2 timeframes x 2 horizons x (3 sessions x 3 vol terciles + 4 pooled rows)."""
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from runner import PROV  # noqa: E402
from rizalgo.features.rolling import atr  # noqa: E402
from rizalgo.features.sessions import KZ_LONDON, KZ_NY_AM, trading_day  # noqa: E402
from rizalgo.features.structure import displacement, vol_rank  # noqa: E402


def cluster_t(x, g):
    n = len(x)
    if n < 30:
        return float("nan")
    xb = x.mean()
    _, inv = np.unique(g, return_inverse=True)
    s = np.bincount(inv, weights=x - xb)
    se = np.sqrt((s**2).sum()) / n
    return float(xb / se) if se > 0 else float("nan")


rows = []
for tf, hz in (("5m", (12, 48)), ("15m", (4, 16))):
    b = PROV.dev("XAUUSD", tf).bars
    h, l, c, o = b.mid_h, b.mid_l, b.mid_c, b.mid_o
    a = atr(h, l, c, 14)
    d = displacement(o, h, l, c, a, 1.5, 0.25)
    vr = vol_rank(a, 500)
    sess = np.where(KZ_LONDON.mask(b.ts), 0, np.where(KZ_NY_AM.mask(b.ts), 1, 2))
    vreg = np.where(vr <= 1 / 3, 0, np.where(vr <= 2 / 3, 1, 2))
    day = trading_day(b.ts)
    n = len(c)
    for H in hz:
        fwd = np.full(n, np.nan)
        ok = np.arange(n) + H < n
        idx = np.flatnonzero(ok)
        fwd[idx] = (c[idx + H] - c[idx]) / c[idx] * 1e4
        # forward window must stay inside the same trading day (no weekend/roll gaps)
        same = np.zeros(n, bool)
        same[idx] = day[idx + H] == day[idx]
        valid = same & np.isfinite(fwd) & np.isfinite(vr)
        for sname, sm in (("kz_london", sess == 0), ("kz_ny_am", sess == 1), ("other", sess == 2), ("all", sess >= 0)):
            for vname, vm in (("vol_low", vreg == 0), ("vol_mid", vreg == 1), ("vol_high", vreg == 2), ("vol_all", vreg >= 0)):
                cell = valid & sm & vm
                ev = cell & (d != 0)
                if ev.sum() < 30:
                    continue
                mu = fwd[cell].mean()
                x = d[ev] * (fwd[ev] - mu)
                rows.append((tf, H, sname, vname, int(ev.sum()), float(x.mean()), cluster_t(x, day[ev]),
                             float((d[ev] * fwd[ev]).mean())))

out = ["**H6 displacement: forward return in the displacement direction minus drift baseline (bps)**", "",
       "Displacement: range >= 1.5 x previous ATR(14), body in direction, close within 25% of the range of the extreme.",
       "Forward return from the close of the displacement bar to the close H bars later, same trading day. Positive = "
       "continuation. t clusters by trading day.", "",
       "| tf | H bars | session | vol regime | n | mean_bps (vs drift) | t | raw signed mean bps |", "|---|---|---|---|---|---|---|---|"]
for r in rows:
    out.append(f"| {r[0]} | {r[1]} | {r[2]} | {r[3]} | {r[4]:,} | {r[5]:.3f} | {r[6]:.2f} | {r[7]:.3f} |")
cells = [r for r in rows if r[2] != "all" and r[3] != "vol_all"]
ts = np.array([r[6] for r in cells])
out += ["", f"Cells (session x vol, excluding pooled rows): {len(cells)}; largest |t| = {np.nanmax(np.abs(ts)):.2f}; "
        f"for {len(cells)} independent cells E[max|t|] is about {np.sqrt(2*np.log(len(cells))):.1f}."]
(HERE / "results" / "h6_event_study.md").write_text("\n".join(out) + "\n")
print("\n".join(out))
