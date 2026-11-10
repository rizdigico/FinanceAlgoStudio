"""Round 2: placebo controls (arbitrary levels / arbitrary clocks), Asian-range size terciles,
NY-window conditioning on overnight move and position, tighter confluence tolerances."""
from runner import run_configs, n_configs

# ---- (1) round-number placebos: equally spaced arbitrary levels (offset) vs round numbers
RB = {"event": "break", "dir": "with", "max_prior": 0, "max_trades_per_day": 2,
      "max_hold_bars": 0, "flat_hour": 16.5, "stop_atr": 2.0, "levels": ["rn"]}
cfg = []
for step, offs in ((50.0, (8.0, 17.0, 25.0, 33.0)), (100.0, (37.0, 63.0))):
    for o in offs:
        cfg.append({**RB, "step": step, "step_offset": o})
cfg.append({**RB, "step": 25.0, "step_offset": 0.0})
cfg.append({**RB, "step": 20.0, "step_offset": 0.0})
run_configs("H5", "round_placebo", "f1_round_event2", "15m", cfg,
            keys=["step", "step_offset"])

# ---- (2) prior-day level placebo: PD levels moved out / in by 25% of yesterday's range
PB = {"event": "break", "dir": "with", "stop_atr": 2.0, "max_trades_per_day": 1,
      "max_hold_bars": 0, "flat_hour": 16.5, "levels": ["pdx"]}
run_configs("H1", "pd_placebo", "f1_level_event2", "15m",
            [{**PB, "plc_frac": 0.25}, {**PB, "plc_frac": -0.25}], keys=["plc_frac"])

# ---- (3) opening-range clock placebo: the same 30m range at other times of the London day
O = {"tz": "Europe/London", "minutes": 30, "mode": "break", "stop_mode": "range",
     "max_hold_bars": 0, "flat_hour": 16.5}
cfg = []
for st in (5.0, 6.5, 10.0, 12.0):
    for extra in ({}, {"rng_pd_min": 0.3}):
        cfg.append({**O, "start_hour": st, "trade_end_hour": st + 4.0, **extra})
run_configs("H4", "orb_clock_placebo", "f1_orb", "5m", cfg,
            keys=["start_hour", "rng_pd_min"])

# ---- (4) Asian range size terciles (H3)
A0 = {"mode": "break", "stop_mode": "range", "max_hold_bars": 0, "flat_hour": 16.5}
cfg = [{**A0, "rank_lo": 0.67}, {**A0, "rank_hi": 0.33},
       {**A0, "mode": "fail", "stop_mode": "ext", "rank_lo": 0.67},
       {**A0, "mode": "fail", "stop_mode": "ext", "rank_hi": 0.33},
       {**A0, "mode": "fail", "stop_mode": "ext", "rank_lo": 0.33, "rank_hi": 0.67}]
run_configs("H3", "asia_rank", "f1_asia_range", "5m", cfg,
            keys=["mode", "rank_lo", "rank_hi"])

# ---- (5) NY windows with overnight / position / OR-size conditioning (H4)
W = {"ny830": {"tz": "America/New_York", "start_hour": 8.5, "minutes": 15, "trade_end_hour": 11.0},
     "us930": {"tz": "America/New_York", "start_hour": 9.5, "minutes": 30, "trade_end_hour": 15.0}}
cfg = []
for w in W.values():
    for f in ({"ovn_dir": 1, "ovn_thr": 0.1}, {"ovn_dir": -1, "ovn_thr": 0.1},
              {"pos_ref": "pd", "pos_lo": 0.5}, {"rng_pd_min": 0.3}):
        cfg.append({**w, "mode": "break", "stop_mode": "range", "max_hold_bars": 0,
                    "flat_hour": 16.5, **f})
    for f in ({"ovn_dir": 1, "ovn_thr": 0.1}, {"ovn_dir": -1, "ovn_thr": 0.1}):
        cfg.append({**w, "mode": "fade", "stop_mode": "bar", "stop_k_atr": 0.5,
                    "max_hold_bars": 0, "flat_hour": 16.5, **f})
run_configs("H4", "ny_conditioning", "f1_orb", "5m", cfg,
            keys=["tz", "start_hour", "mode", "ovn_dir", "pos_ref", "rng_pd_min"])

# ---- (6) confluence with tight tolerances
base = {"stop_atr": 2.0, "max_trades_per_day": 1, "max_hold_bars": 0, "flat_hour": 16.5,
        "levels": ["pd", "pw"], "event": "break", "dir": "with",
        "confl_with": ["pd", "pw", "asia", "ldn"], "confl_round": 50.0}
run_configs("H7", "confl_tight", "f1_level_event", "15m",
            [{**base, "confl_min": 1, "confl_tol_atr": t} for t in (0.5, 1.0)]
            + [{**base, "event": "sweep", "dir": "against", "confl_min": 1, "confl_tol_atr": t}
               for t in (0.5, 1.0)],
            keys=["event", "dir", "confl_min", "confl_tol_atr"])
print("configs so far:", n_configs())
