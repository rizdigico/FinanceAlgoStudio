import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from decomp import decompose
from xsprovider import FundingPanelProvider
from strategies import *
prov = FundingPanelProvider(end="2023-01-01")
for k, r, sm in [(2,18,3),(4,2,1),(2,2,3),(2,18,1),(4,18,1),(4,18,3),(2,6,3),(4,6,3)]:
    print("A", (k, r, sm), decompose(FundingCarryXS(), {"k":k,"rebal":r,"smooth":sm}, prov, "4h"))
