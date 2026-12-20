"""Decode a Weber Connect export in local wall time."""
import csv
import math
from collections.abc import Iterator
from datetime import datetime
from typing import TextIO

from ..monitor import Reading


def readings(file: TextIO) -> Iterator[Reading]:
    rows = csv.reader(file)
    header = next(rows, [])
    stamp = header.index("timestamp")
    chamber = header.index("cavity temperature (°C)")
    previous = None
    seen = set()
    for row in rows:
        if not row:
            continue
        try:
            now = datetime.strptime(row[stamp].rsplit(" ", 1)[0], "%d/%m/%Y, %H:%M:%S")
            if previous and now < previous:
                raise ValueError("timestamps out of order")
            if previous != now:
                seen.clear()
            previous = now
            if not row[chamber] or tuple(row) in seen:
                continue
            seen.add(tuple(row))
            temp = float(row[chamber])
            if not math.isfinite(temp):
                raise ValueError("invalid temperature")
        except (IndexError, ValueError) as exc:
            raise ValueError(f"CSV line {rows.line_num}: {exc}") from exc
        yield Reading(now, temp)
