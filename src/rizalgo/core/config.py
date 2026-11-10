"""Repository paths and config loading."""

from __future__ import annotations

import os
from functools import lru_cache
from pathlib import Path

import yaml

from rizalgo.core.types import CostModel, Instrument


@lru_cache(maxsize=1)
def repo_root() -> Path:
    env = os.environ.get("RIZ_ROOT")
    if env:
        return Path(env).resolve()
    for start in (Path.cwd(), Path(__file__).resolve()):
        for p in (start, *start.parents):
            if (p / "pyproject.toml").exists() and (p / "configs").is_dir():
                return p
    raise RuntimeError("Cannot locate the RizAlgoStudio repo root; set RIZ_ROOT.")


def configs_dir() -> Path:
    return repo_root() / "configs"


def data_dir() -> Path:
    return Path(os.environ.get("RIZ_DATA", repo_root() / "data"))


def registry_dir() -> Path:
    return repo_root() / "registry"


def missions_dir() -> Path:
    return repo_root() / "missions"


def load_yaml(path: Path) -> dict:
    with open(path) as f:
        return yaml.safe_load(f) or {}


@lru_cache(maxsize=1)
def instruments() -> dict[str, Instrument]:
    raw = load_yaml(configs_dir() / "instruments.yaml")
    out: dict[str, Instrument] = {}
    for group in raw.values():
        defaults = group.get("defaults", {})
        for sym, spec in group.get("symbols", {}).items():
            merged = {**defaults, **(spec or {})}
            merged.setdefault("vendor_symbol", sym)
            out[sym] = Instrument(symbol=sym, **merged)
    return out


def instrument(symbol: str) -> Instrument:
    try:
        return instruments()[symbol]
    except KeyError:
        raise KeyError(
            f"Unknown instrument {symbol!r}; add it to configs/instruments.yaml"
        ) from None


@lru_cache(maxsize=1)
def _costs_raw() -> dict:
    return load_yaml(configs_dir() / "costs.yaml")


def cost_model(symbol: str) -> CostModel:
    raw = _costs_raw()
    inst = instrument(symbol)
    merged = {**raw.get("asset_class", {}).get(inst.asset_class, {})}
    merged.update(raw.get("symbol", {}).get(symbol, {}) or {})
    return CostModel(**merged)


@lru_cache(maxsize=1)
def validation_config() -> dict:
    return load_yaml(configs_dir() / "validation.yaml")
