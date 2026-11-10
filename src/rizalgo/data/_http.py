"""Small HTTP helper shared by the vendor downloaders: one pooled client, polite retries.

The proxy and CA bundle come from the environment (HTTPS_PROXY, SSL_CERT_FILE); TLS
verification is never disabled.
"""

from __future__ import annotations

import random
import threading
import time
from dataclasses import dataclass

import httpx

USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/126.0.0.0 Safari/537.36"
)

RETRY_STATUS = frozenset({408, 425, 429, 500, 502, 503, 504, 520, 521, 522, 523, 524})


def make_client(
    max_connections: int = 4, read_timeout: float = 90.0, connect_timeout: float = 30.0
) -> httpx.Client:
    return httpx.Client(
        headers={"User-Agent": USER_AGENT, "Accept": "*/*"},
        timeout=httpx.Timeout(read_timeout, connect=connect_timeout, pool=None),
        limits=httpx.Limits(
            max_connections=max_connections,
            max_keepalive_connections=max_connections,
            keepalive_expiry=60.0,
        ),
        follow_redirects=True,
    )


class Backoff:
    """Back-off state shared by all workers talking to one host.

    A throttle signal (429/503/timeout/reset) opens a pause window that every worker waits
    out. Consecutive signals double the window (with jitter) up to ``cap`` seconds; successes
    shrink it again one step at a time.
    """

    def __init__(self, base: float = 2.0, cap: float = 300.0) -> None:
        self.base = base
        self.cap = cap
        self._lock = threading.Lock()
        self._until = 0.0
        self._level = 0
        self.hits = 0
        self.slept = 0.0

    def wait(self) -> None:
        while True:
            with self._lock:
                remaining = self._until - time.monotonic()
            if remaining <= 0:
                return
            step = min(remaining, 5.0)
            time.sleep(step)
            with self._lock:
                self.slept += step

    def hit(self) -> float:
        """Register a throttle signal. Returns the pause now in force (seconds)."""
        with self._lock:
            now = time.monotonic()
            self.hits += 1
            if now >= self._until:  # only the first signal of a burst escalates
                self._level = min(self._level + 1, 12)
                delay = min(self.cap, self.base * 2 ** (self._level - 1))
                delay *= 0.75 + 0.5 * random.random()
                self._until = now + delay
            return max(0.0, self._until - now)

    def ok(self) -> None:
        with self._lock:
            if self._level > 0 and time.monotonic() >= self._until:
                self._level -= 1

    @property
    def level(self) -> int:
        return self._level


@dataclass
class Fetch:
    status: int  # HTTP status of the final attempt; 0 = transport failure
    body: bytes
    tries: int
    error: str = ""

    @property
    def ok(self) -> bool:
        return self.status == 200

    @property
    def missing(self) -> bool:
        return self.status == 404


def fetch(
    client: httpx.Client,
    url: str,
    backoff: Backoff,
    max_tries: int = 8,
) -> Fetch:
    """GET with shared back-off. 200 and 404 are final; throttle statuses and transport errors

    are retried up to ``max_tries`` times, each try first waiting out the shared pause."""
    err = ""
    status = 0
    for attempt in range(1, max_tries + 1):
        backoff.wait()
        try:
            r = client.get(url)
            status = r.status_code
            if status == 200:
                backoff.ok()
                return Fetch(200, r.content, attempt)
            if status == 404:
                backoff.ok()
                return Fetch(404, b"", attempt)
            err = f"HTTP {status}"
            if status not in RETRY_STATUS and status < 500:
                return Fetch(status, b"", attempt, err)  # 403 etc: do not retry
        except (httpx.TransportError, httpx.StreamError) as e:
            status = 0
            err = f"{type(e).__name__}: {e}"
        backoff.hit()
    return Fetch(status, b"", max_tries, err)


# --------------------------------------------------------------------------- polite mode


class ThrottleStop(RuntimeError):
    """Raised by :class:`PoliteGate` after sustained throttling: stop the run, it is resumable."""


class PoliteGate:
    """One-request-at-a-time access to a host that has already shown it will rate-limit us.

    * ``min_delay`` seconds between the starts of consecutive requests (default 1.5 s).
    * The FIRST throttle signal (429, 503 or any 5xx, 403, timeout, reset) sleeps ``penalty``
      seconds (default 5 minutes) and retries the same URL. Consecutive signals escalate the
      sleep (x2, x4, ... capped at ``max_penalty``); there is no retry storm.
    * ``max_strikes`` consecutive throttle signals raise :class:`ThrottleStop`. Callers must let
      it propagate after saving what they have, so a later run resumes where this one stopped.
    * 200 and 404 are final answers and reset the strike count.

    ``sleep`` and ``clock`` are injectable so tests run instantly.
    """

    def __init__(
        self,
        min_delay: float = 1.5,
        penalty: float = 300.0,
        max_strikes: int = 3,
        max_penalty: float = 1800.0,
        sleep=time.sleep,
        clock=time.monotonic,
    ) -> None:
        self.min_delay = float(min_delay)
        self.penalty = float(penalty)
        self.max_strikes = int(max_strikes)
        self.max_penalty = float(max_penalty)
        self._sleep = sleep
        self._clock = clock
        self._last = -1e18
        self.strikes = 0  # consecutive throttle signals right now
        self.hits = 0  # throttle signals this run
        self.requests = 0
        self.slept = 0.0

    def _pace(self) -> None:
        wait = self._last + self.min_delay - self._clock()
        if wait > 0:
            self._sleep(wait)
            self.slept += wait
        self._last = self._clock()

    def request(
        self,
        client: httpx.Client,
        url: str,
        *,
        method: str = "GET",
        data: dict | None = None,
        headers: dict | None = None,
        ok_statuses: tuple[int, ...] = (200,),
        final_statuses: tuple[int, ...] = (404,),
    ) -> Fetch:
        """One paced request with the back-off policy above. Never returns a throttle answer."""
        while True:
            self._pace()
            self.requests += 1
            err = ""
            status = 0
            try:
                r = client.request(method, url, data=data, headers=headers)
                status = r.status_code
                if status in ok_statuses:
                    self.strikes = 0
                    return Fetch(status, r.content, 1)
                if status in final_statuses:
                    self.strikes = 0
                    return Fetch(status, b"", 1)
                err = f"HTTP {status}"
            except (httpx.TransportError, httpx.StreamError) as e:
                err = f"{type(e).__name__}: {e}"
            self.strikes += 1
            self.hits += 1
            if self.strikes >= self.max_strikes:
                raise ThrottleStop(
                    f"{self.strikes} consecutive throttle signals (last: {err}) from {url}; "
                    "stopping so the run can be resumed later"
                )
            pause = min(self.max_penalty, self.penalty * 2 ** (self.strikes - 1))
            self._sleep(pause)
            self.slept += pause
            self._last = self._clock()
