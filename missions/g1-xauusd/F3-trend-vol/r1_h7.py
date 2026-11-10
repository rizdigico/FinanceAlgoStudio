from runlib import run, show
allrows = []
# H7: pullback entries vs breakout entries inside the same trend (EMA 24/240 on 1h), same exit (trend flips) with optional max hold.
# mode 0 = pullback of k ATR(24) from the rolling 48-bar extreme; mode 1 = touch of EMA(m); mode 2 = breakout of the prior N-bar extreme.
cfg = [{"mode": 0, "k": k, "maxhold": mh} for k in (1.0, 2.0) for mh in (0, 120)]
cfg += [{"mode": 1, "ema_m": m, "maxhold": mh} for m in (24, 48) for mh in (0, 120)]
cfg += [{"mode": 2, "nbars": nb, "maxhold": mh} for nb in (48, 120) for mh in (0, 120)]
allrows += run("H7", 1, "f3_pullback", cfg, "1h", "pullback / EMA touch / breakout entries in EMA 24/240 trend")
show(allrows)
