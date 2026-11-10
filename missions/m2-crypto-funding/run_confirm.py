"""CONFIRMATION (2023-01-01 .. 2024-06-30), ONE run per candidate, parameters frozen from discovery.
Run exactly once: python run_confirm.py   (candidates chosen on discovery only)."""
import sys, json
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from rizalgo import lab
from xsprovider import FundingPanelProvider, UNIVERSE
from strategies import FundingCarryXS, FundingRelXS, FundingMomXS

CANDS = [
    (FundingCarryXS(), {"k": 2, "rebal": 18, "smooth": 3}),
    (FundingRelXS(), {"k": 2, "rebal": 18}),
    (FundingMomXS(), {"L": 42, "w": 99.0}),
]
prov = FundingPanelProvider(start="2023-01-01")   # end is clamped by the lockbox loader
res = {}
for strat, params in CANDS:
    rows = lab.scan("m2-crypto-funding", strat, [params], UNIVERSE, "4h", cost_mults=(0.0, 0.25, 1.0), provider=prov)
    res[strat.name] = rows[0]
    print(strat.name); print(lab.scan_table(rows))
out = Path(__file__).parent / "results"; out.mkdir(exist_ok=True)
(out / "confirmation.json").write_text(json.dumps(res, indent=1, default=str))
