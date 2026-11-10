# Market-structure toolkit

Causal, numba-fast building blocks for price-action / ICT / SMC-style hypotheses, plus one
generic strategy that turns their events into trades the same way every time.

| Module | What |
|---|---|
| `rizalgo.features.sessions` | DST-aware clocks, trading day/week/month, named windows, session statistics |
| `rizalgo.features.levels` | Previous day/week/month levels, opening ranges, round numbers, pivots, level interactions |
| `rizalgo.features.structure` | Swings, structure breaks, fair value gaps, order blocks, displacement, sweeps, equal highs/lows, volatility and regime helpers, multi-timeframe alignment |
| `rizalgo.strategies.events` | `Setup`, setup registry, reusable filters, seven reference setups, `EventStrategy` |
| `tests/features/` | Prefix-invariance (causality) tests, micro cases, engine tests, speed test |

Everything is subject to the lab rules (`CLAUDE.md`): evaluate configurations only through
`rizalgo.lab.trial` / `lab.validate`, never touch the lockbox, and never tune thresholds on data
you are not allowed to look at.

## 1. Conventions that apply everywhere

**Causality.** The value at index `i` depends only on bars `0..i`. "Known at" in the reference
below says when a value first appears. Features that need later bars to be recognised (a swing)
are exposed only after those bars have closed. This is enforced by a prefix-invariance test
(section 7): compute on a series and on truncations of it; the common prefix must be identical.

**Time.** `ts` is the bar OPEN time in nanoseconds UTC; a bar covers `[ts, ts + bar_ns)` and
is known at its close. A decision made at the close of bar `i` is executed in bar `i+1`.
Clock-hour tests (windows, sessions) classify a bar by its open time. Bar length always comes
from `bars.freq` (`bar_ns_of(bars)`), never from the data.

**Prices.** `BarData` helpers use mid prices (`mid_o/h/l/c`). Level arrays are plain float64
arrays; NaN means "not available yet". Arrays you pass in must be contiguous float64 or are
converted.

**Return values.** Multi-output functions return `NamedTuple`s of per-bar arrays (length `n`).
Event flags are `bool`, directions are `int8` (+1 / -1 / 0), indices are `int64` with -1 for
"none", prices are `float64` with NaN for "none".

**Units.** Prices are in price units (dollars for XAUUSD). `*_atr` values are in ATR units.
ATR is `rizalgo.features.rolling.atr` (simple mean of true range, includes bar `i`).

## 2. `features/sessions.py`

### Clocks and trading days

| Function | Definition | Known at |
|---|---|---|
| `local_clock(ts_ns, tz) -> (hour, weekday, local_day)` | `hour`: float64 local hour in [0, 24) (9.5 = 09:30); `weekday`: int8, Monday = 0; `local_day`: int64 days since 1970-01-01 of the local date. UTC offsets come from exact transition instants found with `zoneinfo` (one lookup per UTC day plus bisection per change, then `searchsorted`), so a bar is always on the right side of a DST change. | bar open |
| `weekday_of_day(day)` | Weekday (Monday = 0) of a day number | |
| `trading_day(ts_ns) -> int64` | The gold/FX trading day, rolling at 17:00 America/New_York. The id is the New York calendar date (days since epoch) on which the day CLOSES, so Sunday 18:00 NY already belongs to the "Monday" trading day and a weekend never splits a day | bar open |
| `trading_week(ts_ns)` | `(trading_day + 3) // 7`: Monday-based week of the trading-day id, i.e. Sunday 17:00 NY to Friday 17:00 NY | bar open |
| `trading_month(ts_ns)` | Months since 1970-01 of the trading-day id's calendar month (the month's first trading day starts on the previous calendar day at 17:00 NY) | bar open |

```python
hour, wd, day = local_clock(bars.ts, "America/New_York")
td = trading_day(bars.ts)            # one id per 17:00-to-17:00 NY day
weekday_of_day(td)                   # 0 = Monday ... 4 = Friday
```

### Windows

`in_window(ts_ns, tz, start_hour, end_hour) -> bool`: True where the bar OPENS inside the local
window `[start, end)`. `start > end` crosses midnight; `end == 0` means 24. `start == end` raises.

`at_clock_time(ts_ns, bar_ns, tz, hour) -> bool`: the bar that contains a clock time
(`open <= hour < close`).

`Window(name, tz, start_hour, end_hour)` has `.mask(ts_ns)` and `.stats(bars)`. Constants (and
the `WINDOWS` dict keyed by name):

| Constant | Zone | Hours |
|---|---|---|
| `ASIA` | Asia/Tokyo | 09:00-15:00 |
| `LONDON` | Europe/London | 08:00-16:30 |
| `NEW_YORK` | America/New_York | 08:00-17:00 |
| `US_CASH` | America/New_York | 09:30-16:00 |
| `KZ_ASIA` | America/New_York | 20:00-00:00 |
| `KZ_LONDON` | America/New_York | 02:00-05:00 |
| `KZ_NY_AM` | America/New_York | 08:30-11:00 |
| `KZ_NY_LUNCH` | America/New_York | 12:00-13:30 |
| `KZ_NY_PM` | America/New_York | 13:30-16:00 |

`Fix(name, tz, hour)` with `.bar(ts_ns, bar_ns)`: `LBMA_AM_FIX` (10:30 London) and
`LBMA_PM_FIX` (15:00 London); the flagged bar is the one containing the fix time.

Because zones are applied per bar, "London 08:00" is 08:00 UTC in winter and 07:00 UTC in
summer, and in the weeks where the US and UK clocks differ (about three weeks in March and one
in late October) the London/New York overlap changes length. The tests pin this down.

### `session_stats(bars, tz, start_hour, end_hour) -> SessionStats`

An *occurrence* of the window is the set of bars that open inside it on one local date (a window
crossing midnight belongs to the date it starts on). It completes at the first bar whose close
reaches the window end. Mid prices.

| Field | Meaning |
|---|---|
| `prev_open/high/low/close` | Latest COMPLETED occurrence (NaN before the first). The completing bar already reports itself |
| `prev_occ` | Occurrence id (local start-day number); compare with `local_clock(...)[2]` to test "is it today's" |
| `bars_since` | Bars since the last bar of that occurrence (0 on the completing bar, -1 none) |
| `dev_open/high/low` | DEVELOPING values of the current occurrence up to and including bar `i`; NaN outside the window |
| `inside` | Bar opens inside the window |
| `completed` | This bar completes an occurrence, or is the first bar seen after one that ended in a data gap |

Known at: the close of bar `i`. `session_stats_arrays(ts, bar_ns, o, h, l, c, tz, start, end)` is the
array form.

```python
asia = ASIA.stats(bars)
london_open = in_window(bars.ts, "Europe/London", 8, 10)
broke_up = london_open & (bars.mid_c > asia.prev_high) & (asia.bars_since >= 0)
```

## 3. `features/levels.py`

### Previous / current period levels

`prev_day_levels(bars)`, `prev_week_levels(bars)`, `prev_month_levels(bars)` ->
`PeriodLevels`; `period_levels(period_ids, o, h, l, c)` for your own non-decreasing ids.

| Field | Meaning |
|---|---|
| `prev_open/high/low/close` | Last completed period that HAD BARS (weekends and holidays are skipped); NaN in the first period |
| `cur_open` | First open of the current period |
| `cur_high/cur_low` | Developing extremes of the current period including bar `i` |
| `new_period` | First bar of a period |
| `period` | The period id |

Periods are trading days / weeks / months from section 2. Known at: the first bar of the new
period for `prev_*`; `cur_*` include bar `i`.

### Opening range

`opening_range(bars, tz, start_hour, minutes) -> OpeningRange`: range of the first `minutes`
after local `start_hour`. Appears only when it completes (the bar whose close reaches
`start_hour + minutes`) and persists until the next day's range completes. Fields: `or_high`,
`or_low`, `or_open`, `complete` (this bar completes it), `today` (the range belongs to the
current local date; use it to ignore a stale range), `dev_high/dev_low` (while forming).

```python
orr = opening_range(bars, "America/New_York", 9.5, 30)
tradable = orr.today & in_window(bars.ts, "America/New_York", 10.0, 15.5)
```

### Round numbers

`round_number_distances(price, step) -> RoundLevels(level_below, level_above, dist_below,
dist_above)`. `level_below` is the largest multiple of `step` that is `<= price` (distance 0 when
exactly on a multiple), `level_above` the smallest multiple strictly above it. Works for any
step (5, 10, 50, 100 dollars...).

### Rolling extremes and pivots

* `prior_high(high, n)` / `prior_low(low, n)`: max / min of the PREVIOUS `n` bars (excludes bar
  `i`); NaN for `i < n`.
* `classic_pivots(high, low, close) -> Pivots(pp, r1, r2, r3, s1, s2, s3)`: elementwise.
  PP = (H+L+C)/3, R1 = 2PP-L, S1 = 2PP-H, R2 = PP+(H-L), S2 = PP-(H-L), R3 = H+2(PP-L),
  S3 = L-2(H-PP). `pivots_from_prev_day(bars)` feeds it the previous completed trading day.

### `level_interactions(high, low, close, level, period=None) -> LevelInteraction`

`level` is a per-bar array that must itself be causal (a prior-day high, a swing...). The side
price comes from is the PREVIOUS close: strictly below = "from below", strictly above = "from
above", equal or NaN = unknown (only `touch` can fire).

| Code (`code` array, int8) | Condition |
|---|---|
| `LI_BREAK_UP` (2) | from below, `high > level` and `close > level` |
| `LI_SWEEP_HIGH` (4) | from below, `high > level` and `close <= level` (traded through, rejected) |
| `LI_BREAK_DOWN` (3) | from above, `low < level` and `close < level` |
| `LI_SWEEP_LOW` (5) | from above, `low < level` and `close >= level` |
| `LI_TOUCH` (1) | none of the above, but `low <= level <= high` |
| `LI_NONE` (0) | otherwise |

Also returned: `touch` (bool), `prior_touches` (int32: earlier touching bars of this same level
value within the current `period`, e.g. `trading_day(ts)`; resets when the period or the level
value changes) and `first_touch`. Known at: the close of bar `i`.

```python
pl = prev_day_levels(bars)
li = level_interactions(h, l, c, pl.prev_high, trading_day(bars.ts))
rejected_pdh = li.code == LI_SWEEP_HIGH
```

## 4. `features/structure.py`

### Volatility and regime

* `atr` (re-exported from `rolling`), `true_range(h, l, c)`.
* `vol_rank(vol, window)`: share of the last `window` values (including the current one) that
  are `<=` the current value. In (0, 1]; NaN until a full NaN-free window exists.
* `range_compression(high, low, n, m)`: True when the current `n`-bar high-low range is the
  narrowest of the last `m` such ranges (ties count).
* `trend_regime(close, atr, ma_len=50, slope_len=10, thr=0.25) -> int8`: `(MA[i] - MA[i-slope_len])
  / ATR[i]` above `thr` is +1, below `-thr` is -1, else 0 (also 0 in warm-up).

### Swings

`swings(high, low, left, right) -> Swings(sh_price, sh_idx, sl_price, sl_idx, sh_new, sl_new)`.

Bar `j` is a swing HIGH if `high[j]` is strictly greater than the `left` highs before it and
greater than or equal to the `right` highs after it (so among equal highs the FIRST is the
swing); swing LOWS mirror this. It needs `j >= left`. It is exposed from bar `j + right`, never
earlier: on that bar `sh_new` is True and `sh_idx == i - right`. `sh_price/sh_idx` hold the last
confirmed swing high (NaN / -1 before the first).

```python
sw = swings(h, l, 3, 3)
last_confirmed_high = sw.sh_price          # safe to use at bar i
```

### Market structure

`market_structure(high, low, close, left=3, right=3, sw=None) -> MarketStructure`

* A bullish break is the first CLOSE above the last confirmed swing high; a newly confirmed swing
  replaces it, and each swing can be broken once. Bearish mirrors it on swing lows.
* `trend` (int8) is the sign of the latest break; 0 until the first one.
* With trend +1 an up-break is a BOS and a down-break is a CHoCH (the trend flips on the same
  bar); symmetrically for trend -1. With trend 0 the first break is a BOS and sets the trend.
* Fields: `trend`, `bos`, `choch` (direction of the event on that bar), `break_level`,
  `break_swing_idx`, `seq_trend` (swing-sequence view: +1 when the last two swing highs AND the
  last two swing lows are rising, -1 when both are falling, else 0) and `sw`.

Known at: the close of the breaking bar.

### Displacement

`displacement(open, high, low, close, atr, k=1.5, close_frac=0.25) -> int8` (+1 / -1 / 0): range
at least `k` times the ATR of the PREVIOUS bar (so a bar cannot inflate its own yardstick), body
in the same direction, close within `close_frac` of the range from the extreme.

### Fair value gaps

`fair_value_gaps(high, low, close, min_size=0.0, max_age=500, atr_arr=None, min_atr=0.0,
max_active=16) -> FVGResult`

* Bullish when `low[i] > high[i-2]`; zone `[high[i-2], low[i]]` (support). Bearish when
  `high[i] < low[i-2]`; zone `[high[i], low[i-2]]` (resistance). Known at the close of bar `i`.
* Kept only if size >= `min_size` (price units) and, when `min_atr > 0`, >= `min_atr * ATR[i]`.
* A gap is evaluated only against bars AFTER its creation. Mitigation (first return into the
  gap): bullish `low <= top`, bearish `high >= bottom`. Full fill: bullish `low <= bottom`,
  bearish `high >= top`; the gap is dropped. A gap also dies after `max_age` bars (age
  `> max_age`) and the stack keeps at most `max_active` gaps (oldest dropped). Zones are never
  shrunk by partial fills.
* Per bar: `bull_top/bull_bottom/bull_age/bull_size_atr` = nearest unfilled bullish gap BELOW
  price (zone top `<= close`; NaN / -1 if none), `bear_*` = nearest unfilled bearish gap ABOVE
  price (zone bottom `>= close`); `in_bull` (bottom `<= close < top`) / `in_bear`
  (bottom `< close <= top`); events `new_bull/new_bear`, `mit_bull/mit_bear` (with
  `mit_*_top/bottom` of the closest zone), `fill_bull/fill_bear`; counts `n_bull/n_bear`.

### Order blocks

`order_blocks(open, high, low, close, atr, left=3, right=3, k=1.5, close_frac=0.25,
ob_lookback=10, disp_lookback=3, max_age=500, max_active=8, use_body=False, ms=None, disp=None)
-> OrderBlocks`

* On a break (BOS or CHoCH) of direction `d` at bar `i`, take the most recent displacement bar of
  direction `d` within `disp_lookback` bars (none: no block). The block is the last
  opposite-direction candle before it within `ob_lookback` bars (a bearish candle for a bullish
  break). Zone = that candle's high-low, or its body with `use_body`. A candle becomes a block once.
* Lifecycle: dropped at the first retest (bullish `low <= top`, bearish `high >= bottom`), when
  invalidated by a close through the far edge (`inval_*`), or after `max_age` bars.
* Per bar: `bull_top/bull_bottom/bull_age/bull_idx` = nearest un-retested bullish block below
  price (top `<= close`), `bear_*` above price; `in_bull/in_bear`; events `new_*`, `retest_*`
  (with `rt_*` zone), `inval_*`; counts `n_*`.
* Pass `ms=` / `disp=` to reuse earlier results.

### Liquidity sweeps and equal levels

`liquidity_sweeps(high, low, close, ref_high, ref_low, atr_arr=None) -> Sweeps`: `sweep_high`
is `high > ref_high and close <= ref_high`, `sweep_low` is `low < ref_low and close >= ref_low`.
`side` is the implied trade (+1 a low was swept = bullish, -1 a high = bearish, 0 none or both);
`exc_high/exc_low/excursion` are the excursions in ATR units (price units without `atr_arr`).
The references must be known BEFORE the bar: prior day/week/session high, last swing, equal-high
pool (shifted by one bar, see below).

`equal_levels(sw, high, low, close, tol=0.0, atr_arr=None, tol_atr=0.0, max_age=2000,
max_pools=8) -> EqualLevels`: each newly confirmed swing joins the closest tracked pool within
`tol + tol_atr * ATR[i]`, else starts one. Pool level is the highest member (lowest for lows).
A pool dies when price trades more than the tolerance beyond its level (a sweep) or after
`max_age` bars without a new member. Only pools with >= 2 members are reported:
`eqh_level/eqh_count/eqh_age` = nearest pool at or above the close, `eqh_new` (a swing joined a
pool), `eqh_swept` and `eqh_swept_level` (the pool is already gone from `eqh_level` on the sweep
bar; use `eqh_swept_level` or `shift(eqh_level, 1)` as the reference for `liquidity_sweeps`);
`eql_*` mirrors it for lows.

### Multi-timeframe

* `htf_index(ltf_ts, ltf_bar_ns, htf_ts, htf_bar_ns)`: for each low-timeframe bar, the index of the
  latest higher-timeframe bar with `htf_ts + htf_bar_ns <= ltf_ts + ltf_bar_ns`, i.e. one that has
  CLOSED by the LTF bar's close; -1 if none.
* `htf_align(ltf_ts, ltf_bar_ns, htf_ts, htf_bar_ns, htf_values)`: maps values onto LTF bars with
  that index. Float64 output (bool and int inputs become 0/1 floats), NaN before the first
  closed HTF bar, 1-D or 2-D. The mapped value lags by up to one HTF bar; an unfinished HTF bar is
  never used.
* `htf_align_events(...)`: as above for event flags, but the value appears only on the first LTF
  bar after each HTF close.
* `on_timeframe(bars, freq, fn)`: `htf = resample(bars, freq)` (`rizalgo.data.store.resample`),
  `fn(htf)` may return an array, (named) tuple or dict of arrays (nested is fine), and the result
  is aligned back to `bars`. Index-valued fields (swing indices) keep HTF bar numbering.

```python
# 1h trend regime and 1h fair value gaps on 5-minute bars
bias = on_timeframe(bars, "1h", lambda b: trend_regime(b.mid_c, atr(b.mid_h, b.mid_l, b.mid_c, 14)))
fvg1h = on_timeframe(bars, "1h", lambda b: fair_value_gaps(b.mid_h, b.mid_l, b.mid_c, 0.0, 200))
```

## 5. `strategies/events.py`

### Fill and timing rules that matter

These are the engine's rules (`rizalgo.engine.kernel`, default pessimistic mode):

1. **Decision at close, execution next bar.** A decision at the close of bar `i` is acted on from
   bar `i+1`; a market order fills at the next open (buys at the ask, sells at the bid).
2. **Pending orders live one bar.** A stop or limit entry is working during bar `i+1` only; a
   strategy that still wants it must issue it again at the close of `i+1`. `EventStrategy` does
   this for `entry_ttl` bars and keeps its own simulation of whether the order filled.
3. **Stop entries** trigger when the ask (buy) / bid (sell) reaches the price and fill at the
   price, or at the open if the bar gaps through it.
4. **Limit entries** need price to trade THROUGH the level (`ask_low < price` for a buy;
   touching is not enough), and fill at the better of the price and the open.
5. **Protective stop and take-profit** travel with the entry. A long is stopped when the bid low
   reaches the stop (fill at the stop, or the open if gapped); a short when the ask high does.
   Take-profit needs `high > take` (strict). If both are reachable in one bar the stop wins. A
   position opened by a market order can be stopped or take profit in its entry bar; a
   position opened by a stop/limit order can be stopped in its entry bar but never takes profit
   in it.
6. Costs and slippage come from `configs/costs.yaml` through the engine; the strategy knows
   nothing about them.

### `risk_units(capital, risk_frac, stop_distance, q2a)`

`units = capital * risk_frac / (stop_distance * q2a)` (0 for a non-positive distance). Scalars or
arrays. A stop-out then loses `risk_frac` of `capital` exactly when the fill is at the reference
price; gaps through the stop, slippage and costs make it differ.

### Setups

```python
@dataclass
class Setup:
    long: np.ndarray            # bool, fires at the CLOSE of this bar
    short: np.ndarray
    stop_long: np.ndarray | None = None     # protective stop per bar; None/NaN -> stop_atr * ATR
    stop_short: np.ndarray | None = None
    entry_long: np.ndarray | None = None    # order price for stop/limit entries
    entry_short: np.ndarray | None = None
    entry_kind: int | str = "market"        # "market" | "stop" | "limit"
```

Order prices are used as the order itself: a buy order is compared with the ASK, a sell order with
the BID. Levels computed from mid prices therefore carry half a spread of imprecision.

A setup function has the signature `setup(bars, ctx, params) -> Setup`, is registered with
`@register_setup(name, defaults)` and must be causal.

```python
import numpy as np

from rizalgo.strategies.events import Setup, register_setup, filter_session
from rizalgo.features.levels import prev_day_levels, round_number_distances
from rizalgo.features.structure import atr, liquidity_sweeps

@register_setup("pdl_sweep_long_ny", {"min_sweep_atr": 0.1, "max_trades_per_day": 1})
def pdl_sweep_long_ny(bars, ctx, p):
    """Sweep of the prior-day low in the New York morning killzone: long, stop under the wick."""
    h, l, c = bars.mid_h, bars.mid_l, bars.mid_c
    a = atr(h, l, c, int(p["atr_len"]))
    pl = prev_day_levels(bars)
    sw = liquidity_sweeps(h, l, c, pl.prev_high, pl.prev_low, a)
    ok = filter_session(bars, "kz_ny_am")
    long = sw.sweep_low & (sw.exc_low >= p["min_sweep_atr"]) & ok
    return Setup(long, np.zeros(len(c), bool), stop_long=l - 0.1 * a)
```

Rules for a new setup:

1. Every array at bar `i` must be a function of bars `0..i` (ctx and params are fine).
   Run the prefix-invariance test on it (section 7); a setup without that test is not done.
2. `defaults` are merged under the management defaults and under caller overrides, so a setup can
   set management defaults too (`max_trades_per_day`, `target_r`, ...).
3. **If you change a setup that a mission already used, register it under a new name**
   (`..._v2`). The trial ledger identifies a configuration by the strategy name and parameters, not by
   the code.
4. Setup parameters must be JSON-serialisable (they are written to the trial ledger).

Reusable filters, all returning boolean masks (or a bias array) over the bars:
`filter_session(bars, window)`, `filter_vol_regime(bars, atr_len, window, lo, hi)`,
`htf_bias(bars, freq, ma_len, slope_len, thr, atr_len)` (float +1 / -1 / 0 / NaN) with
`filter_htf_bias(bias, direction)`.

### Reference setups

Each is a few lines and is meant as a worked example, not a claim of edge. Defaults were set for
gold on 1-5 minute bars and have not been tuned on any data.

| Name | Idea | Entry |
|---|---|---|
| `pdh_sweep_reversal` | Trade through the prior-day high/low and close back inside | market; stop beyond the wick |
| `pdh_breakout` | First close beyond the prior-day high/low (after at most `max_prior_touches` earlier touches) | market; stop `stop_beyond_atr` back inside the level |
| `asia_london_breakout` | Close beyond the completed Tokyo-session range in the first London hours | market; stop at the opposite side of the range |
| `fvg_retest_htf` | HTF trend regime plus a retest of the nearest same-direction fair value gap | limit at the gap edge; stop beyond the gap |
| `bos_ob_retest` | Structure break with displacement, retest of the order block in the trend direction | limit at the block edge; stop beyond the block |
| `orb_vol` | Opening-range breakout with range-size and ATR-rank filters | stop order at the nearer range extreme; stop at the other side |
| `round_number_rejection` | Sweep of the nearest round number (step `step`) with a close back on the near side | market; stop beyond the bar |

### `EventStrategy`

`EventStrategy(setup=None, **overrides)` is a `Strategy` (`name = "event"`); the setup name
lives in the parameters, so the trial ledger tells configurations apart. Use it with
`lab.trial("mission", EventStrategy("orb_vol"), {...}, ["XAUUSD"], "5m")`; the CLI strategy
registry (`library.REGISTRY`) does not list it.

| Parameter | Default | Meaning |
|---|---|---|
| `setup` | `pdh_sweep_reversal` | Registered setup name |
| `atr_len` | 14 | ATR length for the default stop |
| `stop_atr` | 1.5 | Stop distance in ATRs when the setup gives no stop |
| `target_r` | 0.0 | Take-profit at this multiple of the initial risk (0 = none) |
| `max_hold_bars` | 0 | Flatten after this many bars in the trade (0 = no limit) |
| `flat_hour`, `flat_tz` | `None`, New York | Flatten at this local clock hour; from then to local midnight no new entries |
| `max_trades_per_day` | 0 | Entries per trading day (17:00 NY roll; 0 = unlimited) |
| `risk_frac` | 0.005 | Fraction of `ctx.capital` lost if the stop is hit |
| `cooldown_bars` | 0 | After an exit in bar `x`, only decisions at bars `>= x + cooldown_bars` |
| `breakeven_at_r` | 0.0 | Move the stop to the entry price once price is this many R in profit, judged on bars after the entry bar (0 = off) |
| `entry_ttl` | 1 | Bars a stop/limit order stays working (re-issued each bar) |
| `max_leverage` | 20 | Cap on notional / capital (0 = no cap) |

Behaviour in detail:

* One position at a time. A new signal while a position is open is ignored. Long and short on the
  same bar cancel each other (no trade). A signal whose stop is on the wrong side of the entry
  (or has zero distance) is skipped.
* Entry reference price: the order price for stop/limit entries; the bar's close ask (long) /
  bid (short) for market entries. Stop distance, units, stop and take-profit are all measured
  from it. `target_r` places the take-profit at `ref +/- target_r * distance`.
* Time exits: `flat_hour` flattens at the first bar open at or after that local time; the
  decision is made at the close of the bar that ends at the flat hour. `max_hold_bars = N`
  means the position is open during N bars and exits at the open of the next. A position is
  also flattened if the local date changes (safety net across data gaps).
* `max_trades_per_day` counts fills against the trading day of the fill bar and blocks a decision
  if the trading day of the NEXT bar's open already has the maximum.
* A new signal replaces a working stop/limit order; without one the order is re-issued until
  `entry_ttl` bars have passed or an entry becomes disallowed (flat hour, trade cap).
* `simulate(bars, params, ctx) -> (Signals, SimTrace)` also returns the strategy's own record
  (`pos`, `ev` bit flags: 1 entry, 2 stop, 4 take-profit, 8 time exit, `px`). The tests assert it
  equals the engine's trades bar for bar. `signals(...)` returns only the Signals.

Assumptions of the built-in tracking: `ExecConfig(pessimistic=True)`, `delay_bars=0`,
`skip_prob=0`. Under the G5 stresses that delay or skip entries the engine still executes the
emitted orders, but the strategy's idea of "am I in a trade" no longer matches, so trade caps,
cooldowns and time exits become approximate. Slippage and commissions do not change the
trigger conditions, so tracking stays exact; they do make realised risk slightly exceed
`risk_frac`.

## 6. Choices between conventions

| Topic | Choice | Why |
|---|---|---|
| Swing ties | strict on the left, non-strict on the right (first of equal highs wins) | One swing per equal-high pair, so rounded prices do not erase swings |
| Swing confirmation | at `j + right`, `j >= left` | Never exposes an unconfirmed swing |
| Trend state | sign of the latest break, flips on CHoCH at once; `seq_trend` is the swing-sequence view | Keeps trend and BOS/CHoCH events consistent; the sequence rule alone flickers |
| Trading day id | NY date on which the day closes | Sunday evening belongs to Monday; weekends never split a day |
| Previous period | last period that had bars | Holidays and weekends are skipped |
| Window membership | by bar open time; completion when the bar close reaches the end | Matches "known at the close of the bar" |
| FVG zone and fill | zone never shrinks; fill needs a trade through the far edge | Simple, reproducible; partial fills are the mitigation event |
| FVG "nearest" | bullish: top <= close; bearish: bottom >= close; inside is a separate flag | Zones that contain the close are neither above nor below |
| Order block | single use: removed at its first retest or invalidation | A first-retest event is what the setups trade |
| Equal levels | sweep means beyond the level by more than the tolerance | A second peak a hair above the first is part of the pool, not a sweep of it |
| Round number below | `<= price` (distance 0 on a multiple), above strictly greater | One unambiguous partition |
| HTF alignment | latest HTF bar CLOSED by the LTF bar's close (inclusive) | Equal times are known together; developing HTF bars are never used |
| Displacement yardstick | ATR of the previous bar | A bar cannot dilute its own threshold |
| `flat_hour` entries | blocked from the flat hour until local midnight | Simple, local-day based; use another `flat_tz` to shift the day |

## 7. Testing a feature or setup for causality

`tests/features/synth.py` provides `make_bars` (synthetic gold-like bars with weekends, daily
breaks, jumps), `bars_from_ohlc` (hand-built bars) and `assert_prefix_invariant(fn, bars, cuts)`:

```python
def test_my_feature_is_causal(bars5, cuts):
    assert_prefix_invariant(lambda b: my_feature(b), bars5, cuts, "my_feature")
```

It computes `fn` on the full series and on truncations, flattens every array in the result, and
requires the common prefix to match exactly (NaN-aware). For multi-timeframe code add cuts in the
middle of an HTF bucket (see `_htf_cuts` in `test_prefix.py`). Hand-built micro cases with known
answers belong next to it (swing confirmed exactly `right` bars later, a gap created / entered /
filled...). `test_prefix.py` also contains negative controls proving the checker fails on
look-ahead.

Run: `.venv/bin/python -m pytest tests/features -q`. The speed test
(`tests/features/test_perf.py`) builds 2,000,000 one-minute bars and asserts generous bounds.

## 8. Known limitations

* **Engine, not toolkit:** a limit entry that gaps through BOTH the limit and the protective stop
  is filled at the (better) open and then stopped at the STOP price, which can book a profit
  (`kernel.simulate`, same-bar stop-out after a pending fill uses `cur_stop`, not
  `min(cur_stop, open)`). It is rare on liquid hours but exists; check limit-entry results for
  trades that exit by stop with a positive PnL.
* **DST inside a bar:** window completion uses local seconds-of-day arithmetic from the bar open
  plus the bar length, so a bar that spans a DST change is off by an hour. FX/gold are closed
  at those instants; crypto-style 24/7 data would need care.
* **Daily resample vs trading day:** `resample(bars, "1d")` buckets start at a fixed 22:00 UTC,
  which is 17:00 New York only in winter (in summer 17:00 NY is 21:00 UTC). For daily levels use
  `prev_day_levels`; `on_timeframe(..., "1d", ...)` is one hour off in summer.
* **HTF values lag:** only closed higher-timeframe bars are used, so a 1h feature on 5m bars is
  up to 55 minutes old. Developing HTF highs/lows are not available through `on_timeframe`.
* **Structure is one definition among many:** swings with fixed `left/right`, breaks on closes,
  one break per swing, order blocks tied to displacement. Variants (wick breaks, internal vs
  external structure, premium/discount zones, breaker blocks, multi-use order blocks) are not
  implemented.
* **Bounded stacks:** FVGs (16), order blocks (8) and equal-level pools (8 per side) are bounded;
  older zones are dropped silently when the stack is full.
* **`rolling.atr` fails on empty input** (it is an existing function); the EventStrategy handles an
  empty series, most features that take an ATR do not.
* **One position, fixed capital:** no pyramiding, no partial exits, no compounding of risk with
  equity. Sizing uses `ctx.capital`.
* **Not covered:** stress modes that delay or skip entries (see `EventStrategy` assumptions);
  non-pessimistic execution; sub-bar ordering within the entry bar.
* The reference setups are examples with untuned defaults. Each hypothesis built from them still
  needs a mission card, the ledger, and the gauntlet.
