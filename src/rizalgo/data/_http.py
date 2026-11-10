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
