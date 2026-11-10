"""The trial ledger: an append-only record of every configuration ever evaluated.

Selection bias cannot be corrected unless the number of things tried is known, so the count is
kept by the machinery, not by memory. Re-running an identical configuration on identical data is
not a new trial; anything else is.
"""

from __future__ import annotations

import hashlib
import json
import subprocess
import time
from functools import lru_cache
from pathlib import Path

import numpy as np

from rizalgo.core.config import registry_dir, repo_root
from rizalgo.core.types import Daily


@lru_cache(maxsize=1)
def code_commit() -> str:
    try:
        out = subprocess.run(
            ["git", "rev-parse", "--short", "HEAD"],
            cwd=repo_root(),
            capture_output=True,
            text=True,
            timeout=5,
        )
        return out.stdout.strip() or "uncommitted"
    except Exception:
        return "unknown"


def _canon(obj) -> str:
    def default(o):
        if isinstance(o, np.generic):
            return o.item()
        if isinstance(o, np.ndarray):
            return o.tolist()
        return str(o)

    return json.dumps(obj, sort_keys=True, default=default, separators=(",", ":"))


def trial_id(strategy: str, params: dict, symbols: list[str], freq: str, data_hash: str) -> str:
    key = _canon([strategy, params, sorted(symbols), freq, data_hash])
    return hashlib.sha256(key.encode()).hexdigest()[:16]


def config_hash(strategy: str, params: dict, symbols: list[str], freq: str) -> str:
    return hashlib.sha256(_canon([strategy, params, sorted(symbols), freq]).encode()).hexdigest()[
        :16
    ]


class Ledger:
    """Trials are stored as JSON lines; daily returns as one small .npz per trial.

    ``Ledger.memory()`` keeps everything in RAM (used by calibration and tests).
    """

    def __init__(self, root: Path | None = None, *, in_memory: bool = False):
        self.in_memory = in_memory
        self._rows: list[dict] = []
        self._ids: set[str] = set()
        self._returns: dict[str, tuple[np.ndarray, np.ndarray]] = {}
        if in_memory:
            self.root = None
            return
        self.root = Path(root) if root else registry_dir()
        self.path = self.root / "trials.jsonl"
        self.returns_dir = self.root / "returns"
        if self.path.exists():
            with open(self.path) as f:
                for line in f:
                    line = line.strip()
                    if line:
                        row = json.loads(line)
                        self._rows.append(row)
                        self._ids.add(row["trial_id"])

    @classmethod
    def memory(cls) -> Ledger:
        return cls(in_memory=True)

    # ------------------------------------------------------------------ writing
    def log(
        self,
        *,
        mission: str,
        strategy: str,
        params: dict,
        symbols: list[str],
        freq: str,
        data_hash: str,
        daily: Daily,
        n_trades: int,
        kind: str = "explore",  # explore | grid | promotion
        grid_id: str | None = None,
    ) -> str:
        tid = trial_id(strategy, params, symbols, freq, data_hash)
        if tid in self._ids:
            return tid
        r = daily.ret
        sd = float(r.std(ddof=1)) if len(r) > 1 else 0.0
        row = {
            "trial_id": tid,
            "ts": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            "mission": mission,
            "strategy": strategy,
            "params": json.loads(_canon(params)),
            "symbols": sorted(symbols),
            "freq": freq,
            "data_hash": data_hash,
            "code": code_commit() if not self.in_memory else "memory",
            "kind": kind,
            "grid_id": grid_id,
            "n_days": int(len(r)),
            "n_trades": int(n_trades),
            "sr_period": float(r.mean() / sd) if sd > 0 else 0.0,
            "mean_ret": float(r.mean()) if len(r) else 0.0,
        }
        self._rows.append(row)
        self._ids.add(tid)
        if self.in_memory:
            self._returns[tid] = (daily.day.copy(), r.copy())
        else:
            self.root.mkdir(parents=True, exist_ok=True)
            with open(self.path, "a") as f:
                f.write(json.dumps(row) + "\n")
            d = self.returns_dir / mission
            d.mkdir(parents=True, exist_ok=True)
            np.savez_compressed(d / f"{tid}.npz", day=daily.day, ret=r.astype(np.float32))
        return tid

    # ------------------------------------------------------------------ reading
    def trials(self, mission: str | None = None) -> list[dict]:
        if mission is None:
            return list(self._rows)
        return [r for r in self._rows if r["mission"] == mission]

    def count(self, mission: str) -> int:
        return len(self.trials(mission))

    def n_searches(self, mission: str) -> int:
        """Number of separate selection events: each grid counts once, each lone trial once."""
        rows = self.trials(mission)
        grids = {r["grid_id"] for r in rows if r.get("grid_id")}
        singles = sum(1 for r in rows if not r.get("grid_id"))
        return max(1, len(grids) + singles)

    def sharpe_values(self, mission: str) -> np.ndarray:
        return np.array([r["sr_period"] for r in self.trials(mission)], dtype=np.float64)

    def returns_matrix(self, mission: str, max_trials: int = 2000) -> np.ndarray | None:
        """T x N matrix of daily returns for the mission's trials, aligned on trading days."""
        rows = self.trials(mission)[-max_trials:]
        series = []
        for r in rows:
            got = self._load_returns(mission, r["trial_id"])
            if got is not None:
                series.append(got)
        if len(series) < 2:
            return None
        days = np.unique(np.concatenate([s[0] for s in series]))
        M = np.zeros((len(days), len(series)))
        for j, (d, ret) in enumerate(series):
            M[np.searchsorted(days, d), j] = ret
        return M

    def _load_returns(self, mission: str, tid: str):
        if self.in_memory:
            return self._returns.get(tid)
        p = self.returns_dir / mission / f"{tid}.npz"
        if not p.exists():
            return None
        z = np.load(p)
        return z["day"], z["ret"].astype(np.float64)
