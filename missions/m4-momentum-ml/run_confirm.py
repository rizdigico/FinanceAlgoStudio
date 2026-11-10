"""CONFIRMATION, once per candidate, frozen parameters chosen on discovery only.

Rules run inside a provider that starts at the confirmation date (warm-up is lost, as the card
says). ML candidates need training history, so they run on the full development period and the
confirmation slice of the returns is reported (the discovery slice must reproduce the discovery
run, which is a check that the model path does not depend on the window). Buy-and-hold is a
benchmark, not a candidate.
"""
import common as C
import providers as P
import strategies as S

SL = {"crypto": {"disc": (None, "2023-01-01"), "conf": ("2023-01-01", None)},
      "fx": {"disc": (None, "2021-01-01"), "conf": ("2021-01-01", None)}}

pc = P.MissionProvider("conf", panel=False, xs=True)
C.run_scan("CONF_xs_mom_crypto", S.XSMomentum(), [{"weeks": 3, "k": 3}], "crypto", "1d", pc, win_tag="conf")
C.run_scan("CONF_ts_mom_crypto", S.TSMomentum(), [{"weeks": 2}], "crypto", "1d", pc, win_tag="conf")
C.run_scan("CONF_buy_hold_crypto", S.BuyHold(), [{}], "crypto", "1d", pc, win_tag="conf")
C.run_scan("CONF_buy_hold_fx", S.BuyHold(), [{}], "fx", "1d", pc, win_tag="conf")

pd_ = P.MissionProvider("dev", panel=True, xs=False)
C.run_scan("CONF_panel_ml_crypto", S.PanelML(), [{"horizon": 2, "threshold": 0.02}], "crypto", "1d", pd_,
           win_tag="fulldev", slices=SL["crypto"])
C.run_scan("CONF_panel_ml_fx", S.PanelML(), [{"horizon": 5, "model": "logit", "threshold": 0.05}], "fx", "1d", pd_,
           win_tag="fulldev", slices=SL["fx"])
import json
for t in ("CONF_panel_ml_crypto", "CONF_panel_ml_fx"):
    r = json.load(open(C.RESULTS / f"{t}.json"))[0]
    print(t, r["slices"])
