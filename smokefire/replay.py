"""Simulate event time independently of playback speed."""
import time
from collections.abc import Iterable, Iterator

from .monitor import Event, Monitor, Reading


def replay(samples: Iterable[Reading], monitor: Monitor) -> Iterator[Reading | Event]:
    previous = None
    for sample in samples:
        if previous is not None and sample.time < previous:
            raise ValueError("timestamps out of order")
        previous = sample.time
        yield from monitor.tick(sample.time)
        yield sample
        yield from monitor.observe(sample)
    if previous is None:
        raise ValueError("No chamber readings found")


def paced(items: Iterable[Reading | Event], speed: float) -> Iterator[Reading | Event]:
    first = None
    start = time.monotonic()
    for item in items:
        first = first or item.time
        if speed:
            delay = (item.time - first).total_seconds() / speed - (time.monotonic() - start)
            if delay > 0:
                time.sleep(delay)
        yield item
