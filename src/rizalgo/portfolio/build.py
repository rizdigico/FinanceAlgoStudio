"""Portfolio construction from validated components.

Default is equal risk, tilted by planning Sharpe and capped per correlation cluster. The
evidence favours simple weights out of sample, so anything cleverer has to beat this in purged
cross-validation before it is used.
"""

from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np
from scipy.cluster.hierarchy import fcluster, linkage
from scipy.spatial.distance import squareform

from rizalgo.core.types import Daily
from rizalgo.validation.evaluate import combine_daily


@dataclass
class Component:
    name: str
    daily: Daily
    planning_sharpe: float = 0.0
    grade: str = "C"


@dataclass
class Portfolio:
    names: list[str]
    multipliers: np.ndarray  # multiply each component's unit-size returns by this
    risk_weights: np.ndarray  # share of risk budget per component (sums to 1)
    clusters: np.ndarray
    daily: Daily
    stats: dict = field(default_factory=dict)


def align(components: list[Component]) -> tuple[np.ndarray, np.ndarray]:
    """Days and a T x N matrix of daily returns (zero where a component has no data)."""
    days = np.unique(np.concatenate([c.daily.day for c in components]))
    R = np.zeros((len(days), len(components)))
    for j, c in enumerate(components):
        R[np.searchsorted(days, c.daily.day), j] = c.daily.ret
    return days, R


def correlation(R: np.ndarray) -> np.ndarray:
    sd = R.std(axis=0, ddof=1)
    C = np.corrcoef(R, rowvar=False) if R.shape[1] > 1 else np.ones((1, 1))
    C = np.nan_to_num(np.atleast_2d(C), nan=0.0)
    np.fill_diagonal(C, 1.0)
    C[sd == 0, :] = 0.0
    C[:, sd == 0] = 0.0
    np.fill_diagonal(C, 1.0)
    return C


def clusters(C: np.ndarray, max_corr: float = 0.5) -> np.ndarray:
    """Group components whose return correlation exceeds ``max_corr`` (average linkage)."""
    n = C.shape[0]
    if n == 1:
        return np.zeros(1, dtype=int)
    D = np.sqrt(np.clip(0.5 * (1.0 - C), 0.0, 1.0))
    Z = linkage(squareform(D, checks=False), method="average")
    return fcluster(Z, t=float(np.sqrt(0.5 * (1.0 - max_corr))), criterion="distance") - 1


def stressed_correlation(C: np.ndarray, floor: float = 0.5) -> np.ndarray:
    """Correlations as they tend to look in a sell-off: nothing below ``floor``."""
    Cs = np.maximum(C, floor)
    np.fill_diagonal(Cs, 1.0)
    return Cs


def loss_stress_factor(risk_weights: np.ndarray, C: np.ndarray, floor: float = 0.5) -> float:
    """How much larger portfolio losses get if correlations rise to the stressed matrix.

    Passed to PropSim as ``loss_stress`` so breach probabilities are also judged under
    correlations that fail to diversify exactly when it matters.
    """
    w = np.asarray(risk_weights, float)
    base = float(w @ C @ w)
    stress = float(w @ stressed_correlation(C, floor) @ w)
    return float(np.sqrt(stress / base)) if base > 0 else 1.0


def build(
    components: list[Component],
    *,
    target_ann_vol: float = 0.10,
    tilt_by_sharpe: bool = True,
    max_cluster_share: float = 0.40,
    cluster_corr: float = 0.5,
    periods_per_year: float = 252.0,
) -> Portfolio:
    if not components:
        raise ValueError("no components")
    days, R = align(components)
    n = len(components)
    sd = R.std(axis=0, ddof=1)
    sd = np.where(sd > 0, sd, np.nan)
    C = correlation(R)
    labels = clusters(C, cluster_corr)

    w = np.ones(n)  # equal risk
    if tilt_by_sharpe:
        ps = np.array([max(c.planning_sharpe, 0.0) for c in components])
        if ps.sum() > 0:
            w = ps.copy()
    w = np.where(np.isnan(sd), 0.0, w)
    if w.sum() <= 0:
        raise ValueError("no component has usable returns and a positive planning Sharpe")
    w = w / w.sum()
    w = _cap_clusters(w, labels, max_cluster_share)

    # risk weights -> return multipliers, then scale the whole book to the volatility target
    mult = np.where(np.isnan(sd), 0.0, w / np.nan_to_num(sd, nan=1.0))
    port = R @ mult
    vol = port.std(ddof=1) * np.sqrt(periods_per_year)
    scale = target_ann_vol / vol if vol > 0 else 0.0
    mult = mult * scale
    daily = combine_daily([c.daily for c in components], weights=mult)
    ps = np.array([c.planning_sharpe for c in components])
    plan = _portfolio_sharpe(w, ps, C)
    plan_stress = _portfolio_sharpe(w, ps, stressed_correlation(C))
    r = daily.ret
    return Portfolio(
        names=[c.name for c in components],
        multipliers=mult,
        risk_weights=w,
        clusters=labels,
        daily=daily,
        stats={
            "n_components": n,
            "n_clusters": int(len(np.unique(labels))),
            "backtest_sharpe": float(r.mean() / r.std(ddof=1) * np.sqrt(periods_per_year))
            if r.std(ddof=1) > 0
            else 0.0,
            "planning_sharpe": plan,
            "planning_sharpe_stressed": plan_stress,
            "loss_stress_factor": loss_stress_factor(w, C),
            "avg_pairwise_corr": float((C.sum() - n) / (n * (n - 1))) if n > 1 else 0.0,
            "ann_vol": float(r.std(ddof=1) * np.sqrt(periods_per_year)),
        },
    )


def _portfolio_sharpe(w: np.ndarray, sharpes: np.ndarray, C: np.ndarray) -> float:
    den = float(np.sqrt(w @ C @ w))
    return float(w @ sharpes / den) if den > 0 else 0.0


def _cap_clusters(w: np.ndarray, labels: np.ndarray, cap: float) -> np.ndarray:
    """Limit each cluster's share of risk; excess is spread over the other clusters."""
    w = w.copy()
    ids = np.unique(labels)
    if len(ids) * cap < 1.0:  # the cap cannot be met with this few clusters
        cap = 1.0 / len(ids)
    for _ in range(20):
        tot = np.array([w[labels == k].sum() for k in ids])
        over = tot > cap + 1e-12
        if not over.any():
            break
        excess = float((tot[over] - cap).sum())
        for k in ids[over]:
            m = labels == k
            w[m] *= cap / w[m].sum()
        under = ~np.isin(labels, ids[over])
        if w[under].sum() <= 0:
            break
        w[under] *= 1.0 + excess / w[under].sum()
    return w / w.sum()


def marginal(book: list[Component], candidate: Component, **kw) -> dict:
    """What adding ``candidate`` does to the book (gate G7, portfolio half)."""
    before = build(book, **kw) if book else None
    after = build([*book, candidate], **kw)
    out = {
        "planning_sharpe_after": after.stats["planning_sharpe"],
        "planning_sharpe_stressed_after": after.stats["planning_sharpe_stressed"],
        "risk_weight": float(after.risk_weights[-1]),
        "cluster": int(after.clusters[-1]),
    }
    if before is not None:
        _, R = align([*book, candidate])
        pb = R[:, :-1] @ before.multipliers
        cb = np.corrcoef(pb, R[:, -1])[0, 1] if pb.std() > 0 and R[:, -1].std() > 0 else 0.0
        out.update(
            planning_sharpe_before=before.stats["planning_sharpe"],
            planning_sharpe_stressed_before=before.stats["planning_sharpe_stressed"],
            corr_to_book=float(cb),
            improves=after.stats["planning_sharpe_stressed"]
            > before.stats["planning_sharpe_stressed"],
        )
    else:
        out["improves"] = after.stats["planning_sharpe"] > 0
    return out
