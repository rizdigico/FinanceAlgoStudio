"""Discovery scans. Usage: run_scan.py <A|B|C|D> [start end] -> results/scan_<idea>_<period>.json/.md"""
import sys, json, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from rizalgo import lab
from xsprovider import FundingPanelProvider, UNIVERSE
from strategies import FundingCarryXS, FundingZ, SettlementDrift, FundingMomXS, FundingRelXS

MISSION = "m2-crypto-funding"
IDEAS = {"A": (FundingCarryXS, "4h"), "B": (FundingZ, "4h"), "C": (SettlementDrift, "1h"), "D": (FundingMomXS, "4h"), "A2": (FundingRelXS, "4h")}
idea = sys.argv[1]
start = sys.argv[2] if len(sys.argv) > 2 else None
end = sys.argv[3] if len(sys.argv) > 3 else "2023-01-01"
tag = f"{start or 'begin'}_{end}"
cls, freq = IDEAS[idea]
prov = FundingPanelProvider(start=start, end=end)
t = time.time()
rows = lab.scan(MISSION, cls(), None, UNIVERSE, freq, cost_mults=(0.0, 0.25, 1.0), provider=prov)
out = Path(__file__).parent / "results"; out.mkdir(exist_ok=True)
(out / f"scan_{idea}_{tag}.json").write_text(json.dumps(rows, indent=1, default=str))
md = lab.scan_table(rows)
(out / f"scan_{idea}_{tag}.md").write_text(md)
print(md); print(f"{len(rows)} configs, {time.time()-t:.0f}s")
