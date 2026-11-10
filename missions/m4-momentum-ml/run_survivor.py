"""Survivorship robustness diagnostic (not a candidate search): the same frozen configurations on
the 8 coins that were already listed by 2020-02-10, so that the universe does not contain
coins that entered after their big runs. Full development window, discovery/confirmation slices."""
import common as C
import providers as P
import strategies as S

SL = {"disc": (None, "2023-01-01"), "conf": ("2023-01-01", None)}
pr = P.MissionProvider("dev", xs=True, xs_symbols=P.CRYPTO8)
for tag, strat, cfg in (("SURV_xs_mom_c8", S.XSMomentum(), {"weeks": 3, "k": 3}),
                        ("SURV_xs_mom_c8_k2", S.XSMomentum(), {"weeks": 3, "k": 2}),
                        ("SURV_ts_mom_c8", S.TSMomentum(), {"weeks": 2}),
                        ("SURV_buy_hold_c8", S.BuyHold(), {})):
    rows = C.run_scan(tag, strat, [cfg], "crypto8", "1d", pr, win_tag="fulldev", slices=SL)
    print("   slices:", rows[0]["slices"])
