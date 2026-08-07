from __future__ import annotations

from collections import defaultdict, deque
from threading import Lock
from time import monotonic


class SlidingWindowRateLimiter:
    """Small in-process limiter for endpoints that call external services."""

    def __init__(self, max_keys: int = 10_000) -> None:
        self._events: dict[str, deque[float]] = defaultdict(deque)
        self._lock = Lock()
        self._max_keys = max_keys

    def retry_after(
        self,
        key: str,
        limit: int,
        window_seconds: int,
        now: float | None = None,
    ) -> int:
        if limit <= 0 or window_seconds <= 0:
            return 0

        current = monotonic() if now is None else now
        cutoff = current - window_seconds
        with self._lock:
            events = self._events[key]
            while events and events[0] <= cutoff:
                events.popleft()
            if len(events) >= limit:
                return max(1, int(window_seconds - (current - events[0]) + 0.999))
            events.append(current)
            if len(self._events) > self._max_keys:
                self._prune_empty_buckets(cutoff)
            return 0

    def _prune_empty_buckets(self, cutoff: float) -> None:
        for key in list(self._events):
            events = self._events[key]
            while events and events[0] <= cutoff:
                events.popleft()
            if not events:
                del self._events[key]
        while len(self._events) > self._max_keys:
            oldest_key = next(iter(self._events))
            del self._events[oldest_key]
