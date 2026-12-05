"""A small in-process rate limiter per client address (sliding window).

Enough for the public placement endpoints on one web process: it bounds how fast one address
can draw forms or submit answers. Each process counts on its own; the login throttling of the
admin (north.auth.service) is the database-backed one.
"""

from __future__ import annotations

import threading
import time
from collections import deque

from fastapi import HTTPException


class RateLimit:
    def __init__(self, limit: int, window_seconds: float, max_keys: int = 50_000) -> None:
        self.limit, self.window, self.max_keys = limit, window_seconds, max_keys
        self._hits: dict[str, deque[float]] = {}
        self._lock = threading.Lock()

    def hit(self, key: str | None, now: float | None = None) -> None:
        """Count one request; HTTPException 429 when the window is full."""
        now = time.monotonic() if now is None else now
        key = key or "-"
        with self._lock:
            if len(self._hits) >= self.max_keys:
                self._hits = {k: q for k, q in self._hits.items()
                              if q and q[-1] > now - self.window}
            q = self._hits.setdefault(key, deque())
            while q and q[0] <= now - self.window:
                q.popleft()
            if len(q) >= self.limit:
                raise HTTPException(429, "too many requests, try again later",
                                    headers={"Retry-After": str(int(self.window))})
            q.append(now)

    def reset(self) -> None:
        with self._lock:
            self._hits.clear()
