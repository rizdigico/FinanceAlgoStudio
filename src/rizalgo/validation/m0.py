"""Mission M0 runner: calibrate RVS-1, choose thresholds, freeze the standard.

Run with `riz calibrate`. Results go to missions/M0-calibration/, the report to
docs/CALIBRATION_REPORT.md, and the chosen thresholds into configs/validation.yaml.
"""

from __future__ import annotations

import copy
import gzip
import json
import re
import time
from dataclasses import asdict

import numpy as np

from rizalgo.core.config import configs_dir, missions_dir, repo_root, validation_config
from rizalgo.validation import calibration as cal

PREFERRED = ["EURUSD", "XAUUSD", "US500", "BTCUSDT", "GBPUSD", "USDJPY", "USTEC", "ETHUSDT",
             "SOLUSDT", "BNBUSDT", "XRPUSDT"]  # fmt: skip
FREQ = "15m"
HOLD = 96
TARGETS = {"null_accept": 0.05, "null_core": 0.005, "mined_accept": 0.10, "leak_caught": 1.0,
           "power_sr15_5y": 0.70}  # fmt: skip

_BASE: dict = {}


def _base(symbol: str):
    """Development-period data for one symbol (cached per worker process)."""
    if symbol not in _BASE:
        from rizalgo.validation.evaluate import StoreProvider

        _BASE[symbol] = StoreProvider().dev(symbol, FREQ)
    return _BASE[symbol]


def _worker(case_dict: dict, cfg: dict) -> dict:
    case = cal.Case(**case_dict)
    try:
        return cal.run_case(case, _base(case.symbol), cfg)
    except Exception as e:  # noqa: BLE001  a failed case must be visible, not fatal
        return {**case_dict, "error": f"{type(e).__name__}: {e}", "label": "ERROR"}


def history_cells(years_full: float) -> list[float]:
    """History lengths to test: short, medium and everything available."""
    mid = 5.0 if years_full >= 7 else 3.0
    return sorted({y for y in (2.0, mid, years_full) if y <= years_full})


def build_cases(symbols: list[str], noise: dict, years_full: float, quick: bool) -> list[cal.Case]:
    k = 0.08 if quick else 1.0
    n = lambda x: max(2, int(round(x * k / len(symbols))))  # noqa: E731  per symbol
    cases: list[cal.Case] = []
    seed = 0

    def add(**kw):
        nonlocal seed
        seed += 1
        cases.append(cal.Case(seed=seed, **kw))

    for sym in symbols:
        for costless in (False, True):
            for _ in range(n(600)):
                add(kind="null", symbol=sym, years=years_full, costless=costless)
            for _ in range(n(300)):
                add(kind="surrogate", symbol=sym, years=years_full, costless=costless)
            for _ in range(n(60)):
                add(kind="mined", symbol=sym, years=years_full, costless=costless,
                    n_mined=60 if quick else 200, hold=HOLD)  # fmt: skip
        for target, nz in noise[sym].items():
            for years in history_cells(years_full):
                for n_trials in (None, 20.0):
                    for _ in range(n(100)):
                        add(kind="planted", symbol=sym, years=years, noise=nz, target_sr=target,
                            n_trials=n_trials, hold=HOLD)  # fmt: skip
        # holdout path: select on discovery, judge on the confirmation window (8 looks charged)
        for costless in (False, True):
            for _ in range(n(240)):
                add(kind="h_mined", symbol=sym, years=years_full, costless=costless,
                    n_mined=40 if quick else 100, hold=HOLD, n_trials=8.0)  # fmt: skip
        for target, nz in noise[sym].items():
            for _ in range(n(120)):
                add(kind="h_planted", symbol=sym, years=years_full, noise=nz, target_sr=target,
                    n_trials=8.0, hold=HOLD)  # fmt: skip
        for leak in range(len(cal.LEAKS)):
            for _ in range(n(24)):
                add(kind="leak", symbol=sym, years=years_full, leak=leak)
    return cases


def sweep(rows: list[dict], cfg: dict, long_years: float = 5.0) -> tuple[dict, list[dict]]:
    """Find the most permissive thresholds that still meet the false-positive targets."""
    table = []
    best, best_power = None, -1.0
    for c_thr in (0.50, 0.60, 0.70, 0.80, 0.90):
        for b_thr in (0.80, 0.90):
            for park in (0.90, 0.95):
                if b_thr < c_thr:
                    continue
                trial = copy.deepcopy(cfg)
                trial["g3_evidence"].update(grade_c=c_thr, grade_b=max(b_thr, c_thr), park_psr=park)
                s = cal.summarise(rows, trial)
                fp = max(s.get(k, {}).get("accepted", 0.0)
                         for k in ("null", "null_costless", "surrogate", "surrogate_costless"))  # fmt: skip
                fp_core = max(s.get(k, {}).get("core", 0.0)
                              for k in ("null", "null_costless", "surrogate", "surrogate_costless"))  # fmt: skip
                mined = max(s.get(k, {}).get("accepted", 0.0)
                            for k in ("mined", "mined_costless", "h_mined", "h_mined_costless"))  # fmt: skip
                cells = s.get("planted", {})
                strong = [
                    v["accepted"]
                    for (sr, yrs, nt), v in cells.items()
                    if sr >= 1.5 and yrs >= long_years
                ]
                power = float(np.mean(strong)) if strong else 0.0
                ok = (fp <= TARGETS["null_accept"] and fp_core <= TARGETS["null_core"]
                      and mined <= TARGETS["mined_accept"])  # fmt: skip
                table.append({"grade_c": c_thr, "grade_b": max(b_thr, c_thr), "park_psr": park,
                              "false_accept": fp, "false_core": fp_core, "mined_accept": mined,
                              "power_strong": power, "meets_targets": ok})  # fmt: skip
                if ok and power > best_power + 1e-9:
                    best, best_power = trial, power
    if best is None:  # nothing meets the targets: take the strictest and say so
        best = copy.deepcopy(cfg)
        best["g3_evidence"].update(grade_c=0.90, grade_b=0.90, park_psr=0.95)
    return best, table


def _freeze(chosen: dict, version: str) -> None:
    """Write the chosen thresholds into configs/validation.yaml, keeping its comments."""
    p = configs_dir() / "validation.yaml"
    s = p.read_text()
    g3 = chosen["g3_evidence"]
    s = re.sub(r'version: ".*?"', f'version: "{version}"', s, count=1)
    s = re.sub(r"frozen: \w+", "frozen: true", s, count=1)
    s = re.sub(r"(  grade_b: )[\d.]+", rf"\g<1>{g3['grade_b']:.2f}", s, count=1)
    s = re.sub(r"(  grade_c: )[\d.]+", rf"\g<1>{g3['grade_c']:.2f}", s, count=1)
    if "park_psr" in s:
        s = re.sub(r"(  park_psr: )[\d.]+", rf"\g<1>{g3['park_psr']:.2f}", s, count=1)
    else:
        s = s.replace("  trim_frac:", f"  park_psr: {g3['park_psr']:.2f}"
                      "             # weak but promising (PSR vs zero above this) is parked, not rejected\n  trim_frac:", 1)  # fmt: skip
    p.write_text(s)
    validation_config.cache_clear()


def _pct(x: float) -> str:
    return f"{100 * x:.1f}%"


def write_report(rows, summary, table, chosen, meta) -> str:
    g3 = chosen["g3_evidence"]
    L = ["# RVS-1 calibration report (mission M0)", "",
         f"Run {meta['when']}. {meta['n_cases']} cases, {meta['errors']} errors, "
         f"{meta['minutes']:.1f} minutes on {meta['jobs']} processes.", "",
         f"Market data: {', '.join(meta['symbols'])}, {FREQ} bars, development period only "
         f"({meta['years_full']:.1f} years). The last 20% of each synthetic world plays the "
         "lockbox; the real lockbox was not touched.", "",
         "## Result", "",
         f"Thresholds chosen: grade A at deflated Sharpe {g3['grade_a']:.2f}, grade B at "
         f"{g3['grade_b']:.2f}, grade C at {g3['grade_c']:.2f}; weak-but-promising candidates "
         f"are parked when their undeflated probability of a positive Sharpe is at least "
         f"{g3['park_psr']:.2f}.", ""]  # fmt: skip
    if not meta["targets_met"]:
        L += ["**No threshold set met every target.** The strictest set was applied; the "
              "shortfalls are visible in the tables below.", ""]  # fmt: skip
    L += ["### Strategies with no edge", "",
          "| Test set | Cases | Accepted (false positive) | Reached Core | Parked | Rejected |",
          "|---|---|---|---|---|---|"]  # fmt: skip
    names = {"null": "Random entries, real costs", "null_costless": "Random entries, zero costs",
             "surrogate": "Tuned library strategies on no-edge markets, real costs",
             "surrogate_costless": "Tuned library strategies on no-edge markets, zero costs",
             "mined": "Best of many random strategies, real costs",
             "mined_costless": "Best of many random strategies, zero costs",
             "h_mined": "Holdout path: best of 100 on discovery, real costs",
             "h_mined_costless": "Holdout path: best of 100 on discovery, zero costs"}  # fmt: skip
    for k, label in names.items():
        if k in summary:
            v = summary[k]
            L.append(f"| {label} | {v['n']} | {_pct(v['accepted'])} | {_pct(v['core'])} | "
                     f"{_pct(v['parked'])} | {_pct(v['rejected'])} |")  # fmt: skip
    if "leak" in summary:
        v = summary["leak"]
        L += ["", "### Planted look-ahead leaks", "",
              f"{v['n']} cases across {len(cal.LEAKS)} leak types: {_pct(v['caught_by_g1'])} "
              f"caught by G1, {_pct(v['accepted'])} accepted."]  # fmt: skip
    if "planted" in summary:
        L += ["", "### Strategies with a real, planted edge (power)", "",
              "Share that reached Component or Core. \"Assumed trials\" is how many "
              "configurations the researcher is taken to have tried before this one.", "",
              "| True net Sharpe | History (years) | Assumed trials | Cases | Accepted | Core | Parked | Rejected |",
              "|---|---|---|---|---|---|---|---|"]  # fmt: skip
        for (sr, yrs, nt), v in summary["planted"].items():
            L.append(f"| {sr:.1f} | {yrs:.1f} | {int(nt)} | {v['n']} | {_pct(v['accepted'])} | "
                     f"{_pct(v['core'])} | {_pct(v['parked'])} | {_pct(v['rejected'])} |")  # fmt: skip
    if "h_planted" in summary:
        L += ["", "### Holdout path, real planted edge (power)", "",
              "Candidate chosen on the first 60% of history, judged on the next 20% with 8 "
              "confirmation looks charged, then on the lockbox.", "",
              "| True net Sharpe | History (years) | Cases | Accepted | Core | Parked | Rejected |",
              "|---|---|---|---|---|---|---|"]  # fmt: skip
        for (sr, yrs, _nt), v in summary["h_planted"].items():
            L.append(f"| {sr:.1f} | {yrs:.1f} | {v['n']} | {_pct(v['accepted'])} | "
                     f"{_pct(v['core'])} | {_pct(v['parked'])} | {_pct(v['rejected'])} |")  # fmt: skip
    L += ["", "## Threshold sweep", "",
          "| Grade C | Grade B | Park at | Worst false-accept rate | Worst false-Core rate | "
          f"Mined accepted | Power (Sharpe ≥ 1.5, ≥ {meta['long_years']:g} years) | Meets targets |",
          "|---|---|---|---|---|---|---|---|"]  # fmt: skip
    for t in table:
        L.append(f"| {t['grade_c']:.2f} | {t['grade_b']:.2f} | {t['park_psr']:.2f} | "
                 f"{_pct(t['false_accept'])} | {_pct(t['false_core'])} | {_pct(t['mined_accept'])} | "
                 f"{_pct(t['power_strong'])} | {'yes' if t['meets_targets'] else 'no'} |")  # fmt: skip
    L += ["", "## Targets", "",
          f"- No-edge strategies accepted: at most {_pct(TARGETS['null_accept'])}; reaching Core: "
          f"at most {_pct(TARGETS['null_core'])}.",
          f"- Data-mined winners accepted: at most {_pct(TARGETS['mined_accept'])}.",
          "- Planted leaks caught by G1: 100%.",
          f"- Planted Sharpe ≥ 1.5 with ≥ {meta['long_years']:g} years accepted: at least "
          f"{_pct(TARGETS['power_sr15_5y'])}.",
          "", "## Scope", "",
          "This calibration covers only the instruments and history length listed at the top. "
          "Re-run `riz calibrate` when other asset classes or longer histories are on disk. If "
          "the chosen thresholds change, that is a new version of the standard.",
          "", "## How to read this", "",
          "- A planted edge is an external signal with a known average net Sharpe on this data. "
          "Individual cases draw a random window and random signal noise, so their realised "
          "Sharpe varies around the true value, as a real strategy's would.",
          "- Low power for weak edges and short histories is a property of the data, not a "
          "defect of the gates: a Sharpe of 0.5 needs about 25 years to show itself at 80% power.",
          "- Rejected and parked are different outcomes. Parked candidates are kept and can "
          "return when more history exists."]  # fmt: skip
    return "\n".join(L) + "\n"


def run(quick: bool = False, n_jobs: int = 4, symbols: list[str] | None = None,
        freeze: bool | None = None) -> str:  # fmt: skip
    from joblib import Parallel, delayed

    from rizalgo.data.store import available

    t0 = time.time()
    df = available()
    if symbols is None:
        # only instruments with at least three years of development history are usable
        lb = np.datetime64(validation_config()["lockbox"]["start"], "ns")
        usable = set()
        for row in df.iter_rows(named=True):
            first = np.datetime64(row["first_ts"].replace(tzinfo=None), "ns")
            last = min(np.datetime64(row["last_ts"].replace(tzinfo=None), "ns"), lb)
            if (last - first) / np.timedelta64(1, "D") >= 3 * 365:
                usable.add(row["symbol"])
        symbols = [s for s in PREFERRED if s in usable][: 2 if quick else 4]
    if not symbols:
        raise RuntimeError("no instrument has three years of development data; run `riz data pull`")
    cfg = copy.deepcopy(validation_config())
    cfg["g1_integrity"]["placebo_runs"] = 3 if quick else 5  # leak detection is the truncation test

    noise, years_full = {}, 0.0
    for sym in symbols:
        base = _base(sym)
        span = (base.bars.ts[-1] - base.bars.ts[0]) / (365.25 * cal.NS_DAY)
        years_full = max(years_full, round(float(span), 1))
        noise[sym] = cal.noise_for_sharpe(base, [0.5, 1.0, 1.5, 2.0], HOLD)
    cases = build_cases(symbols, noise, years_full, quick)
    rows = Parallel(n_jobs=n_jobs, batch_size=4)(delayed(_worker)(asdict(c), cfg) for c in cases)
    errors = [r for r in rows if r.get("label") == "ERROR"]
    good = [r for r in rows if r.get("label") != "ERROR"]

    long_years = min(5.0, years_full)
    chosen, table = sweep(good, validation_config(), long_years)
    summary = cal.summarise(good, chosen)
    targets_met = any(t["meets_targets"] for t in table)
    meta = {"when": time.strftime("%Y-%m-%d %H:%M UTC", time.gmtime()), "n_cases": len(rows),
            "errors": len(errors), "minutes": (time.time() - t0) / 60, "jobs": n_jobs,
            "symbols": symbols, "years_full": years_full, "targets_met": targets_met,
            "long_years": long_years,
            "quick": quick, "noise": {s: {str(k): v for k, v in d.items()} for s, d in noise.items()}}  # fmt: skip
    report = write_report(good, summary, table, chosen, meta)

    out = missions_dir() / "M0-calibration"
    out.mkdir(parents=True, exist_ok=True)
    tag = "quick" if quick else "full"
    _write_gz(out / f"results-{tag}.json.gz", json.dumps(
        {"meta": meta, "rows": rows, "sweep": table}, default=_default))  # fmt: skip
    if errors:
        (out / f"errors-{tag}.json").write_text(json.dumps(errors[:50], default=_default, indent=1))
    do_freeze = (not quick) if freeze is None else freeze
    if do_freeze:
        (repo_root() / "docs" / "CALIBRATION_REPORT.md").write_text(report)
        _freeze(chosen, "1.0")
    else:
        (out / f"report-{tag}.md").write_text(report)
    return report


def _write_gz(path, text: str) -> None:
    with gzip.open(path, "wt") as f:
        f.write(text)


def _default(o):
    if isinstance(o, np.generic):
        return o.item()
    if isinstance(o, tuple):
        return list(o)
    return str(o)


def freeze_from_results(tag: str = "full") -> str:
    """Rebuild the report from saved rows, write it to docs/, and freeze the thresholds."""
    out = missions_dir() / "M0-calibration"
    with gzip.open(out / f"results-{tag}.json.gz", "rt") as f:
        saved = json.load(f)
    meta = saved["meta"]
    good = [r for r in saved["rows"] if r.get("label") != "ERROR"]
    for r in good:  # JSON turned the planted-cell key parts into plain numbers already
        r["target_sr"] = None if r.get("target_sr") is None else float(r["target_sr"])
    long_years = meta.get("long_years", min(5.0, meta["years_full"]))
    chosen, table = sweep(good, validation_config(), long_years)
    meta["long_years"] = long_years
    meta["targets_met"] = any(t["meets_targets"] for t in table)
    report = write_report(good, cal.summarise(good, chosen), table, chosen, meta)
    (repo_root() / "docs" / "CALIBRATION_REPORT.md").write_text(report)
    _freeze(chosen, "1.0")
    return report
