"""Currency conversion to the account currency (USD) from stored FX bars.

``usd_per`` is the ``fx_lookup`` consumed by ``rizalgo.engine.backtest.quote_to_account``:
the engine looks up, for each bar, the latest rate whose timestamp is <= the bar's open time.
To keep that causal the rate attached to an hourly timestamp is the mid at the OPEN of that
hour (the price at that instant), not the hour's close.
"""

from __future__ import annotations

import numpy as np

from rizalgo.data import lockbox, store

# currency -> (FX pair in the store, True if the pair is quoted as USD per 1 unit of ccy)
PAIRS: dict[str, tuple[str, bool]] = {
    "EUR": ("EURUSD", True),
    "GBP": ("GBPUSD", True),
    "AUD": ("AUDUSD", True),
    "NZD": ("NZDUSD", True),
    "JPY": ("USDJPY", False),
    "CAD": ("USDCAD", False),
    "CHF": ("USDCHF", False),
}
USD_LIKE = ("USD", "USDT", "USDC")


def usd_per(ccy: str, unlock: str | None = None) -> tuple[np.ndarray, np.ndarray]:
    """(ts ns, USD per one unit of ``ccy``) at 1-hour resolution, ts ascending.

    Each value is the mid price at the open of the hour stamped by ``ts``. JPY, CAD and CHF
    are inverted from USDJPY, USDCAD and USDCHF. Hours with no FX bars (weekends) are absent;
    the engine carries the last rate forward.

    LOCKBOX: without ``unlock`` the series stops before the lockbox start. With a valid token
    (covering any symbol: a conversion rate is needed to score a non-USD instrument inside the
    lockbox and is not itself the data under test) the full series is returned. An unknown
    token raises ``LockboxError``.
    """
    ccy = ccy.upper()
    if ccy in USD_LIKE:
        return np.zeros(1, dtype=np.int64), np.ones(1, dtype=np.float64)
    if ccy not in PAIRS:
        raise KeyError(f"no USD conversion defined for {ccy!r}; known: {sorted(PAIRS)}")
    pair, direct = PAIRS[ccy]
    if unlock is None:
        cap: int | None = lockbox.lockbox_start_ns()
    else:
        lockbox.validate_any(unlock)
        cap = None
    bars = store._load(pair, "1h", None, None, cap_ns=cap)
    if len(bars) == 0:
        raise LookupError(f"no {pair} bars in the store; cannot convert {ccy} to USD")
    mid = bars.mid_o
    rate = mid if direct else 1.0 / mid
    return bars.ts, np.ascontiguousarray(rate, dtype=np.float64)
