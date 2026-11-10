**Integrity checks**

- 1m bars: 2,475,682, first 2015-01-01 23:00:00+00:00, last 2021-12-30 23:59:00+00:00 (must be <= 2021-12-31 23:59 UTC): OK
- EURUSD 15m bars: 172,307, last 2021-12-30 23:45:00+00:00: OK
- US500 15m bars: 161,726, last 2021-12-30 23:45:00+00:00: OK
- ATR14 uses completed days only (truncation test over 1100 days): OK
- trailing-volatility regime uses past days only (truncation test): OK
- previous-day high is the previous row's high: OK
- trading days: 1806; complete (>=1300 minutes): 1749; partial: 57 (US holiday stubs and the final day)
- minutes flagged inside the 17:00-18:00 NY closure and dropped: 63 stray bars
- days with NY-London offset 4h: 119; offset 5h: 1685
