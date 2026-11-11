# Verdict: E2-premium-plus-continuation-prehistory

**REJECT** (grade F), planning Sharpe **0.00**

- Mission: `g1-xauusd`  |  Strategy: `g1_e2_premium_plus_continuation`  |  Config: `fbf964f630d52ab0`
- Instruments: XAUUSD  |  Bars: 15m
- Parameters: `{"members": [["f4_release4", {"mode": "evday", "ev": "cpi_fomc", "w": 15, "hold_h": 2.0, "dir": 1, "min_z": 0.0, "trend_h": 0.0, "trend_agree": 0, "eur_agree": 0, "eur_min_z": 0.5, "pre_h": 24.0, "pre_exit_min": 15.0, "side": 1, "day_dir": 1, "ann_vol": 0.1, "years": null, "start_L": 19.0, "end_L": 40.5}, 0.4217, "15m"], ["event", {"setup": "f5_meta2", "atr_len": 14, "stop_atr": 1.5, "target_r": 0.0, "max_hold_bars": 0, "flat_hour": 14.0, "flat_tz": "America/New_York", "max_trades_per_day": 2, "risk_frac": 0.005, "cooldown_bars": 0, "breakeven_at_r": 0.0, "entry_ttl": 1, "max_leverage": 20.0, "families": ["pd", "pw", "pm", "orb", "rn10", "rn20", "rn50", "rn100"], "max_prior": 3, "sess_lo": 0.0, "sess_hi": 16.5, "stop_k": 1.0, "model": "rule", "gate_feat": null, "gate_frac": 0.5, "feat": ["break", "flags", "time", "vol", "level", "trend", "xasset", "hist"], "drop_dir": true, "label": "netR", "big_thr": 0.5, "perf_n": 50, "shuffle_seed": null, "clip_lo": -2.0, "clip_hi": 2.0, "n_est": 120, "lr": 0.03, "leaves": 4, "min_child": 60, "colsample": 0.7, "reg_lambda": 10.0, "alpha": 300.0, "seed": 7, "retrain_months": 3, "min_train": 600, "max_train": 0, "pred_start": "2017-01-01", "top_frac": 0.25, "hist_n": 400, "min_hist": 60, "min_score": null, "rule_feat": "har_over_atrd", "rule_sign": 1.0}, 0.5783, "15m"]]}`
- Standard: RVS-1.1.1  |  Run: 2026-11-11T00:50:05Z

**Why:**

- edge does not survive realistic costs (G2)

| Gate | Result | Key numbers | Notes |
|---|---|---|---|
| G1 | pass | causal=True; deterministic=True; placebo_mean_sr=-0.6115; placebo_max_sr=0.1875; timing_p=0.3333; tripwire=False |  |
| G2 | fail | mean_ret_1x=-1.009e-05; mean_ret_1.5x=-1.322e-05; mean_ret_2x=-1.635e-05; mean_ret_optimistic=-1.009e-05; breakeven_cost_mult=0 | not profitable after modelled costs in the confirmation window |
| G3 | not run | | stopped at an earlier hard gate |
| G4 | not run | | stopped at an earlier hard gate |
| G5 | not run | | stopped at an earlier hard gate |
| G6 | not run | | stopped at an earlier hard gate |

History: 2446 trading days, 173 trades. Net annual Sharpe -0.22.
