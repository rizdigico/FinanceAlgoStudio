"""F5 sequence models (plan D): small 1-D CNN / GRU on windows of normalised bars.  PyTorch, CPU.

Windows end at the decision bar.  Channels per bar (all trailing, scaled by the trailing 20-day
per-bar volatility): log return, log range, log body (close/open), tick volume relative to its
96-bar mean, EURUSD return, US500 return.  Two static inputs: sin / cos of the New York hour.

Tasks
  F5Seq (strategy, "dir"): next-H-bar direction on a decision lattice, most confident decisions only.
  event_scores_seq ("meta"): probability that the continuation of a break event ends profitable,
      with the same event set and walk-forward protocol as plan A.

Walk-forward: calendar refits; training rows only if their label window ended before the refit
(purge); the LAST 15% of the training rows (in time, with a purge gap) are a validation slice for
early stopping; the model of a refit is then frozen for the period it predicts.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE))
import f5lib as F  # noqa: E402

from rizalgo.core.types import FREQ_SECONDS, NS_PER_DAY, NS_PER_SEC, BarData, Signals  # noqa: E402
from rizalgo.features.rolling import log_returns, rolling_std  # noqa: E402
from rizalgo.features.sessions import NY, local_clock  # noqa: E402
from rizalgo.strategies.base import (  # noqa: E402
    Context,
    Strategy,
    hold_direction,
    positions_to_signals,
    vol_target_units,
)

SIGNED = np.array([1, 0, 1, 0, 1, 1], bool)  # channels that flip sign with the trade direction
NCH = 6


def channels(bars: BarData, aux: dict) -> np.ndarray:
    n = len(bars)
    bpd = 86400 // FREQ_SECONDS[bars.freq]
    o, h, l, c = bars.mid_o, bars.mid_h, bars.mid_l, bars.mid_c
    r = log_returns(c)
    sd = rolling_std(r, bpd * 20)
    with np.errstate(all="ignore"):
        ch = [r / sd, np.log(h / l) / sd, np.log(c / o) / sd]
        vol = bars.volume.astype(float)
        vm = np.convolve(vol, np.ones(96) / 96, mode="full")[:n]
        ch.append(np.log1p(vol) - np.log1p(vm))
        for key in ("eur_c", "spx_c"):
            xc = F._ffill(np.asarray(aux[key], float))
            ch.append(F._lag_ret(xc, 1) / sd)
    X = np.column_stack(ch)
    X = np.clip(np.nan_to_num(X, nan=0.0, posinf=0.0, neginf=0.0), -6.0, 6.0)
    X[~np.isfinite(sd)] = 0.0
    return X.astype(np.float32)


def static_feats(bars: BarData) -> np.ndarray:
    bn = int(FREQ_SECONDS[bars.freq] * NS_PER_SEC)
    hc = local_clock(bars.ts + bn, NY)[0]
    a = hc / 24.0 * 2 * np.pi
    return np.column_stack([np.sin(a), np.cos(a)]).astype(np.float32)


def _build_net(arch: str, width: int, drop: float):
    import torch.nn as nn

    class CNN(nn.Module):
        def __init__(self):
            super().__init__()
            self.c1 = nn.Conv1d(NCH, width, 5, padding=2)
            self.c2 = nn.Conv1d(width, width, 5, stride=2, padding=2)
            self.act = nn.ReLU()
            self.head = nn.Sequential(nn.Linear(2 * width + 2, 16), nn.ReLU(), nn.Dropout(drop),
                                      nn.Linear(16, 1))

        def forward(self, x, s):  # x: B, L, C
            import torch

            z = self.act(self.c1(x.transpose(1, 2)))
            z = self.act(self.c2(z))
            z = torch.cat([z.mean(-1), z.amax(-1), s], 1)
            return self.head(z).squeeze(-1)

    class GRU(nn.Module):
        def __init__(self):
            super().__init__()
            self.g = nn.GRU(NCH, width, batch_first=True)
            self.head = nn.Sequential(nn.Linear(width + 2, 16), nn.ReLU(), nn.Dropout(drop),
                                      nn.Linear(16, 1))

        def forward(self, x, s):
            import torch

            _, hN = self.g(x)
            return self.head(torch.cat([hN[-1], s], 1)).squeeze(-1)

    return CNN() if arch == "cnn" else GRU()


def _gather(chan, stat, idx, L, flip=None):
    """Batch of windows ending at bar idx (inclusive); optional per-row direction flip."""
    ar = idx[:, None] + np.arange(-L + 1, 1)[None, :]
    w = chan[np.maximum(ar, 0)]  # B, L, C
    w[ar < 0] = 0.0
    if flip is not None:
        w = w * np.where(SIGNED[None, None, :], flip[:, None, None].astype(np.float32), 1.0).astype(np.float32)
    return w, stat[idx]


def fit_predict(chan, stat, tr_idx, tr_y, tr_flip, pr_idx, pr_flip, p, seed):
    """Train on windows ending at tr_idx (time ordered) with early stopping on the last 15%;
    predict P(y = 1) at pr_idx."""
    import torch
    import torch.nn as nn

    torch.set_num_threads(2)
    torch.manual_seed(seed)
    rng = np.random.default_rng(seed)
    L = int(p["L"])
    n = len(tr_idx)
    nv = max(200, int(0.15 * n))
    gap = int(p.get("val_gap", 8))
    tr_part = np.arange(0, n - nv - gap)
    va_part = np.arange(n - nv, n)
    net = _build_net(p["arch"], int(p["width"]), float(p["dropout"]))
    opt = torch.optim.AdamW(net.parameters(), lr=float(p["lr"]), weight_decay=float(p["wd"]))
    lossf = nn.BCEWithLogitsLoss()
    bs = int(p["batch"])

    def batch(ix, tr_mode):
        w, s = _gather(chan, stat, tr_idx[ix], L, None if tr_flip is None else tr_flip[ix])
        return (torch.from_numpy(w), torch.from_numpy(s),
                torch.from_numpy(tr_y[ix].astype(np.float32)))

    best, best_state, bad = np.inf, None, 0
    for ep in range(int(p["epochs"])):
        net.train()
        perm = rng.permutation(tr_part)
        for k in range(0, len(perm), bs):
            xb, sb, yb = batch(perm[k : k + bs], True)
            opt.zero_grad()
            loss = lossf(net(xb, sb), yb)
            loss.backward()
            opt.step()
        net.eval()
        with torch.no_grad():
            tot = 0.0
            for k in range(0, len(va_part), 2048):
                xb, sb, yb = batch(va_part[k : k + 2048], False)
                tot += float(lossf(net(xb, sb), yb)) * len(yb)
            v = tot / len(va_part)
        if v < best - 1e-5:
            best, bad = v, 0
            best_state = {k_: t.clone() for k_, t in net.state_dict().items()}
        else:
            bad += 1
            if bad >= int(p["patience"]):
                break
    net.load_state_dict(best_state)
    net.eval()
    out = np.empty(len(pr_idx), np.float32)
    with torch.no_grad():
        for k in range(0, len(pr_idx), 4096):
            ix = pr_idx[k : k + 4096]
            w, s = _gather(chan, stat, ix, L, None if pr_flip is None else pr_flip[k : k + 4096])
            out[k : k + 4096] = torch.sigmoid(net(torch.from_numpy(w), torch.from_numpy(s))).numpy()
    return out


SEQ_DEFAULTS = {"arch": "cnn", "L": 64, "width": 16, "dropout": 0.3, "lr": 2e-3, "wd": 1e-3,
                "batch": 512, "epochs": 8, "patience": 2, "seed": 7}


# ---------------------------------------------------------------------------------- meta task
def event_scores_seq(E, bars, aux, p):
    """Walk-forward CNN / GRU score = P(continuation trade profitable) at each event."""
    chan = channels(bars, aux)
    stat = static_feats(bars)
    pp = {**SEQ_DEFAULTS, **{k: p[k] for k in SEQ_DEFAULTS if k in p}}
    months = int(p["retrain_months"])
    pid = F._period_id(E.ts, months)
    start_ns = int(np.datetime64(p["pred_start"], "ns").astype(np.int64))
    ok = np.isfinite(E.R)
    y = (E.R > 0).astype(np.float32)
    scores = np.full(len(E.idx), np.nan)
    for q_ in np.unique(pid):
        t_fit = F._period_start_ns(int(q_), months)
        if t_fit < start_ns - months * 31 * NS_PER_DAY:
            continue
        use = np.flatnonzero(pid == q_)
        tr = np.flatnonzero((E.label_end < t_fit) & ok)
        if len(tr) < int(p["min_train"]):
            continue
        yt = y[tr]
        if p.get("shuffle_seed") is not None:
            yt = np.random.default_rng([int(p["shuffle_seed"]), int(q_)]).permutation(yt)
        scores[use] = fit_predict(chan, stat, E.idx[tr], yt, E.dir[tr].astype(np.float32),
                                  E.idx[use], E.dir[use].astype(np.float32), pp, int(pp["seed"]))
    return scores


# ---------------------------------------------------------------------------------- dir task
class F5Seq(Strategy):
    name = "f5_seq"
    fitted = True
    defaults = {
        "H": 4, "top_frac": 0.2, "hist_n": 600, "min_hist": 100, "train_stride": 2,
        "retrain_months": 3, "min_train": 6000, "pred_start": "2017-01-01", "ann_vol": 0.10,
        "shuffle_seed": None, **SEQ_DEFAULTS,
    }  # fmt: skip
    grid = None
    tunable: list[str] = []

    def decisions(self, bars: BarData, aux: dict, p: dict):
        n = len(bars)
        H = int(p["H"])
        chan = channels(bars, aux)
        stat = static_feats(bars)
        bn = int(FREQ_SECONDS[bars.freq] * NS_PER_SEC)
        lo = np.log(bars.mid_o)
        slot = bars.ts // (H * bn)
        first = np.ones(n, bool)
        first[1:] = slot[1:] != slot[:-1]
        dec = np.flatnonzero(first)
        rows = np.arange(int(p["L"]), n, max(1, int(p["train_stride"])))
        end = rows + 1 + H
        k = end < n
        rows, end = rows[k], end[k]
        y = (lo[end] > lo[rows + 1]).astype(np.float32)
        row_end_ts = bars.ts[end] + bn
        months = int(p["retrain_months"])
        pid = F._period_id(bars.ts[dec], months)
        start_ns = int(np.datetime64(p["pred_start"], "ns").astype(np.int64))
        score = np.full(len(dec), np.nan)
        for q_ in np.unique(pid):
            t_fit = F._period_start_ns(int(q_), months)
            if t_fit < start_ns - months * 31 * NS_PER_DAY:
                continue
            tr = np.flatnonzero(row_end_ts < t_fit)
            if len(tr) < int(p["min_train"]):
                continue
            yt = y[tr]
            if p["shuffle_seed"] is not None:
                yt = np.random.default_rng([int(p["shuffle_seed"]), int(q_)]).permutation(yt)
            use = np.flatnonzero(pid == q_)
            score[use] = fit_predict(chan, stat, rows[tr], yt, None, dec[use], None, p,
                                     int(p["seed"])) - 0.5
        take = np.zeros(len(dec), bool)
        hist: list[float] = []
        tf, hn, mh = float(p["top_frac"]), int(p["hist_n"]), int(p["min_hist"])
        in_pred = bars.ts[dec] >= start_ns
        for i in range(len(dec)):
            s = score[i]
            if not np.isfinite(s):
                continue
            if len(hist) >= mh and in_pred[i] and abs(s) >= np.quantile(hist[-hn:], 1 - tf):
                take[i] = True
            hist.append(abs(float(s)))
        return dec, score, np.where(take, np.sign(score), 0.0)

    def signals(self, bars: BarData, params: dict, ctx: Context) -> Signals:
        n = len(bars)
        key = (F._bars_key(bars), json.dumps(params, sort_keys=True, default=str))
        cache = F._SC_CACHE
        if ("seq", key) not in cache:
            cache[("seq", key)] = self.decisions(bars, ctx.aux, params)
        dec, score, side = cache[("seq", key)]
        bn = int(FREQ_SECONDS[bars.freq] * NS_PER_SEC)
        nxt = local_clock(bars.ts + bn, NY)[0]
        blocked = (nxt >= 17.0) & (nxt < 19.0)
        s_dec = side.copy()
        s_dec[blocked[dec]] = np.nan
        d = np.full(n, np.nan)
        d[dec] = s_dec
        idx = np.where(np.isfinite(d), np.arange(n), -1)
        np.maximum.accumulate(idx, out=idx)
        d = np.where(idx >= 0, d[np.maximum(idx, 0)], 0.0)
        units = vol_target_units(bars, ctx, params["ann_vol"])
        return positions_to_signals(hold_direction(d, units))
