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

The 20-second scan counts nearby BLE devices and prints only Weber candidates. It opens no connection. If the count is zero, check the laptop's Bluetooth adapter. If other devices appear but the grill is absent, try again near the controller with Bluetooth temporarily off on both phones. Leave Wi-Fi connected. During a cook, keep an eye on the grill directly while the phones are disconnected.

To inspect a known grill, replace the example address with the one from the native scan.

```powershell
uv run smokefire discover --inspect 'AA:BB:CC:DD:EE:FF'
```

Inspection scans again, connects only to a matching Weber candidate at the selected address, lists all GATT services, characteristic UUIDs and properties, then disconnects. It requests no pairing and reads or writes no characteristic values. Restore phone Bluetooth after the check and verify Weber Connect reconnects. Keep device addresses private.

On our [EX6 test](ROADMAP.md#native-windows-ex6-check), the grill appeared as `SmokeFire EX6` after both phones' Bluetooth was disabled. Look for `Weber service 01014a75-6e65-81de-a4b2-940b4c6f6b69` in the inspection output.

### Pairing boundary

The [upstream setup sequence](https://github.com/ProspectOre/weber-connect-unofficial/blob/main/ARCHITECTURE.md) requires registering a companion with Weber Cloud, confirming the Bluetooth exchange at the grill, then checking the cloud association. OS pairing alone does not grant telemetry access.

`adapters/saber.py` builds setup messages and validates replies. `pairing.py` tracks one setup attempt using explicit timestamps and simulated registration, Bluetooth and association results. Run `uv run --locked python -m unittest -v tests.test_saber tests.test_pairing` to exercise the exchange offline. These messages have yet to be verified on the EX6. There is no live pairing command, cloud registration or telemetry connection yet.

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

## Contributing

Keep each commit focused and include tests for changed behaviour. Use [Conventional Commits](https://www.conventionalcommits.org/en/v1.0.0/) with a short subject such as `fix(bluetooth): handle unnamed advertisements`. Update this guide and the roadmap when usage or milestones change.

Before submitting a pull request, run `uv run python -m unittest -v` or `make test`. Describe what you verified offline and what you checked on hardware. Use synthetic pairing data and remove device addresses, credentials and personal information from examples and issue reports. Keep monitoring read-only.

GitHub Actions runs the offline tests on Windows and Linux with Python 3.10 and 3.14. Run `uv run --locked python -m unittest -v` to check the committed dependency lock locally.

For vulnerabilities, follow the [private reporting instructions](SECURITY.md).

## License

SmokeFire monitor is available under the [MIT License](LICENSE).
