"""D1: sequence models. Meta-label task on the break events (CNN, GRU) and next-H-hour direction
(CNN on 1h bars, GRU on 1h bars, CNN on 15m bars).  Bounded: 6 configurations, ~1 h CPU."""
import sys
import runlib as R
import seq as Q

T = 1 / 3
R.run_configs("D1_seq_meta", [{"model": "cnn_meta", "top_frac": T}, {"model": "gru_meta", "top_frac": T}])
S = Q.F5Seq()
R.run_configs("D1_seq_dir_1h", [
    {"H": 4, "arch": "cnn", "L": 48, "train_stride": 1, "min_train": 6000},
    {"H": 4, "arch": "gru", "L": 48, "train_stride": 1, "min_train": 6000},
    {"H": 8, "arch": "cnn", "L": 48, "train_stride": 1, "min_train": 6000},
], setup="f5_seq", freq="1h", strategy=S)
R.run_configs("D1_seq_dir_15m", [
    {"H": 8, "arch": "cnn", "L": 64, "train_stride": 4, "min_train": 12000, "epochs": 6},
], setup="f5_seq", freq="15m", strategy=S)
