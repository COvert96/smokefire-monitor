import io
import unittest
from datetime import datetime, timedelta
from pathlib import Path
from unittest.mock import patch

from smokefire.adapters.weber_csv import readings
from smokefire.replay import paced, replay
from smokefire.monitor import Event, Monitor, Reading

START = datetime(2026, 12, 20, 11)
STEADY = [(s, 130) for s in range(0, 301, 10)]


def alerts(samples, speed=0):
    return [item for item in paced(replay(samples, Monitor()), speed) if isinstance(item, Event)]


def simulate(points, **kwargs):
    samples = (Reading(START + timedelta(seconds=s), v) for s, v in points)
    return [e.kind for e in alerts(samples, **kwargs)]


class ReplayTests(unittest.TestCase):
    def test_confirmed_cook(self):
        fixture = Path(__file__).parent / "fixtures" / "pellet-drop.csv"
        with fixture.open(encoding="utf-8-sig") as file:
            samples = list(readings(file))
        events = alerts(samples)
        self.assertEqual([(e.kind, str(e.time.time())) for e in events], [
            ("drop", "11:12:21"), ("gap", "11:14:15"), ("resumed", "11:18:56"),
            ("gap", "11:44:00"), ("resumed", "11:44:50")])
        prefix = [r for r in samples if r.time <= events[0].time]
        self.assertEqual(alerts(prefix), events[:1])

    def test_brief_dip(self):
        self.assertEqual(simulate(STEADY + [(310, 115), (320, 130), (330, 129)]), [])

    def test_one_warning_until_stable_again(self):
        fall = [(310, 119), (330, 112), (350, 105)]
        again = [(s + 360, v) for s, v in STEADY + fall]
        self.assertEqual(simulate(STEADY + fall + again), ["drop", "drop"])

    def test_gap_cancels_pending_drop(self):
        self.assertEqual(simulate(STEADY + [(310, 119), (410, 100), (440, 90)]),
                         ["gap", "resumed"])

    @patch("smokefire.replay.time.monotonic", side_effect=[0, 0, 0, 6, 11])
    @patch("smokefire.replay.time.sleep")
    def test_scaled_timeout(self, sleep, clock):
        self.assertEqual(simulate([(0, 130), (110, 125)], speed=10), ["gap", "resumed"])
        self.assertEqual([c.args[0] for c in sleep.call_args_list], [6, 5])

    def test_csv_duplicates_and_missing_values(self):
        header = "timestamp,cavity temperature (°C)\n"
        row = '"20/12/2026, 11:00:00 CET",'
        csv = header + "".join(row + v + "\n" for v in ["130", "", "130", "129"])
        self.assertEqual(list(readings(io.StringIO(csv))), [Reading(START, 130), Reading(START, 129)])
