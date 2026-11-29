"""In-process sliding-window rate limiter.

Used to slow down password guessing on the login endpoint.

Limitation: counters live in the memory of one worker process. When the API runs
with several workers or several servers, move them to Redis so all instances
share the same counters. A per-process limit is still a real obstacle for a
single-instance deployment, which is what the current project targets.
"""

import threading
import time
from collections import deque


class SlidingWindowLimiter:
    def __init__(
        self,
        limit: int,
        window_seconds: int,
        max_keys: int = 10_000,
    ) -> None:
        self._limit = max(1, limit)
        self._window = max(1, window_seconds)
        self._max_keys = max(1, max_keys)
        self._events: dict[str, deque[float]] = {}
        self._lock = threading.Lock()

    def allow(self, key: str) -> bool:
        """Record one attempt for `key`; return False when over the limit."""
        now = time.monotonic()

        with self._lock:
            bucket = self._events.get(key)

            if bucket is None:
                if len(self._events) >= self._max_keys:
                    self._purge(now)

                bucket = deque()
                self._events[key] = bucket

            cutoff = now - self._window

            while bucket and bucket[0] <= cutoff:
                bucket.popleft()

            if len(bucket) >= self._limit:
                return False

            bucket.append(now)

            return True

    def reset(self, key: str) -> None:
        with self._lock:
            self._events.pop(key, None)

    def clear(self) -> None:
        """Forget every counter (used by tests)."""
        with self._lock:
            self._events.clear()

    def _purge(self, now: float) -> None:
        cutoff = now - self._window

        for key in [key for key, bucket in self._events.items() if not bucket or bucket[-1] <= cutoff]:
            self._events.pop(key, None)
