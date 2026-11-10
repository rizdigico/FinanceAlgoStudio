"""Round 3 extras for the round-number cell: wider stop, HTF-trend condition, 5m bars."""
from runner import run_configs, n_configs

R0 = {"event": "break", "dir": "with", "max_prior": 0, "max_trades_per_day": 2,
      "levels": ["rn"], "max_hold_bars": 0, "flat_hour": 16.5, "stop_atr": 2.0,
      "step_offset": 0.0}
cfg = [{**R0, "step": 20.0, "stop_atr": 3.0},
       {**R0, "step": 20.0, "trend_dir": 1},
       {**R0, "step": 20.0, "bias_pw": 1},
       {**R0, "step": 10.0, "stop_atr": 3.0}]
run_configs("H5", "round_extra_15m", "f1_round_event2", "15m", cfg,
            keys=["step", "stop_atr", "trend_dir", "bias_pw"])
cfg = [{**R0, "step": 50.0, "stop_atr": 2.0}, {**R0, "step": 50.0, "stop_atr": 3.0},
       {**R0, "step": 20.0, "stop_atr": 3.0}]
run_configs("H5", "round_extra_5m", "f1_round_event2", "5m", cfg,
            keys=["step", "stop_atr"])
print("configs so far:", n_configs())
