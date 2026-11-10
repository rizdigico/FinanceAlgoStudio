"""A5: the same slow trend rule on all 17 instruments at once, DISCOVERY windows per class."""
import common as C
import providers as P
import strategies as S

prov = P.MissionProvider("disc", panel=False, xs=False)
rows = C.run_scan("A5_pooled_ts_mom_1d_all", S.TSMomentum(), [{"weeks": w} for w in (2, 4, 12)],
                  "all", "1d", prov,
                  slices={"all_present_2020_2022": ("2020-01-01", "2023-01-01")})
for r in rows:
    print(r["params"], r["slices"])
    ps = r["per_symbol"]
    print("  crypto mean 1x:", round(sum(v["sharpe_1x"] for s, v in ps.items() if s in P.CRYPTO12) / 12, 2),
          " fx/cfd mean 1x:", round(sum(v["sharpe_1x"] for s, v in ps.items() if s in P.FX6) / 5, 2))
