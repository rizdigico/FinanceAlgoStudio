# Verdict: E1-break-basket-prehistory

**PARK** (grade F), planning Sharpe **0.10**

- Mission: `g1-xauusd`  |  Strategy: `g1_break_basket`  |  Config: `412b49744bae62e9`
- Instruments: XAUUSD  |  Bars: 15m
- Parameters: `{"members": [["event", {"setup": "f1_orb", "atr_len": 14, "stop_atr": 1.5, "target_r": 0.0, "max_hold_bars": 0, "flat_hour": 16.5, "flat_tz": "America/New_York", "max_trades_per_day": 1, "risk_frac": 0.005, "cooldown_bars": 0, "breakeven_at_r": 0.0, "entry_ttl": 1, "max_leverage": 20.0, "sess_tz": "America/New_York", "sess_start": null, "sess_end": null, "vr_hours": 120.0, "vr_lo": null, "vr_hi": null, "er_len": 0, "er_min": null, "er_max": null, "bias_pd": 0, "bias_pw": 0, "trend_dir": 0, "htf": "1h", "htf_ma": 20, "htf_slope": 5, "htf_thr": 0.1, "pos_ref": null, "pos_lo": -99.0, "pos_hi": 99.0, "tz": "Europe/London", "start_hour": 8.0, "minutes": 30, "trade_end_hour": 12.0, "mode": "break", "cross": true, "break_exc_atr": 0.0, "fail_bars": 6, "rng_pd_min": 0.3, "rng_pd_max": null, "ovn_dir": 0, "ovn_thr": 0.0, "stop_mode": "range", "stop_k_atr": 0.2}, 0.279, "5m"], ["event", {"setup": "f1_round_event2", "atr_len": 14, "stop_atr": 2.0, "target_r": 0.0, "max_hold_bars": 0, "flat_hour": 16.5, "flat_tz": "America/New_York", "max_trades_per_day": 2, "risk_frac": 0.005, "cooldown_bars": 0, "breakeven_at_r": 0.0, "entry_ttl": 1, "max_leverage": 20.0, "sess_tz": "America/New_York", "sess_start": null, "sess_end": null, "vr_hours": 120.0, "vr_lo": null, "vr_hi": null, "er_len": 0, "er_min": null, "er_max": null, "bias_pd": 0, "bias_pw": 1, "trend_dir": 0, "htf": "1h", "htf_ma": 20, "htf_slope": 5, "htf_thr": 0.1, "pos_ref": null, "pos_lo": -99.0, "pos_hi": 99.0, "levels": ["rn"], "event": "break", "dir": "with", "min_exc_atr": 0.0, "app_atr": 1.0, "max_prior": 0, "min_prior": 0, "stop_mode": "atr", "stop_k_atr": 0.5, "sw_left": 3, "sw_right": 3, "eq_tol_atr": 0.3, "eq_min_count": 2, "confl_min": 0, "confl_tol_atr": 3.0, "confl_with": ["pd", "pw", "asia"], "confl_round": 0.0, "step": 20.0, "step_offset": 0.0}, 0.2017, "15m"], ["event", {"setup": "f2_bos", "atr_len": 14, "stop_atr": 1.5, "target_r": 4.0, "max_hold_bars": 0, "flat_hour": 16.5, "flat_tz": "America/New_York", "max_trades_per_day": 0, "risk_frac": 0.005, "cooldown_bars": 0, "breakeven_at_r": 0.0, "entry_ttl": 1, "max_leverage": 20.0, "kind": "bos", "entry": "market", "left": 5, "right": 5, "stop_mode": "swing", "max_stop_atr": 4.0, "sig_session": null, "bias": "1h", "bias_ma": 20, "bias_slope": 5, "bias_thr": 0.1, "struct": null, "struct_n": 3, "vol_lo": 0.0, "vol_hi": 1.0, "stop_buf_atr": 0.1}, 0.1627, "15m"], ["f3_break", {"ref": "prevday", "comp": "lowvol", "cthr": 0.3, "dirmode": 1, "tl": 240, "e0": 27.0, "e1": 30.0, "exit_h": 40.0, "hold_days": 1, "a0": 20.0, "a1": 27.0, "side": 0, "lag": 1, "ann_vol": 0.1, "sizing": "trail", "resize": 0.0}, 0.3565, "1h"]]}`
- Standard: RVS-1.1.1  |  Run: 2026-11-11T00:49:32Z

**Why:**

- downgraded: profit depends on a handful of best days
- evidence too weak after downgrades

| Gate | Result | Key numbers | Notes |
|---|---|---|---|
| G1 | pass | causal=True; deterministic=True; placebo_mean_sr=-3.144; placebo_max_sr=-1.529; timing_p=0.04762; tripwire=False |  |
| G2 | pass | mean_ret_1x=7.992e-05; mean_ret_1.5x=4.976e-05; mean_ret_2x=2.148e-05; mean_ret_optimistic=7.992e-05; breakeven_cost_mult=2.368 |  |
| G3 | pass | window_days=2446; sharpe_annual_raw=0.6409; average_exposure=0.01029; sharpe_annual_timing_only=0.6172; static_return_annual=0.0007948; timing_return_annual=0.02076; sharpe_se_annual=0.2797; confirmation_looks_charged=8; deflated_sharpe=0.6972; psr_vs_zero=0.9728; trimmed_sharpe_positive=False | profit depends on the best 1% of days |
| G4 | n/a |  | selection used discovery data only; the confirmation window is the out-of-sample test |
| G5 | pass | mean_ret_delay=6.797e-05; mean_ret_slippage=7.018e-05; mean_ret_missed_trades=8.035e-05; fails=0 |  |
| G6 | n/a |  | lockbox not opened |

History: 2446 trading days, 1864 trades. Net annual Sharpe 0.64.
