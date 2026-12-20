# Native Windows handoff

Continue the SmokeFire EX6 monitor from native Windows PowerShell. Read README.md and ROADMAP.md, then run `uv sync`, `uv run python -m unittest -v` and `uv run smokefire replay tests/fixtures/pellet-drop.csv`. Preserve the 11:12:21 alert and both separate gap warnings. The original CSV is private and unnecessary.

WSL discovery failed for the user and Windows interop failed in the prior Codex session. Native Bluetooth has only been tested with mocks. Check which Python uv selected, then run `uv run smokefire discover` on Windows. If the grill is absent, coordinate a short retry near it with the user temporarily disabling phone Bluetooth. Leave Wi-Fi connected. Restore phone Bluetooth afterwards.

Inspect only the user's confirmed grill using `uv run smokefire discover --inspect ADDRESS`. Report service UUIDs and characteristic properties. Keep addresses, credentials and captures out of Git. The controller may be cooking. Keep Weber Connect available and send no cooking, mode, Wi-Fi or shutdown commands.

Work toward read-only live chamber and probe readings. Check the upstream reference linked in README.md against the actual services. Weber companion pairing is not implemented. Coordinate physical confirmation with the user, verify cloud association, and store any credentials outside the repo. Keep adapters separate from the deterministic detector. Prefer small tested changes. Update ROADMAP.md with verified progress and outstanding hardware limitations.
