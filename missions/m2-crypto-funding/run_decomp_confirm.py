"""Descriptive only (after the confirmation runs; nothing is selected on it): split of the confirmation-period gross P&L."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from decomp import decompose
from xsprovider import FundingPanelProvider
from strategies import *
prov = FundingPanelProvider(start="2023-01-01")
print("A  (2,18,3)", decompose(FundingCarryXS(), {"k":2,"rebal":18,"smooth":3}, prov, "4h"))
print("A2 (2,18)  ", decompose(FundingRelXS(), {"k":2,"rebal":18}, prov, "4h"))
print("D  (42,99) ", decompose(FundingMomXS(), {"L":42,"w":99.0}, prov, "4h"))
