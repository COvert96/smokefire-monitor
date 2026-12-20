"""Chamber monitor. Call tick periodically even when a live source goes quiet."""
from collections import deque
from dataclasses import dataclass
from datetime import datetime, timedelta
from statistics import median


@dataclass(frozen=True)
class Reading:
    time: datetime
    celsius: float


@dataclass(frozen=True)
class Event:
    time: datetime
    kind: str
    message: str


class Monitor:
    def __init__(self, *, drop=10, hold=20, timeout=60):
        self.drop = drop
        self.hold = timedelta(seconds=hold)
        self.timeout = timedelta(seconds=timeout)
        self.last = None
        self.missing = False
        self._reset()

    def _reset(self):
        self.window = deque()
        self.baseline = None
        self.pending = None
        self.warned = False

    def tick(self, now: datetime) -> list[Event]:
        if self.last is None or self.missing or now < self.last + self.timeout:
            return []
        self.missing = True
        self._reset()
        return [Event(self.last + self.timeout, "gap",
                      f"No chamber readings for {self.timeout.total_seconds():g}s")]

    def observe(self, reading: Reading) -> list[Event]:
        now, temp = reading.time, reading.celsius
        events = self.tick(now)
        if self.missing:
            events.append(Event(now, "resumed", f"Chamber readings resumed at {temp:g}°C"))
            self.missing = False
        self.last = now

        # Keep one sample at or before the five-minute boundary.
        cutoff = now - timedelta(minutes=5)
        self.window.append((now, temp))
        while len(self.window) > 1 and self.window[1][0] <= cutoff:
            self.window.popleft()
        if self.window[0][0] <= cutoff:
            values = [v for _, v in self.window]
            if max(values) - min(values) <= 4:
                self.baseline = median(values)
                self.warned = False
                self.pending = None

        if self.baseline is None or self.warned:
            return events
        if temp > self.baseline - self.drop:
            self.pending = None
        elif self.pending is None:
            self.pending = (now, temp)
        elif now - self.pending[0] >= self.hold and temp < self.pending[1]:
            self.warned = True
            events.append(Event(now, "drop", "Grill temperature falling "
                                f"({self.baseline:g} → {temp:g}°C) — check pellet feed"))
        return events
