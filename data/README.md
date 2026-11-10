# data/

Local market-data cache for RizAlgoStudio. Everything here except this file and
`manifest.yaml` is gitignored: vendor data is not redistributed and never goes into git.

## Layout

```
data/
  bars/{SYMBOL}/1m/{YEAR}.parquet    1-minute bid/ask bars (zstd), one file per UTC year
  funding/{SYMBOL}.parquet           Binance perpetual funding: ts, rate
  macro/{SERIES}.csv                 FRED series (latest revision, not point-in-time)
  raw/dukascopy/{VENDOR_SYMBOL}/{YYYY}/{MM}/{DD}_{BID|ASK}.bi5
                                     raw vendor candle files (+ zero-byte .empty markers
                                     for days the vendor has nothing, .built per month)
  raw/binance_um/{SYMBOL}/ledger.json  ingested Binance files with their sha256
  logs/                              download logs
  manifest.yaml                      sha256, rows, first/last ts of every parquet file
```

Bar columns: `ts` (Datetime[ns, UTC], bar OPEN time), `bid_open bid_high bid_low bid_close
ask_open ask_high ask_low ask_close volume` (float64). Trade-bar sources (crypto) store the
trade OHLC on both sides; the synthetic spread from `configs/costs.yaml` is applied when the
bars are loaded.

Dukascopy minutes with no ticks (zero volume on both the bid and the ask file: weekends,
holidays, closed sessions) are dropped when bars are built. Flat minutes with volume are kept.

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
directly in research code; that bypasses the gate.

## Pulling data

```
.venv/bin/python -m rizalgo.data.pull --symbols EURUSD XAUUSD --start 2023-01-01
.venv/bin/python -m rizalgo.data.pull --start 2015-01-01          # every instrument
.venv/bin/python -m rizalgo.data.pull --symbols EURUSD --start 2015-01-01 --order symbol --oldest-first --workers 8
```

Dates are inclusive calendar days; the current UTC day is never downloaded. Reruns are cheap:
Dukascopy days already in `raw/` (or marked empty) and Binance files already in the ledger
are skipped, so an interrupted pull is resumed by running the same command again. Dukascopy
throttles; the downloader backs off on 429/5xx/timeouts and leaves failed days for the next
run. Bars are merged into the store month by month as they arrive.

Long backfill, detached:

```
setsid nohup .venv/bin/python -m rizalgo.data.pull --symbols ... --start 2015-01-01 \
    --order symbol --oldest-first --workers 8 > data/logs/backfill.log 2>&1 &
tail -f data/logs/backfill.log
```

Afterwards: `python -c "from rizalgo.data import qa; qa.report_all()"` writes
`docs/data/QA_REPORT.md`, and `rizalgo.data.manifest.update()` refreshes the manifest
(the pull does this itself).

## Licence

Dukascopy and Binance data are downloaded for private research under the vendors' terms.
They are not redistributed: this directory is gitignored and only syncs to private storage.
