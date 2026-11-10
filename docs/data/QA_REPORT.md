# Data QA report

Generated 2026-11-10 12:39 UTC by `rizalgo.data.qa.report_all()`. 21 symbols, 0 with hard errors.

Checks cover the whole stored history, lockbox period included (integrity only).
Spread columns are bps of mid at the bar close; single-price sources (crypto, LSE,
HistData) store no spread (0.00): theirs is synthetic and applied on load.

| Symbol | OK | Rows | First | Last | Spread med bps | Spread p99 bps | Crossed | OHLC bad | Extreme rets | Scale jumps | Gaps | Open align | Issues |
|---|---|---:|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| ADAUSDT | yes | 3,562,079 | 2020-01-31 | 2026-11-09 | 0.00 | 0.00 | 0 | 0 | 400 | 0 | 1 | - | 3 |
| AVAXUSDT | yes | 3,222,300 | 2020-09-23 | 2026-11-09 | 0.00 | 0.00 | 0 | 0 | 323 | 0 | 1 | - | 2 |
| BCHUSDT | yes | 3,605,760 | 2020-01-01 | 2026-11-09 | 0.00 | 0.00 | 0 | 0 | 561 | 0 | 1 | - | 2 |
| BNBUSDT | yes | 3,547,679 | 2020-02-10 | 2026-11-09 | 0.00 | 0.00 | 0 | 0 | 789 | 0 | 1 | - | 2 |
| BTCUSDT | yes | 3,605,760 | 2020-01-01 | 2026-11-09 | 0.00 | 0.00 | 0 | 0 | 629 | 0 | 1 | - | 2 |
| DE40 | yes | 2,305,689 | 2015-01-02 | 2026-11-06 | 0.00 | 0.00 | 0 | 0 | 303 | 0 | 27 | 98% @ 00:02 | 2 |
| DOGEUSDT | yes | 3,330,180 | 2020-07-10 | 2026-11-09 | 0.00 | 0.00 | 0 | 0 | 1552 | 0 | 1 | - | 3 |
| DOTUSDT | yes | 3,268,380 | 2020-08-22 | 2026-11-09 | 0.00 | 0.00 | 0 | 0 | 280 | 0 | 1 | - | 2 |
| ETHUSDT | yes | 3,605,760 | 2020-01-01 | 2026-11-09 | 0.00 | 0.00 | 0 | 0 | 483 | 0 | 1 | - | 2 |
| EURUSD | yes | 4,362,202 | 2015-01-01 | 2026-11-09 | 0.00 | 0.00 | 0 | 0 | 202 | 0 | 9 | 98% @ 17:04 | 2 |
| GBPUSD | yes | 1,851,833 | 2015-01-02 | 2019-12-31 | 0.00 | 0.00 | 0 | 0 | 212 | 0 | 4 | 92% @ 17:00 | 2 |
| JP225 | yes | 3,519,280 | 2015-01-01 | 2026-11-06 | 0.00 | 0.00 | 0 | 0 | 80 | 0 | 23 | 85% @ 18:00 | 3 |
| LINKUSDT | yes | 3,582,240 | 2020-01-17 | 2026-11-09 | 0.00 | 0.00 | 0 | 0 | 372 | 0 | 1 | - | 2 |
| LTCUSDT | yes | 3,586,551 | 2020-01-09 | 2026-11-09 | 0.00 | 0.00 | 0 | 0 | 473 | 0 | 3 | - | 2 |
| SOLUSDT | yes | 3,228,060 | 2020-09-14 | 2026-11-09 | 0.00 | 0.00 | 0 | 0 | 444 | 0 | 3 | - | 2 |
| UK100 | yes | 3,411,524 | 2015-01-02 | 2026-11-06 | 0.00 | 0.00 | 0 | 0 | 252 | 0 | 42 | 94% @ 23:02 | 2 |
| US30 | yes | 37,303 | 2026-10-01 | 2026-11-09 | 0.38 | 0.43 | 0 | 0 | 1 | 0 | 0 | - | 1 |
| US500 | yes | 3,670,715 | 2015-01-01 | 2026-11-06 | 0.00 | 0.00 | 0 | 0 | 557 | 0 | 21 | 96% @ 18:00 | 2 |
| USTEC | yes | 3,995,625 | 2015-01-01 | 2026-11-06 | 0.00 | 0.00 | 0 | 0 | 627 | 0 | 22 | 91% @ 18:00 | 3 |
| XAUUSD | yes | 4,122,194 | 2015-01-01 | 2026-11-09 | 0.00 | 0.00 | 0 | 0 | 425 | 0 | 28 | 97% @ 18:00 | 2 |
| XRPUSDT | yes | 3,590,859 | 2020-01-06 | 2026-11-09 | 0.00 | 0.00 | 0 | 0 | 860 | 0 | 3 | - | 2 |

## Sources and price labels

Every symbol with `bid_ask: false` stores its single price in BOTH the bid and the ask
columns and gets a synthetic, symmetric spread from `configs/costs.yaml` (`spread_bps`,
full spread in bps of price) when loaded. Only Dukascopy bars carry a real spread.

| Symbol | Vendor | Vendor symbol | Price | Synthetic spread bps |
|---|---|---|---|---:|
| ADAUSDT | binance_um | ADAUSDT | one price per bar: trade price | 2 |
| AVAXUSDT | binance_um | AVAXUSDT | one price per bar: trade price | 2 |
| BCHUSDT | binance_um | BCHUSDT | one price per bar: trade price | 2 |
| BNBUSDT | binance_um | BNBUSDT | one price per bar: trade price | 2 |
| BTCUSDT | binance_um | BTCUSDT | one price per bar: trade price | 0.5 |
| DE40 | histdata | GRXEUR | one price per bar: the BID only (HistData publishes no ask) | 1.5 |
| DOGEUSDT | binance_um | DOGEUSDT | one price per bar: trade price | 2 |
| DOTUSDT | binance_um | DOTUSDT | one price per bar: trade price | 2 |
| ETHUSDT | binance_um | ETHUSDT | one price per bar: trade price | 0.8 |
| EURUSD | lse | forex:EUR_USD | one price per bar: the MID of bid and ask (verified against Dukascopy bid/ask) | 1 |
| GBPUSD | lse | forex:GBP_USD | one price per bar: the MID of bid and ask (verified against Dukascopy bid/ask) | 1.2 |
| JP225 | histdata | JPXJPY | one price per bar: the BID only (HistData publishes no ask) | 3 |
| LINKUSDT | binance_um | LINKUSDT | one price per bar: trade price | 2 |
| LTCUSDT | binance_um | LTCUSDT | one price per bar: trade price | 2 |
| SOLUSDT | binance_um | SOLUSDT | one price per bar: trade price | 2 |
| UK100 | histdata | UKXGBP | one price per bar: the BID only (HistData publishes no ask) | 2 |
| US30 | dukascopy | USA30IDXUSD | true bid and ask bars | from bars |
| US500 | histdata | SPXUSD | one price per bar: the BID only (HistData publishes no ask) | 1.5 |
| USTEC | histdata | NSXUSD | one price per bar: the BID only (HistData publishes no ask) | 1.5 |
| XAUUSD | lse | commodities:XAU/USD | one price per bar: the MID of bid and ask (verified against Dukascopy bid/ask) | 3 |
| XRPUSDT | binance_um | XRPUSDT | one price per bar: trade price | 2 |

## Source cross-checks

Close of source A against source B on common minutes. `diff` is (A - B) / B in bps.
`corr lag k` is the correlation of 1-minute returns of A at t with B at t - k minutes
(a peak at lag 0 means the bars are aligned; at +-1 they are shifted by a minute).

| Check | Overlap (min) | Median diff bps | Mean abs diff bps | p99 abs diff bps | corr lag -1 | corr lag 0 | corr lag +1 |
|---|---:|---:|---:|---:|---:|---:|---:|
| EURUSD LSE vs Dukascopy ask | 58,845 | -0.133 | 0.204 | 0.97 | -0.034 | 0.987 | -0.027 |
| EURUSD LSE vs Dukascopy bid | 58,845 | 0.133 | 0.201 | 0.93 | -0.035 | 0.989 | -0.029 |
| EURUSD LSE vs Dukascopy mid | 58,845 | 0.000 | 0.137 | 0.75 | -0.034 | 0.990 | -0.028 |
| EURUSD LSE vs HistData bid 2019 | 368,451 | 0.135 | 0.175 | 0.81 | -0.028 | 0.978 | -0.019 |
| GBPUSD LSE vs HistData bid 2019 | 368,438 | 0.401 | 0.477 | 2.57 | -0.027 | 0.968 | -0.014 |
| XAUUSD LSE vs HistData bid 2019 | 352,560 | 1.058 | 1.065 | 1.50 | -0.028 | 0.997 | -0.027 |

- EURUSD LSE vs Dukascopy ask: LSE EURUSD (mid-price bars) against Dukascopy ask (true bid/ask bars)
- EURUSD LSE vs Dukascopy bid: LSE EURUSD (mid-price bars) against Dukascopy bid (true bid/ask bars)
- EURUSD LSE vs Dukascopy mid: LSE EURUSD (mid-price bars) against Dukascopy mid (true bid/ask bars)
- EURUSD LSE vs HistData bid 2019: stored EURUSD 2019 (LSE mid-price bars) against HistData bid bars
- GBPUSD LSE vs HistData bid 2019: stored GBPUSD 2019 (LSE mid-price bars) against HistData bid bars
- XAUUSD LSE vs HistData bid 2019: stored XAUUSD 2019 (LSE mid-price bars) against HistData bid bars

Time alignment, day by day (best shift of the second source among 0, -60, +60 minutes):

| Check | Weekdays | Best-shift transitions (first day, shift) | Median corr | Min corr |
|---|---:|---|---:|---:|
| EURUSD HistData 2016 vs LSE | 260 | 2016-01-04 -> +0 | 0.984 | 0.778 |
| EURUSD HistData 2019 vs LSE | 259 | 2019-01-02 -> +0 | 0.978 | 0.820 |
| EURUSD HistData 2022 vs LSE | 260 | 2022-01-03 -> +0; 2022-12-26 -> -60; 2022-12-27 -> +0 | 0.994 | -0.034 |
| EURUSD HistData 2025 vs LSE | 261 | 2025-01-01 -> +0 | 0.988 | 0.595 |
| US500 HistData 2019 vs LSE SP500 futures | 258 | 2019-01-02 -> +0 | 0.890 | 0.562 |

## Vendor notes (read before trusting a series)

- **Dukascopy was closed to this machine, and only polite access works.** After 2 months of
  EURUSD (2015-01, 2015-02) the datafeed answered HTTP 503 (107-byte body), then
  `429 {"error": "Too Many Requests. For instructions, see:
  https://wiki.dukascopy.com/en/development/data-export/"}` to every request, including single
  polite ones, for about two hours. That page moves bulk access to a requester-pays AWS S3
  bucket that needs paid AWS credentials. From about 12:28 UTC on 2026-11-10 slow requests were
  answered again (12 requests 20 s apart: 11 x 200, the first 503; then a run at one request
  per 3 s over several hours, see `data/logs/dukascopy_us30.log`). It is used only for US30,
  which no free source covers at 1 minute, always in polite mode. The raw files of the two
  EURUSD months are kept in `data/raw/dukascopy/` and `data/xcheck/EURUSD_dukascopy_2015.parquet`
  (used for the cross-checks above); the stored EURUSD series itself is the LSE series.
- **LSE (London Strategic Edge)** supplies FX, metals and energy. Bars are the MID of bid and
  ask built from quotes, time-stamped with the bar open in true UTC (checked: median close
  difference to the Dukascopy mid 0.000 bps, return correlation 0.99 at lag 0 and about 0 at
  +-1 minute, weekly open at 17:00 New York in 97.6 % of weeks across 11 years, volatility
  spike at the 08:30 New York data release at 12:30 UTC in summer and 13:30 in winter).
  `volume` holds the tick count of the minute (the vendor volume is 0 for quotes).
- **HistData** supplies the index CFDs (SPXUSD, NSXUSD, GRXEUR, UKXGBP, JPXJPY). Bid prices
  only. Its F.A.Q. promises a fixed UTC-5 stamp; the data does not follow it: the stamps
  carry a daylight-saving shift that follows the US clock dates in 2015-2018 and the EUROPEAN
  clock dates from 2019 (Sunday open stamped 17:00 for FX and 18:00 for indices all year; in
  the three March weeks between the two clock changes it is 16:00 / 17:00 from 2019 on).
  Converting with a fixed +5 h would shift roughly seven months of every year by an hour (the
  1-minute return correlation with LSE is 0.98 at the right offset and 0.01 at +5 h).
  `histdata.stamp_rule` implements the measured rule; the weekly-open check above re-verifies
  it on every symbol.
- **Index history.** LSE has no 1-minute index CFD history before 2023-02 (cash session only),
  and its `futures` market (S&P 500, Nasdaq 100, Dow, Russell, 24 h) starts 2017-04, so the
  index CFDs stay on HistData. HistData has no Dow Jones: US30 comes from Dukascopy (true
  bid and ask).


## Per-symbol findings

### ADAUSDT

- warn: 400 one-bar returns beyond 2.62% (30 robust sigmas); 29 revert on the next bar; largest: -24.70% at 2025-10-10T21:19:00Z, -23.01% at 2025-10-10T21:18:00Z, -20.62% at 2021-05-19T13:21:00Z
- warn: 1 gaps longer than 60 min; largest: 24.0h after 2026-10-27T23:59:00Z
- warn: 2020: only 336 days with data in a full year

| Year | Rows | Days | Bars/day | % of 24h |
|---|---:|---:|---:|---:|
| 2020 | 483,359 | 336 | 1439 | 99.9 |
| 2021 | 525,600 | 365 | 1440 | 100.0 |
| 2022 | 525,600 | 365 | 1440 | 100.0 |
| 2023 | 525,600 | 365 | 1440 | 100.0 |
| 2024 | 527,040 | 366 | 1440 | 100.0 |
| 2025 | 525,600 | 365 | 1440 | 100.0 |
| 2026 | 449,280 | 312 | 1440 | 100.0 |

### AVAXUSDT

- warn: 323 one-bar returns beyond 2.80% (30 robust sigmas); 17 revert on the next bar; largest: +42.45% at 2025-10-10T21:22:00Z, -31.83% at 2025-10-10T21:18:00Z, +29.64% at 2025-10-10T21:21:00Z
- warn: 1 gaps longer than 60 min; largest: 24.0h after 2026-10-27T23:59:00Z

| Year | Rows | Days | Bars/day | % of 24h |
|---|---:|---:|---:|---:|
| 2020 | 143,580 | 100 | 1436 | 99.7 |
| 2021 | 525,600 | 365 | 1440 | 100.0 |
| 2022 | 525,600 | 365 | 1440 | 100.0 |
| 2023 | 525,600 | 365 | 1440 | 100.0 |
| 2024 | 527,040 | 366 | 1440 | 100.0 |
| 2025 | 525,600 | 365 | 1440 | 100.0 |
| 2026 | 449,280 | 312 | 1440 | 100.0 |

### BCHUSDT

- warn: 561 one-bar returns beyond 2.20% (30 robust sigmas); 49 revert on the next bar; largest: +24.29% at 2021-05-19T13:45:00Z, -23.89% at 2021-05-19T13:58:00Z, +23.50% at 2021-05-19T13:19:00Z
- warn: 1 gaps longer than 60 min; largest: 24.0h after 2026-10-27T23:59:00Z

| Year | Rows | Days | Bars/day | % of 24h |
|---|---:|---:|---:|---:|
| 2020 | 527,040 | 366 | 1440 | 100.0 |
| 2021 | 525,600 | 365 | 1440 | 100.0 |
| 2022 | 525,600 | 365 | 1440 | 100.0 |
| 2023 | 525,600 | 365 | 1440 | 100.0 |
| 2024 | 527,040 | 366 | 1440 | 100.0 |
| 2025 | 525,600 | 365 | 1440 | 100.0 |
| 2026 | 449,280 | 312 | 1440 | 100.0 |

### BNBUSDT

- warn: 789 one-bar returns beyond 1.66% (30 robust sigmas); 65 revert on the next bar; largest: -15.22% at 2021-05-19T13:09:00Z, -13.46% at 2021-05-19T13:21:00Z, -12.06% at 2020-03-12T10:46:00Z
- warn: 1 gaps longer than 60 min; largest: 24.0h after 2026-10-27T23:59:00Z

| Year | Rows | Days | Bars/day | % of 24h |
|---|---:|---:|---:|---:|
| 2020 | 468,959 | 326 | 1438 | 99.9 |
| 2021 | 525,600 | 365 | 1440 | 100.0 |
| 2022 | 525,600 | 365 | 1440 | 100.0 |
| 2023 | 525,600 | 365 | 1440 | 100.0 |
| 2024 | 527,040 | 366 | 1440 | 100.0 |
| 2025 | 525,600 | 365 | 1440 | 100.0 |
| 2026 | 449,280 | 312 | 1440 | 100.0 |

### BTCUSDT

- warn: 629 one-bar returns beyond 1.41% (30 robust sigmas); 43 revert on the next bar; largest: -7.34% at 2020-03-13T02:40:00Z, +7.04% at 2020-03-13T02:31:00Z, -6.93% at 2020-05-10T00:20:00Z
- warn: 1 gaps longer than 60 min; largest: 24.0h after 2026-10-27T23:59:00Z

| Year | Rows | Days | Bars/day | % of 24h |
|---|---:|---:|---:|---:|
| 2020 | 527,040 | 366 | 1440 | 100.0 |
| 2021 | 525,600 | 365 | 1440 | 100.0 |
| 2022 | 525,600 | 365 | 1440 | 100.0 |
| 2023 | 525,600 | 365 | 1440 | 100.0 |
| 2024 | 527,040 | 366 | 1440 | 100.0 |
| 2025 | 525,600 | 365 | 1440 | 100.0 |
| 2026 | 449,280 | 312 | 1440 | 100.0 |

### DE40

- warn: 303 one-bar returns beyond 0.54% (30 robust sigmas); 18 revert on the next bar; largest: -3.53% at 2020-03-16T00:17:00Z, -3.04% at 2020-03-23T00:15:00Z, +2.39% at 2020-03-23T00:18:00Z
- warn: 27 gaps longer than 3 days; largest: 106.0h after 2015-12-30T20:58:00Z, 226.0h after 2017-02-17T20:59:00Z, 106.0h after 2017-12-22T20:59:00Z, 130.7h after 2018-12-21T21:14:00Z, 30458.8h after 2020-06-12T20:14:00Z

| Year | Rows | Days | Bars/day | % of 24h |
|---|---:|---:|---:|---:|
| 2015 | 211,996 | 253 | 838 | 58.2 |
| 2016 | 213,764 | 255 | 838 | 58.2 |
| 2017 | 206,648 | 248 | 833 | 57.9 |
| 2018 | 213,273 | 252 | 846 | 58.8 |
| 2019 | 325,977 | 311 | 1048 | 72.8 |
| 2020 | 151,833 | 140 | 1084 | 75.3 |
| 2023 | 23,170 | 22 | 1053 | 73.1 |
| 2024 | 332,439 | 312 | 1066 | 74.0 |
| 2025 | 335,844 | 312 | 1076 | 74.8 |
| 2026 | 290,745 | 265 | 1097 | 76.2 |

### DOGEUSDT

- warn: 1552 one-bar returns beyond 2.44% (30 robust sigmas); 123 revert on the next bar; largest: +30.26% at 2025-10-10T21:21:00Z, -25.01% at 2025-10-10T21:18:00Z, -23.99% at 2025-10-10T21:20:00Z
- warn: 1 multi-fold daily moves without a one-minute discontinuity (genuine price run, not a scale error): x4.06 on 2021-01-29
- warn: 1 gaps longer than 60 min; largest: 24.0h after 2026-10-27T23:59:00Z

| Year | Rows | Days | Bars/day | % of 24h |
|---|---:|---:|---:|---:|
| 2020 | 251,460 | 175 | 1437 | 99.8 |
| 2021 | 525,600 | 365 | 1440 | 100.0 |
| 2022 | 525,600 | 365 | 1440 | 100.0 |
| 2023 | 525,600 | 365 | 1440 | 100.0 |
| 2024 | 527,040 | 366 | 1440 | 100.0 |
| 2025 | 525,600 | 365 | 1440 | 100.0 |
| 2026 | 449,280 | 312 | 1440 | 100.0 |

### DOTUSDT

- warn: 280 one-bar returns beyond 2.76% (30 robust sigmas); 26 revert on the next bar; largest: -42.84% at 2025-10-10T21:20:00Z, -38.57% at 2025-10-10T21:19:00Z, +26.78% at 2025-10-10T21:24:00Z
- warn: 1 gaps longer than 60 min; largest: 24.0h after 2026-10-27T23:59:00Z

| Year | Rows | Days | Bars/day | % of 24h |
|---|---:|---:|---:|---:|
| 2020 | 189,660 | 132 | 1437 | 99.8 |
| 2021 | 525,600 | 365 | 1440 | 100.0 |
| 2022 | 525,600 | 365 | 1440 | 100.0 |
| 2023 | 525,600 | 365 | 1440 | 100.0 |
| 2024 | 527,040 | 366 | 1440 | 100.0 |
| 2025 | 525,600 | 365 | 1440 | 100.0 |
| 2026 | 449,280 | 312 | 1440 | 100.0 |

### ETHUSDT

- warn: 483 one-bar returns beyond 1.89% (30 robust sigmas); 48 revert on the next bar; largest: +25.45% at 2021-05-19T13:11:00Z, -18.49% at 2021-05-19T13:09:00Z, -12.38% at 2025-02-03T02:07:00Z
- warn: 1 gaps longer than 60 min; largest: 24.0h after 2026-10-27T23:59:00Z

| Year | Rows | Days | Bars/day | % of 24h |
|---|---:|---:|---:|---:|
| 2020 | 527,040 | 366 | 1440 | 100.0 |
| 2021 | 525,600 | 365 | 1440 | 100.0 |
| 2022 | 525,600 | 365 | 1440 | 100.0 |
| 2023 | 525,600 | 365 | 1440 | 100.0 |
| 2024 | 527,040 | 366 | 1440 | 100.0 |
| 2025 | 525,600 | 365 | 1440 | 100.0 |
| 2026 | 449,280 | 312 | 1440 | 100.0 |

### EURUSD

- warn: 202 one-bar returns beyond 0.30% (30 robust sigmas); 7 revert on the next bar; largest: -1.28% at 2015-06-05T12:30:00Z, -1.24% at 2015-11-06T13:30:00Z, +1.03% at 2022-11-10T13:30:00Z
- warn: 9 gaps longer than 3 days; largest: 76.1h after 2015-12-24T18:01:00Z, 78.0h after 2017-12-22T21:59:00Z, 553.0h after 2020-10-23T20:59:00Z, 80.0h after 2020-12-24T14:03:00Z, 80.0h after 2020-12-31T14:01:00Z

| Year | Rows | Days | Bars/day | % of 24h |
|---|---:|---:|---:|---:|
| 2015 | 371,100 | 312 | 1189 | 82.6 |
| 2016 | 372,319 | 312 | 1193 | 82.9 |
| 2017 | 370,893 | 310 | 1196 | 83.1 |
| 2018 | 370,580 | 312 | 1188 | 82.5 |
| 2019 | 369,366 | 311 | 1188 | 82.5 |
| 2020 | 347,402 | 294 | 1182 | 82.1 |
| 2021 | 364,031 | 311 | 1170 | 81.3 |
| 2022 | 368,665 | 311 | 1185 | 82.3 |
| 2023 | 368,653 | 311 | 1185 | 82.3 |
| 2024 | 370,851 | 314 | 1181 | 82.0 |
| 2025 | 370,614 | 313 | 1184 | 82.2 |
| 2026 | 317,728 | 268 | 1186 | 82.3 |

### GBPUSD

- warn: 212 one-bar returns beyond 0.30% (30 robust sigmas); 9 revert on the next bar; largest: -2.93% at 2016-06-23T23:17:00Z, -2.04% at 2016-10-06T23:07:00Z, +1.36% at 2019-12-12T22:00:00Z
- warn: 4 gaps longer than 3 days; largest: 76.1h after 2015-12-24T18:01:00Z, 76.0h after 2015-12-31T18:02:00Z, 78.1h after 2017-12-22T21:58:00Z, 72.1h after 2017-12-29T21:55:00Z

| Year | Rows | Days | Bars/day | % of 24h |
|---|---:|---:|---:|---:|
| 2015 | 370,673 | 311 | 1192 | 82.8 |
| 2016 | 371,905 | 312 | 1192 | 82.8 |
| 2017 | 369,563 | 310 | 1192 | 82.8 |
| 2018 | 370,350 | 312 | 1187 | 82.4 |
| 2019 | 369,342 | 311 | 1188 | 82.5 |

### JP225

- warn: 80 one-bar returns beyond 0.88% (30 robust sigmas); 7 revert on the next bar; largest: -3.61% at 2016-04-28T03:03:00Z, -2.30% at 2024-08-06T00:07:00Z, +2.30% at 2016-01-29T03:39:00Z
- warn: 23 gaps longer than 3 days; largest: 76.8h after 2015-12-24T18:14:00Z, 217.0h after 2017-02-17T21:59:00Z, 74.8h after 2019-04-18T20:12:00Z, 74.8h after 2020-04-09T20:14:00Z, 76.8h after 2020-12-24T18:14:00Z
- warn: weekly open is not at a constant America/New_York time in 3 of 12 years (2019: 61.5385%, 2020: 59.6154%, 2024: 50.0000%) (vendor session change or clock-change weeks)

| Year | Rows | Days | Bars/day | % of 24h |
|---|---:|---:|---:|---:|
| 2015 | 275,366 | 312 | 883 | 61.3 |
| 2016 | 281,637 | 310 | 908 | 63.1 |
| 2017 | 220,622 | 303 | 728 | 50.6 |
| 2018 | 292,655 | 312 | 938 | 65.1 |
| 2019 | 261,901 | 309 | 848 | 58.9 |
| 2020 | 305,865 | 311 | 984 | 68.3 |
| 2021 | 318,141 | 309 | 1030 | 71.5 |
| 2022 | 325,967 | 310 | 1052 | 73.0 |
| 2023 | 278,565 | 309 | 902 | 62.6 |
| 2024 | 333,456 | 312 | 1069 | 74.2 |
| 2025 | 335,938 | 312 | 1077 | 74.8 |
| 2026 | 289,167 | 265 | 1091 | 75.8 |

### LINKUSDT

- warn: 372 one-bar returns beyond 2.77% (30 robust sigmas); 30 revert on the next bar; largest: -22.43% at 2025-10-10T21:19:00Z, -22.21% at 2025-10-10T21:20:00Z, +21.37% at 2020-03-12T10:49:00Z
- warn: 1 gaps longer than 60 min; largest: 24.0h after 2026-10-27T23:59:00Z

| Year | Rows | Days | Bars/day | % of 24h |
|---|---:|---:|---:|---:|
| 2020 | 503,520 | 350 | 1439 | 99.9 |
| 2021 | 525,600 | 365 | 1440 | 100.0 |
| 2022 | 525,600 | 365 | 1440 | 100.0 |
| 2023 | 525,600 | 365 | 1440 | 100.0 |
| 2024 | 527,040 | 366 | 1440 | 100.0 |
| 2025 | 525,600 | 365 | 1440 | 100.0 |
| 2026 | 449,280 | 312 | 1440 | 100.0 |

### LTCUSDT

- warn: 473 one-bar returns beyond 2.23% (30 robust sigmas); 48 revert on the next bar; largest: -27.94% at 2025-10-10T21:20:00Z, +24.22% at 2021-05-19T13:54:00Z, -23.32% at 2025-10-10T21:19:00Z
- warn: 3 gaps longer than 60 min; largest: 72.0h after 2022-02-25T23:59:00Z, 48.0h after 2022-03-31T23:59:00Z, 24.0h after 2026-10-27T23:59:00Z

| Year | Rows | Days | Bars/day | % of 24h |
|---|---:|---:|---:|---:|
| 2020 | 515,031 | 358 | 1439 | 99.9 |
| 2021 | 525,600 | 365 | 1440 | 100.0 |
| 2022 | 518,400 | 360 | 1440 | 100.0 |
| 2023 | 525,600 | 365 | 1440 | 100.0 |
| 2024 | 527,040 | 366 | 1440 | 100.0 |
| 2025 | 525,600 | 365 | 1440 | 100.0 |
| 2026 | 449,280 | 312 | 1440 | 100.0 |

### SOLUSDT

- warn: 444 one-bar returns beyond 2.76% (30 robust sigmas); 31 revert on the next bar; largest: +18.50% at 2023-01-02T07:14:00Z, +16.30% at 2021-05-19T12:57:00Z, +15.11% at 2022-11-08T19:34:00Z
- warn: 3 gaps longer than 60 min; largest: 72.0h after 2022-02-25T23:59:00Z, 48.0h after 2022-03-31T23:59:00Z, 24.0h after 2026-10-27T23:59:00Z

| Year | Rows | Days | Bars/day | % of 24h |
|---|---:|---:|---:|---:|
| 2020 | 156,540 | 109 | 1436 | 99.7 |
| 2021 | 525,600 | 365 | 1440 | 100.0 |
| 2022 | 518,400 | 360 | 1440 | 100.0 |
| 2023 | 525,600 | 365 | 1440 | 100.0 |
| 2024 | 527,040 | 366 | 1440 | 100.0 |
| 2025 | 525,600 | 365 | 1440 | 100.0 |
| 2026 | 449,280 | 312 | 1440 | 100.0 |

### UK100

- warn: 252 one-bar returns beyond 0.50% (30 robust sigmas); 16 revert on the next bar; largest: -1.56% at 2020-03-23T01:00:00Z, +1.50% at 2020-03-09T08:01:00Z, +1.49% at 2025-04-09T17:19:00Z
- warn: 42 gaps longer than 3 days; largest: 114.5h after 2015-12-24T12:30:00Z, 114.5h after 2016-12-23T12:29:00Z, 226.0h after 2017-02-17T20:59:00Z, 114.5h after 2017-12-22T12:30:00Z, 108.2h after 2020-12-24T12:49:00Z

| Year | Rows | Days | Bars/day | % of 24h |
|---|---:|---:|---:|---:|
| 2015 | 207,797 | 253 | 821 | 57.0 |
| 2016 | 210,520 | 253 | 832 | 57.8 |
| 2017 | 203,566 | 248 | 821 | 57.0 |
| 2018 | 214,352 | 257 | 834 | 57.9 |
| 2019 | 323,644 | 309 | 1047 | 72.7 |
| 2020 | 331,684 | 307 | 1080 | 75.0 |
| 2021 | 331,913 | 303 | 1095 | 76.1 |
| 2022 | 339,813 | 308 | 1103 | 76.6 |
| 2023 | 287,387 | 302 | 952 | 66.1 |
| 2024 | 333,259 | 313 | 1065 | 73.9 |
| 2025 | 337,370 | 311 | 1085 | 75.3 |
| 2026 | 290,219 | 265 | 1095 | 76.1 |

### US30

- warn: 1 one-bar returns beyond 0.43% (30 robust sigmas); 0 revert on the next bar; largest: -0.44% at 2026-10-14T12:30:00Z

| Year | Rows | Days | Bars/day | % of 24h |
|---|---:|---:|---:|---:|
| 2026 | 37,303 | 34 | 1097 | 76.2 |

### US500

- warn: 557 one-bar returns beyond 0.47% (30 robust sigmas); 32 revert on the next bar; largest: +2.70% at 2025-04-09T17:19:00Z, -2.40% at 2022-10-13T12:30:00Z, +2.21% at 2020-03-03T15:00:00Z
- warn: 21 gaps longer than 3 days; largest: 76.8h after 2015-12-24T18:15:00Z, 217.0h after 2017-02-17T21:59:00Z, 76.8h after 2020-12-24T18:14:00Z, 73.8h after 2022-12-30T21:12:00Z, 73.8h after 2023-12-29T21:12:00Z

| Year | Rows | Days | Bars/day | % of 24h |
|---|---:|---:|---:|---:|
| 2015 | 281,125 | 312 | 901 | 62.6 |
| 2016 | 282,913 | 310 | 913 | 63.4 |
| 2017 | 222,026 | 303 | 733 | 50.9 |
| 2018 | 310,381 | 312 | 995 | 69.1 |
| 2019 | 308,298 | 311 | 991 | 68.8 |
| 2020 | 334,202 | 312 | 1071 | 74.4 |
| 2021 | 333,528 | 311 | 1072 | 74.5 |
| 2022 | 341,611 | 310 | 1102 | 76.5 |
| 2023 | 291,380 | 305 | 955 | 66.3 |
| 2024 | 334,338 | 311 | 1075 | 74.7 |
| 2025 | 339,076 | 312 | 1087 | 75.5 |
| 2026 | 291,837 | 265 | 1101 | 76.5 |

### USTEC

- warn: 627 one-bar returns beyond 0.50% (30 robust sigmas); 34 revert on the next bar; largest: -3.50% at 2022-10-13T12:30:00Z, +3.38% at 2022-11-10T13:31:00Z, +2.89% at 2025-04-09T17:19:00Z
- warn: 22 gaps longer than 3 days; largest: 76.8h after 2015-12-24T18:15:00Z, 217.0h after 2017-02-17T21:59:00Z, 76.8h after 2020-12-24T18:14:00Z, 73.8h after 2024-03-28T20:13:00Z, 73.9h after 2025-04-17T20:13:00Z
- warn: weekly open is not at a constant America/New_York time in 1 of 12 years (2024: 48.0769%) (vendor session change or clock-change weeks)

| Year | Rows | Days | Bars/day | % of 24h |
|---|---:|---:|---:|---:|
| 2015 | 335,257 | 312 | 1074 | 74.6 |
| 2016 | 341,629 | 310 | 1102 | 76.5 |
| 2017 | 330,380 | 303 | 1090 | 75.7 |
| 2018 | 348,607 | 312 | 1117 | 77.6 |
| 2019 | 341,335 | 311 | 1098 | 76.2 |
| 2020 | 339,962 | 312 | 1090 | 75.7 |
| 2021 | 342,946 | 311 | 1103 | 76.6 |
| 2022 | 342,711 | 310 | 1106 | 76.8 |
| 2023 | 299,289 | 305 | 981 | 68.1 |
| 2024 | 340,926 | 311 | 1096 | 76.1 |
| 2025 | 340,493 | 312 | 1091 | 75.8 |
| 2026 | 292,090 | 265 | 1102 | 76.5 |

### XAUUSD

- warn: 425 one-bar returns beyond 0.45% (30 robust sigmas); 17 revert on the next bar; largest: -2.58% at 2021-08-08T22:57:00Z, -2.38% at 2026-01-29T15:27:00Z, -2.30% at 2015-07-20T01:29:00Z
- warn: 28 gaps longer than 3 days; largest: 76.5h after 2015-12-24T18:30:00Z, 76.3h after 2020-12-24T18:44:00Z, 79.0h after 2024-11-22T16:59:00Z, 96.0h after 2024-11-27T23:59:00Z, 146.0h after 2024-12-13T21:59:00Z

| Year | Rows | Days | Bars/day | % of 24h |
|---|---:|---:|---:|---:|
| 2015 | 353,779 | 311 | 1138 | 79.0 |
| 2016 | 354,261 | 310 | 1143 | 79.4 |
| 2017 | 352,813 | 309 | 1142 | 79.3 |
| 2018 | 353,928 | 312 | 1134 | 78.8 |
| 2019 | 353,280 | 312 | 1132 | 78.6 |
| 2020 | 355,375 | 312 | 1139 | 79.1 |
| 2021 | 353,629 | 310 | 1141 | 79.2 |
| 2022 | 347,017 | 304 | 1142 | 79.3 |
| 2023 | 352,968 | 309 | 1142 | 79.3 |
| 2024 | 324,090 | 291 | 1114 | 77.3 |
| 2025 | 324,740 | 285 | 1139 | 79.1 |
| 2026 | 296,314 | 259 | 1144 | 79.4 |

### XRPUSDT

- warn: 860 one-bar returns beyond 2.23% (30 robust sigmas); 73 revert on the next bar; largest: +21.61% at 2025-10-10T21:21:00Z, -20.21% at 2025-10-10T21:19:00Z, -17.64% at 2021-02-01T13:31:00Z
- warn: 3 gaps longer than 60 min; largest: 72.0h after 2022-02-25T23:59:00Z, 48.0h after 2022-03-31T23:59:00Z, 24.0h after 2026-10-27T23:59:00Z

| Year | Rows | Days | Bars/day | % of 24h |
|---|---:|---:|---:|---:|
| 2020 | 519,339 | 361 | 1439 | 99.9 |
| 2021 | 525,600 | 365 | 1440 | 100.0 |
| 2022 | 518,400 | 360 | 1440 | 100.0 |
| 2023 | 525,600 | 365 | 1440 | 100.0 |
| 2024 | 527,040 | 366 | 1440 | 100.0 |
| 2025 | 525,600 | 365 | 1440 | 100.0 |
| 2026 | 449,280 | 312 | 1440 | 100.0 |

