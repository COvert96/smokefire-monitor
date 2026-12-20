"""SmokeFire monitor and Bluetooth diagnostics."""
import argparse
import csv
import math
import subprocess

from .adapters.weber_csv import readings
from .monitor import Monitor, Reading
from .replay import paced, replay


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(required=True, dest="command")
    scan = commands.add_parser("discover", help="scan for Weber Bluetooth devices")
    scan.add_argument("--inspect", metavar="ADDRESS", help="native Bluetooth service check")
    cmd = commands.add_parser("replay", help="replay a Weber CSV offline")
    cmd.add_argument("csv")
    cmd.add_argument("--speed", type=float, default=0, help="0 = instant, 1 = real time")
    cmd.add_argument("--verbose", action="store_true", help="print chamber readings")
    cmd.add_argument("--drop", type=float, default=10, help="temperature drop in °C")
    cmd.add_argument("--hold", type=float, default=20, help="seconds below threshold")
    cmd.add_argument("--timeout", type=float, default=60, help="seconds without readings")
    args = parser.parse_args(argv)
    if args.command == "discover":
        from .adapters.windows import discover
        try:
            discover(args.inspect)
        except (OSError, RuntimeError, subprocess.SubprocessError) as exc:
            parser.exit(1, f"Discovery failed: {exc}\n")
        return
    if not all(math.isfinite(x) and x > 0 for x in (args.drop, args.hold, args.timeout)):
        parser.error("drop, hold and timeout must be positive finite numbers")
    if not math.isfinite(args.speed) or args.speed < 0:
        parser.error("speed must be finite and nonnegative")
    monitor = Monitor(drop=args.drop, hold=args.hold, timeout=args.timeout)
    print("Offline replay · times from export", flush=True)
    try:
        with open(args.csv, encoding="utf-8-sig", newline="") as file:
            for item in paced(replay(readings(file), monitor), args.speed):
                if isinstance(item, Reading):
                    if args.verbose:
                        print(f"{item.time:%H:%M:%S}  {item.celsius:5.1f}°C", flush=True)
                else:
                    print(f"{item.time:%H:%M:%S}  {item.kind:8} {item.message}", flush=True)
    except (OSError, ValueError, csv.Error) as exc:
        parser.error(str(exc))
