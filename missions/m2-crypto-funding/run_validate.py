"""Gauntlet (RVS-1) on the one candidate that held up in confirmation, full development period (no lockbox)."""
import sys, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from rizalgo import lab
from xsprovider import FundingPanelProvider, UNIVERSE
from strategies import FundingMomXS
t = time.time()
prov = FundingPanelProvider()   # whole development period, lockbox clamped; wrapper refuses full()/unlock()
rep = lab.validate("m2-crypto-funding", FundingMomXS(), {"L": 42, "w": 99.0}, UNIVERSE, "4h",
                   grid=FundingMomXS.grid, provider=prov, name="m2 XS momentum L42 (w=99, funding weight ~0)")
print(rep.verdict if hasattr(rep, "verdict") else rep)
print(rep)
print(f"{time.time()-t:.0f}s")
