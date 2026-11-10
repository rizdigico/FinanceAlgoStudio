# data/

Local market-data cache for RizAlgoStudio. Everything here except this file and
`manifest.yaml` is gitignored: vendor data is for our own research use and is never
redistributed, never goes into git, and any Hugging Face sync repo must stay private.

## Layout

```
data/
  bars/{SYMBOL}/1m/{YEAR}.parquet    1-minute bid/ask bars (zstd), one file per UTC year
  funding/{SYMBOL}.parquet           Binance perpetual funding: ts, rate
  macro/{SERIES}.csv                 FRED series (latest revision, not point-in-time)
  raw/lse/{SYMBOL}/ledger.json       LSE export windows already ingested (sha256, rows)
  raw/histdata/{PAIR}/{YEAR|YEAR_MM}.zip   raw HistData zips (+ .fetched date, ledger.json)
  raw/dukascopy/{VENDOR_SYMBOL}/{YYYY}/{MM}/{DD}_{BID|ASK}.bi5   raw Dukascopy candle files
  raw/binance_um/{SYMBOL}/ledger.json  ingested Binance files with their sha256
  xcheck/                            Dukascopy EURUSD 2015 sample, cached HistData years and
                                     results.json of the source cross-checks (feeds the QA report)
  logs/                              download logs (lse.log, histdata.log, binance.log, ...)
  manifest.yaml                      sha256, rows, first/last ts of every parquet file
```

Bar columns: `ts` (Datetime[ns, UTC], bar OPEN time), `bid_open bid_high bid_low bid_close
ask_open ask_high ask_low ask_close volume` (float64). A source with ONE price per bar stores it
in both the bid and the ask columns and the loader applies a synthetic, symmetric spread from
`configs/costs.yaml: spread_bps` (full spread, bps of price) when the bars are loaded, so a
change of the spread assumption never needs a re-download. `configs/instruments.yaml` says which
instruments are like that (`bid_ask: false`).

## Sources: what is used for what

| Instruments | Vendor | Price in the bars | History on disk |
|---|---|---|---|
| EURUSD GBPUSD USDJPY AUDUSD NZDUSD USDCAD USDCHF EURJPY GBPJPY EURGBP, XAUUSD XAGUSD, WTI BRENT | `lse` (London Strategic Edge) | MID of bid and ask, one price | 2015-01-01 to yesterday |
| US500 USTEC DE40 UK100 JP225 | `histdata` (HistData.com) | BID only, one price | 2015-01-01 to the latest published day |
| BTCUSDT ... DOTUSDT (12 symbols) | `binance_um` | trade price | 2020 to yesterday |
| US30 | `dukascopy` (true bid and ask) | true bid and ask | pulled polite, newest year first; see `data/logs/dukascopy_us30.log` |

Check `docs/data/QA_REPORT.md` for what is actually on disk, row counts, gaps, and the
cross-checks between sources.

### LSE (London Strategic Edge): the preferred source for FX, metals, energy

* Host `https://download.londonstrategicedge.com`, calls `GET /v3/...`, key in the
  **`X-API-Key`** header (the server also takes `?key=`; we never use it, so the key is never in
  a URL). Key: environment variable `LSE_API_KEY`, or the gitignored `.env` in the repo root;
  read at run time only, never logged. Docs: `docs/api.md` of the `lse-data` package
  (<https://github.com/londonstrategicedge/lse-data>) and <https://londonstrategicedge.com/llms.txt>.
* **Limits of the free plan, as `GET /v3/usage` reports them for our key:** 60 calls a minute;
  **12,500,000 rows a day** (resets 00:00 UTC; this is the binding limit) with at most
  2,500,000 rows per export; a weekly download allowance of 12.5 GiB (resets Monday 00:00 UTC);
  one download at a time; 50 Mbit/s. (The marketing pages say 200 calls a minute and 1 to 2
  million rows per export; the server's own numbers are used.) `lse.py` paces calls 2 s apart
  (30 a minute), plans at most 85 % of the daily rows and weekly bytes, uses one export per
  calendar year (month in the current year) and **stops, reporting why, when a budget is
  reached**; `pull --lse-wait` sleeps until the documented reset and then resumes. One FX symbol
  from 2015 is about 4.4 million rows, so the daily cap is about 2.4 symbols a day.
* Coverage: forex 1m from 2009-09 (60 pairs), gold and silver from 2003, WTI from 2013-01,
  Brent from 2010-12, 24x5. `futures` (S&P 500, Nasdaq 100, Dow, Russell 2000, crude, gold, ...,
  24 h) 1m from 2017-04. The cash `indices` market has 1m only from 2023-02 and only for the
  cash session, so index CFD history comes from HistData. No quotes or trades: a bar is one
  price.
* The price is the **mid** of bid and ask (verified: median close difference to the Dukascopy mid
  0.000 bps; to the bid +0.13 bps; to the ask -0.13 bps; 1-minute return correlation 0.99 at lag
  0 and about 0 at lag +-1). Time stamps are the bar open in true UTC (weekly open at 17:00 New
  York in 97.6 % of weeks over 11 years). `volume` in the store is the tick count of the minute
  (the vendor's volume is 0 for quote instruments).
* Known defect: EURUSD has no bars between 2020-10-23 21:00 and 2020-11-15 (553 hours).
* Licence (README of `lse-data`, `llms.txt`): "Data retrieved with an LSE key may be used for your
  own research, trading and model training, including for commercial purposes. It may not be
  redistributed, resold, or otherwise made available to third parties". We keep it private.

### HistData.com: index CFDs, and the fallback for FX/metals/energy

* Free 1-minute ASCII, bid prices only (no ask, volume removed), one zip per past year and one
  per month of the current year, fetched with a form POST whose token is scraped from the
  period's download page (`histdata.py`). No formal terms page exists; the F.A.Q. and About
  pages say the data is shared "to help you out testing your own/bought strategies and expert
  advisors" and "Use the data at your own will and risk". Personal research use only.
* **The documented time zone is wrong.** The F.A.Q. says "EST without daylight savings" (fixed
  UTC-5). Measured against LSE (true UTC) and the weekly open, the stamps are UTC-5 in winter
  and UTC-4 in summer, and the rule that switches them changed: 2015-2018 they follow the US
  clock dates (America/New_York local time); from 2019 they follow the European clock dates
  (Europe/Helsinki local time minus 7 h; the Sunday open is stamped 16:00 instead of 17:00 in
  the three March weeks between the two changes). A fixed +5 h conversion is an hour out for
  about seven months of every year (return correlation 0.01 against 0.98 with the right rule).
  `histdata.stamp_rule(year)` encodes it and `qa.check` verifies it on stored data.
* Known defects: GRXEUR (DE40) carries Euro Stoxx 50 level prices from 2020-06-15 06:00 UTC to
  2023-12-03 23:03 UTC (about x0.26): those rows are quarantined at ingestion
  (`histdata.QUARANTINE`), so DE40 has a gap there. HistData has no Dow Jones (US30).
* Symbol map: SPXUSD, NSXUSD, GRXEUR, UKXGBP, JPXJPY. Also available if ever needed: UDXUSD,
  WTIUSD, BCOUSD, XAUUSD, XAGUSD and the FX pairs under their plain names (the documented
  fallback for every LSE instrument: set `vendor: histdata`, `vendor_symbol: EURUSD`).

### Dukascopy: true bid and ask, usable only politely (US30)

* Files: `https://datafeed.dukascopy.com/datafeed/{SYMBOL}/{YYYY}/{MM0}/{DD}/{BID|ASK}_candles_min_1.bi5`
  (zero-based month, LZMA, 24-byte records). Only EURUSD 2015-01 and 2015-02 were pulled in the
  first run; since then only US30.
* **The throttling lesson.** The first backfill ran 4 workers at 2 to 3 requests a second.
  After about 100 files the server answered HTTP 503 (107-byte body) to everything from this
  machine, and later `429 {"error": "Too Many Requests. For instructions, see:
  https://wiki.dukascopy.com/en/development/data-export/"}`, single polite requests included, for
  about two hours. That page now sends bulk users to a requester-pays AWS S3 bucket
  (`cfg-public-proper-wallaby`, eu-west-1) that needs paid AWS credentials. Answers were erratic
  for a few minutes (200, 429 and 503 within one minute, including a 429 for a file already
  fetched before), then from about 12:28 UTC on 2026-11-10 slow requests worked again.
* **Measured safe rates.** One request every 20 s: 11 of 12 answered 200 (the first was a 503).
  One request every 3 s (`--delay 3`, the setting used for US30): 0 throttle signals over the
  first minutes of the run (see the log for the whole run). Unsafe: 2 to 3 requests a second with
  several workers. Nothing between 3 s and 0.4 s has been tried, and it stays untried.
* Polite mode is the default of `pull` for Dukascopy (`dukascopy.download(..., polite=True)`):
  one worker, at least 1.5 s between requests (`--delay`), a 5-minute sleep on the first
  429/503/timeout (escalating x2), a hard stop after three in a row that leaves the run
  resumable (rerun the same command). `--fast` restores the multi-worker mode; do not use it.

### Crypto

Binance USDT-M 1m klines (`data.binance.vision` monthly/daily zips with SHA-256 checksums), 12
symbols, 2020 to yesterday, plus funding rates. Alternative public archives if ever needed:
Kraken and Bybit publish downloadable trade/kline archives; they are not used or validated here.

## Pulling and resuming

```bash
# everything in the configured order; safe to interrupt and rerun
.venv/bin/python -m rizalgo.data.pull --start 2015-01-01

# the long LSE job, detached, writing Parquet per symbol-year, resumable, waits out the daily cap
setsid nohup .venv/bin/python -m rizalgo.data.pull \
  --symbols EURUSD XAUUSD GBPUSD USDJPY AUDUSD NZDUSD USDCAD USDCHF EURJPY GBPJPY EURGBP \
            XAGUSD WTI BRENT --start 2015-01-01 --lse-wait >> data/logs/lse.log 2>&1 < /dev/null &

# HistData index CFDs (one request at a time, 2.5 s apart; about 10 minutes for five symbols)
setsid nohup .venv/bin/python -m rizalgo.data.pull \
  --symbols US500 USTEC DE40 UK100 JP225 --start 2015-01-01 > data/logs/histdata.log 2>&1 < /dev/null &
```

A rerun skips every finished window (ledger per symbol) and refetches only the open month.
Without `--lse-wait` an LSE run stops at the first budget it hits and says which. Progress:
`tail data/logs/lse.log`; budget: the `rows.used_today` field of `GET /v3/usage`.

After a download: `python -c "from rizalgo.data import qa; qa.report_all()"` rewrites
`docs/data/QA_REPORT.md`, `python -c "from rizalgo.data import manifest; manifest.update()"`
rewrites `manifest.yaml`. `python -m rizalgo.data.xcheck` redoes the source cross-checks.

## Reading

```python
from rizalgo.data.store import load_bars, available
bars = load_bars("EURUSD", "15m", start="2019-01-01", end="2024-01-01")   # start <= ts < end
available()                                                             # what is on disk
```

## Lockbox

`configs/validation.yaml: lockbox.start` (2024-07-01) seals everything from that UTC date on.
`load_bars` never returns a bar at or after it, whatever `end` is passed. The only way in is
a logged token:

```python
from rizalgo.data import lockbox
token = lockbox.unlock(["EURUSD"], config_hash="<frozen strategy hash>", reason="G6 final run")
bars = load_bars("EURUSD", "15m", unlock=token)
```

Every unlock is appended to `registry/lockbox_unlocks.jsonl`. Do not read the parquet files
directly in research code; that bypasses the gate. The downloaders and QA read the stored files
because they ingest and check data; they never hand prices to research code.

## Spread assumptions (synthetic, `configs/costs.yaml`)

Full spread in bps of price, deliberately wide, measured anchors in the file's header comment:
FX majors 1.0 to 1.4, minors 1.3 to 2.2, XAUUSD 3.0, XAGUSD 12, indices 1.5 to 3.0, WTI and
Brent 8, crypto 0.5 to 2. Measured raw-feed half spreads for comparison (HistData bid against
LSE mid, 2019): EURUSD 0.13 bps, GBPUSD 0.40, XAUUSD 1.06.
