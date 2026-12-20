# SmokeFire EX6 monitor

Get a useful warning on the Windows laptop when the grill starts losing heat during a cook. Keep monitoring read-only and leave Weber Connect running alongside it.

## First test case

[Reduced replay fixture](tests/fixtures/pellet-drop.csv) · All times CET

The cook confirmed a pellet feed problem during this interval. Mixing the pellets at the bottom of the hopper restored the feed. The export doesn't tell us when that happened or why samples stopped.

| Time | Chamber reading |
| --- | --- |
| 11:11:43 | 130.0°C, steady before the drop |
| 11:12:00 | 119.4°C |
| 11:12:29 | 109.2°C |
| 11:13:15 | 103.5°C, last sample before a 5 min 41 s gap |
| 11:18:56 | 130.0°C, first sample back |

**First milestone** — Replay this cook and issue one “Grill temperature falling — check pellet feed” warning before the gap, ideally by 11:12:29. Use only samples available at the time. A three-minute wait would miss the whole recorded decline.

## Run locally

Use uv from the repository root.

```bash
uv run smokefire replay tests/fixtures/pellet-drop.csv
uv run smokefire replay tests/fixtures/pellet-drop.csv --speed 60 --verbose
uv run python -m unittest -v
```

Replay is offline. The first command runs instantly. The second prints readings at 60× speed. The fixture preserves the incident and gaps. Full exports stay local.

The [CI workflow](.github/workflows/test.yml) covers offline tests on Windows and Linux. Bluetooth discovery, controller approval and live temperature comparisons need separate hardware checks.

The first replay warned once at **11:12:21** (111.4°C). A two-minute baseline also flagged startup, so the detector now waits for five minutes within a 4°C range. It uses the median as the baseline. A fall of at least 10°C must persist for 20 seconds and deepen before the warning fires. It rearms after another stable window. A 60-second gap clears the baseline and triggers a separate warning. Tune with `--drop`, `--hold` and `--timeout`.

These defaults fit one cook. The detector can miss problems before the baseline forms or during gradual declines. Lid openings and deliberate setpoint changes may trigger it.

## Small steps

- [x] Plot the export with `uv run python tools/plot.py` and label the confirmed incident.
- [x] Replay the CSV in Python using its timestamps. Ignore exact duplicates and preserve gaps.
- [x] Test a sustained drop from a stable baseline and check startup on the first export.
- [ ] Collect a labelled lid opening for comparison. Temperature alone can't identify the cause.
- [x] Warn separately when readings stop. Test with the second gap (11:43:00–11:44:50) and avoid inferring a temperature drop from silence.
- [x] Add passive discovery and a targeted Windows service inspection command. See [Bluetooth setup](README.md#bluetooth-on-windows).
- [x] Verify discovery on the EX6 and identify its GATT service family.
- [x] Encode Saber setup messages and test version and physical approval replies offline.
- [x] Simulate the full setup flow with bounded retries, timeouts, stale replies and a separate cloud association check.
- [ ] Test a Bluetooth transport with a simulated client, including notification timestamps, cached reads and disconnection on failure.
- [ ] Register a companion, confirm pairing on the controller and verify cloud association.
- [ ] Compare live readings with Weber Connect and reuse the detector for Windows notifications. Follow the [planned package structure](README.md#planned-package-structure) when separating live and replay workflows.
- [ ] Later, explore Home Assistant and investigate the socket 1 vs 2 discrepancy using a reference thermometer.

## Setup notes

EX6, likely Gen 2 · software `2.0.3_7398` · controller `04088`. Live EX6 temperature access is still unverified.

### Native Windows EX6 check

On 2026-12-20, Python 3.12.13 and Bleak 3.1.0 received advertisements but found no Weber match on the initial scan. With both phones' Bluetooth off, two scans found `SmokeFire EX6` at −69 and −64 dBm. This doesn't establish how many concurrent connections the grill supports.

Inspection returned standard services `1800`, `180a`, `1801` and three custom services. Append `4a75-6e65-81de-a4b2-940b4c6f6b69` to each four-digit custom prefix below. Properties come from GATT discovery. Role names follow the [upstream constants](https://github.com/ProspectOre/weber-connect-unofficial/blob/main/custom_components/weber_connect/saber_frames.py).

| Service | Characteristics | Properties |
| --- | --- | --- |
| 0101 | 3101 status, 3102 notification, 3108 response | read, notify |
| 0101 | 3103 command | write |
| 0101 | 3104 session, 3106 | read, write |
| 0101 | 3105 | read |
| 0303 | 4301, 4303, 4304 | write |
| 0303 | 4302 | write, write without response |
| 0303 | 4305 | read, notify |
| 0303 | 4306, 4307, 4309, 430a | read |
| 0306 | 4401, 4402 | read, write |

The [upstream setup flow](https://github.com/ProspectOre/weber-connect-unofficial/blob/main/ARCHITECTURE.md) registers a private cloud companion before opening a Bluetooth session. Coordinate a physical confirmation window before registration because an abandoned attempt may leave an unused cloud record. Verify association with the intended grill before trying the authenticated WebSocket for telemetry. Keep credentials out of logs and fixtures.

The offline adapter starts at message version 11 and recognises an explicit unsupported-version reply as a retry signal. It currently accepts only an 81-byte pairing payload at the negotiated version. Verify those assumptions against the EX6 during supervised setup. A valid checksum alone cannot establish identity or freshness.

The simulation allows 30 seconds for registration, up to three five-second greetings, one 60-second physical approval window and 30 seconds for association. These are test assumptions. Queued notifications retain their original arrival times. A newly read cached characteristic still needs a freshness check in the Bluetooth adapter. Verification requires a fresh association lookup for the same companion containing the appliance ID returned on approval.
