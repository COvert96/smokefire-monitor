# SmokeFire monitor

Replay Weber Connect CSV exports and warn when the grill loses heat. This unofficial project supports offline replay and Bluetooth discovery. Live monitoring and Weber pairing are still in development.

## Quick start

Install [uv](https://docs.astral.sh/uv/getting-started/installation/) and run these commands from the repository root in PowerShell or a Linux shell. Python 3.10+ is supported. Bleak is installed automatically on Windows.

```console
uv sync
uv run python -m unittest -v
uv run smokefire replay tests/fixtures/pellet-drop.csv
```

The sample should warn once at **11:12:21** and report two gaps. See the [roadmap](ROADMAP.md) for detector settings. For your own data, run `uv run smokefire replay GraphData.csv`. Keep exports, credentials and logs local. The tracked fixture contains only downsampled chamber readings with a replacement date and the original times of day.

Make is optional. Run `make help` for shortcuts, or `make replay CSV=GraphData.csv` for a local export. Commit `uv.lock` with dependency changes.

## Bluetooth on Windows

Use native Windows PowerShell. Leave the phones connected for the first scan.

```powershell
uv run smokefire discover
```

The native scan requests advertisement details without opening a connection. If the grill is absent, try a short scan near the controller with Bluetooth temporarily off on the phones using it. Leave Wi-Fi connected. Restore phone Bluetooth after the check.

To inspect a known grill, replace the example address with the one from the native scan.

```powershell
uv run smokefire discover --inspect 'AA:BB:CC:DD:EE:FF'
```

Inspection briefly uses a Bluetooth connection slot, lists the first recognised Weber service and its characteristics, then disconnects. It sends no grill commands and requests no pairing. Only share the service UUIDs and properties if troubleshooting. Device addresses can stay private.

### Pairing boundary

The [upstream setup sequence](https://github.com/ProspectOre/weber-connect-unofficial/blob/main/ARCHITECTURE.md) requires registering a companion with Weber Cloud, confirming the Bluetooth exchange at the grill, then checking the cloud association. OS pairing alone does not grant telemetry access. This project has no companion registration or pairing implementation yet.

## Design

One Python process, with boundaries around the parts that change independently.

- `monitor.py` owns the detection state for one grill. Feed it timestamped Celsius readings and call `tick` during silence. A fresh monitor starts each replay.
- `adapters/weber_csv.py` handles Weber's column names, repeated rows and local timestamps. Exports must stay in chronological order within one time zone.
- `replay.py` emits readings and alerts in event order. Playback speed affects only delivery. A live adapter will need an independent timer so a stalled connection cannot stall gap alerts.
- `adapters/windows.py` isolates Bluetooth discovery. Only native Windows needs Bleak. Discovery results are device metadata, separate from temperature readings.
- `cli.py` selects sources and displays results. The historical plotting utility lives in `tools/`.
- `tests/` includes the recorded incident and simulated Bluetooth checks. The regression input lives under `tests/fixtures/`.

Keep raw exports for replay. Add persistence when live readings need to survive a restart. No broker or background service is required for the current workflow.

### Planned package structure

As live monitoring grows, split modules when they gain distinct responsibilities. This is a direction for the code under `smokefire/`. Keep the current files until a split helps.

```text
smokefire/
├── domain/          readings.py, events.py, detection.py
├── application/     monitoring.py, replay.py
├── adapters/        bluetooth/, weber_cloud/, csv/, notifications/
└── cli.py
```

The domain owns detection rules and accepts timestamps explicitly. The application feeds readings and timer ticks into the same detector for replay and live monitoring. Adapters translate external protocols and deliver notifications. The CLI wires them together. Keep platform, network and file access out of the domain.

The first useful split comes when live telemetry joins replay. Move the shared rules from `monitor.py` into the domain and keep connection retries and clock scheduling in the live monitoring workflow. Both paths should produce the same alerts for the same readings and timing.
