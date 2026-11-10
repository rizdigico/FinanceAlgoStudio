"""Round 2: neighbours of the London-open OR size filter (dose-response) and multi-day holds for
weekly / monthly level breaks (1h bars)."""
from runner import run_configs, n_configs

A0 = {"tz": "Europe/London", "start_hour": 8.0, "minutes": 30, "trade_end_hour": 12.0,
      "mode": "break", "stop_mode": "range", "max_hold_bars": 0, "flat_hour": 16.5}
cfg = [{**A0, "rng_pd_min": t} for t in (0.2, 0.25, 0.35, 0.4)]
cfg += [{**A0, "minutes": 15, "rng_pd_min": t} for t in (0.2, 0.3)]
cfg += [{**A0, "minutes": 60, "trade_end_hour": 13.0, "rng_pd_min": t} for t in (0.3, 0.45)]
cfg += [{**A0, "rng_pd_min": 0.3, "stop_mode": "mid"},
        {**A0, "rng_pd_min": 0.3, "stop_mode": "atr", "stop_atr": 3.0},
        {**A0, "rng_pd_min": 0.3, "flat_hour": 12.0}]
run_configs("H4", "ldn_orb_size_neighbours", "f1_orb", "5m", cfg,
            keys=["minutes", "rng_pd_min", "stop_mode", "flat_hour"])

B0 = {"event": "break", "dir": "with", "stop_atr": 3.0, "max_trades_per_day": 1}
cfg = []
for lv in (["pw"], ["pd", "pw"], ["pm"]):
    for hold in (24, 72, 120):
        cfg.append({**B0, "levels": lv, "max_hold_bars": hold})
run_configs("H1", "multiday_1h", "f1_level_event", "1h", cfg,
            keys=["levels", "max_hold_bars"])
print("configs so far:", n_configs())
