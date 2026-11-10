"""Round 3 (robustness), nearby parameter values for the three leading cells."""
from runner import run_configs, n_configs

# C1: London OR break, OR size >= 25% of yesterday's range: shift the clock, change the hold
A0 = {"tz": "Europe/London", "minutes": 30, "trade_end_hour": 12.0, "mode": "break",
      "stop_mode": "range", "max_hold_bars": 0, "flat_hour": 16.5, "rng_pd_min": 0.25}
cfg = [{**A0, "start_hour": 7.5, "trade_end_hour": 11.5}, {**A0, "start_hour": 8.5, "trade_end_hour": 12.5},
       {**A0, "start_hour": 8.0, "trade_end_hour": 10.0}, {**A0, "start_hour": 8.0, "trade_end_hour": 14.0}]
run_configs("H4", "C1_neighbours", "f1_orb", "5m", cfg,
            keys=["start_hour", "trade_end_hour", "rng_pd_min"])
# C2: $50 first break, held to 16:30 NY: stop distance and exit time
R0 = {"event": "break", "dir": "with", "max_prior": 0, "max_trades_per_day": 2,
      "levels": ["rn"], "step": 50.0, "max_hold_bars": 0, "flat_hour": 16.5, "stop_atr": 2.0}
cfg = [{**R0, "stop_atr": 1.5}, {**R0, "stop_atr": 3.0}, {**R0, "flat_hour": 12.0},
       {**R0, "max_hold_bars": 16, "flat_hour": None}]
run_configs("H5", "C2_neighbours", "f1_round_event", "15m", cfg,
            keys=["stop_atr", "flat_hour", "max_hold_bars"])
# C3: prior day + week break WITH, multi-day hold on 1h bars
B0 = {"event": "break", "dir": "with", "max_trades_per_day": 1, "levels": ["pd", "pw"],
      "stop_atr": 3.0, "max_hold_bars": 72}
cfg = [{**B0, "stop_atr": 2.0}, {**B0, "stop_atr": 4.0}, {**B0, "max_hold_bars": 48},
       {**B0, "max_hold_bars": 96}]
run_configs("H1", "C3_neighbours", "f1_level_event", "1h", cfg,
            keys=["stop_atr", "max_hold_bars"])
print("configs so far:", n_configs())
