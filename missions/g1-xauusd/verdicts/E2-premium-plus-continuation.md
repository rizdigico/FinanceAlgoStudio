# Verdict: E2-premium-plus-continuation

**REJECT** (grade F), planning Sharpe **0.00**

- Mission: `g1-xauusd`  |  Strategy: `g1_e2_premium_plus_continuation`  |  Config: `fbf964f630d52ab0`
- Instruments: XAUUSD  |  Bars: 15m
- Parameters: `{"members": [["f4_release4", {"mode": "evday", "ev": "cpi_fomc", "w": 15, "hold_h": 2.0, "dir": 1, "min_z": 0.0, "trend_h": 0.0, "trend_agree": 0, "eur_agree": 0, "eur_min_z": 0.5, "pre_h": 24.0, "pre_exit_min": 15.0, "side": 1, "day_dir": 1, "ann_vol": 0.1, "years": null, "start_L": 19.0, "end_L": 40.5}, 0.4217, "15m"], ["event", {"setup": "f5_meta2", "atr_len": 14, "stop_atr": 1.5, "target_r": 0.0, "max_hold_bars": 0, "flat_hour": 14.0, "flat_tz": "America/New_York", "max_trades_per_day": 2, "risk_frac": 0.005, "cooldown_bars": 0, "breakeven_at_r": 0.0, "entry_ttl": 1, "max_leverage": 20.0, "families": ["pd", "pw", "pm", "orb", "rn10", "rn20", "rn50", "rn100"], "max_prior": 3, "sess_lo": 0.0, "sess_hi": 16.5, "stop_k": 1.0, "model": "rule", "gate_feat": null, "gate_frac": 0.5, "feat": ["break", "flags", "time", "vol", "level", "trend", "xasset", "hist"], "drop_dir": true, "label": "netR", "big_thr": 0.5, "perf_n": 50, "shuffle_seed": null, "clip_lo": -2.0, "clip_hi": 2.0, "n_est": 120, "lr": 0.03, "leaves": 4, "min_child": 60, "colsample": 0.7, "reg_lambda": 10.0, "alpha": 300.0, "seed": 7, "retrain_months": 3, "min_train": 600, "max_train": 0, "pred_start": "2017-01-01", "top_frac": 0.25, "hist_n": 400, "min_hist": 60, "min_score": null, "rule_feat": "har_over_atrd", "rule_sign": 1.0}, 0.5783, "15m"]]}`
- Standard: RVS-1.1.1  |  Run: 2026-11-10T15:53:45Z

**Why:**

- no statistical evidence of an edge (G3)

| Gate | Result | Key numbers | Notes |
|---|---|---|---|
| G1 | pass | causal=True; deterministic=True; placebo_mean_sr=-0.6339; placebo_max_sr=0.5404; timing_p=0.04762; tripwire=False |  |
| G2 | pass | mean_ret_1x=4.936e-05; mean_ret_1.5x=3.773e-05; mean_ret_2x=2.806e-05; mean_ret_optimistic=4.936e-05; breakeven_cost_mult=3.318 |  |
| G3 | fail | window_days=644; sharpe_annual_raw=0.631; average_exposure=0.0237; sharpe_annual_timing_only=0.5488; static_return_annual=0.001658; timing_return_annual=0.01107; sharpe_se_annual=0.6359; confirmation_looks_charged=8; deflated_sharpe=0.2746; psr_vs_zero=0.8054; trimmed_sharpe_positive=False | profit depends on the best 1% of days |
| G4 | n/a |  | selection used discovery data only; the confirmation window is the out-of-sample test |
| G5 | pass | mean_ret_delay=5.792e-05; mean_ret_slippage=4.623e-05; mean_ret_missed_trades=4.983e-05; fails=0 |  |
| G6 | n/a |  | lockbox not opened |

History: 644 trading days, 228 trades. Net annual Sharpe 0.63.
