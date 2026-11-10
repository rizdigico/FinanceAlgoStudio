"""Round 2 (pre-declared conditioning, H4 + H8) on the two largest gross effects of round 1:
 (A) London-open opening-range break held to 16:30 NY (5m), (B) prior day / week break WITH,
 held to 16:30 NY (15m). One filter at a time, thresholds fixed in advance (no grid)."""
from runner import run_configs, n_configs

# (A) London OR break, stop at the opposite side of the 08:00-08:30 range
A0 = {"tz": "Europe/London", "start_hour": 8.0, "minutes": 30, "trade_end_hour": 12.0,
      "mode": "break", "stop_mode": "range", "max_hold_bars": 0, "flat_hour": 16.5}
FA = [
    {"bias_pd": 1}, {"bias_pw": 1}, {"trend_dir": 1},
    {"pos_ref": "pd", "pos_lo": 0.5}, {"er_len": 36, "er_min": 0.15}, {"vr_lo": 1.0},
    {"rng_pd_min": 0.15}, {"rng_pd_min": 0.3}, {"rng_pd_max": 0.15},
    {"ovn_dir": 1, "ovn_thr": 0.1}, {"ovn_dir": -1, "ovn_thr": 0.1},
]
run_configs("H8", "ldn_orb_filters", "f1_orb", "5m", [{**A0, **f} for f in FA],
            keys=["bias_pd", "bias_pw", "trend_dir", "pos_ref", "er_len", "vr_lo", "rng_pd_min",
                  "rng_pd_max", "ovn_dir"])
# (B) prior day / week breaks with the break, to 16:30 NY
B0 = {"levels": ["pd", "pw"], "event": "break", "dir": "with", "stop_atr": 2.0,
      "max_trades_per_day": 1, "max_hold_bars": 0, "flat_hour": 16.5}
FB = [
    {"bias_pd": 1}, {"bias_pw": 1}, {"trend_dir": 1}, {"pos_ref": "wk", "pos_lo": 0.5},
    {"er_len": 16, "er_min": 0.15}, {"vr_lo": 1.0},
    {"sess_start": 2.0, "sess_end": 11.0}, {"min_exc_atr": 0.5},
]
run_configs("H8", "pdpw_break_filters", "f1_level_event", "15m", [{**B0, **f} for f in FB],
            keys=["bias_pd", "bias_pw", "trend_dir", "pos_ref", "er_len", "vr_lo", "sess_start",
                  "min_exc_atr"])
print("configs so far:", n_configs())
