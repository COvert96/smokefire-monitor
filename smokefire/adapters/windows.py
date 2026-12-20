"""Receive advertisements from Windows via WSL or native Python."""
import asyncio
import base64
import json
import subprocess
import sys
from pathlib import Path

# ProspectOre/weber-connect-unofficial: manifest.json and saber_frames.py
APPLIANCE = "01014a75-6e65-81de-a4b2-940b4c6f6b69"
SERVICES = {APPLIANCE, "a9ad69c3-ef84-490c-9749-b93f9165b477"}


def matches(name, ids, services):
    return bool(
        (name or "").lower().startswith(("weber", "smokefire", "connect hub"))
        or {3570, 1989}.intersection(ids)
        or SERVICES.intersection(uuid.lower() for uuid in services)
    )


def scan_wsl():
    script = Path(__file__).with_name("listen.ps1").read_text()
    encoded = base64.b64encode(script.encode("utf-16le")).decode()
    try:
        data = subprocess.check_output(
            ["powershell.exe", "-NoProfile", "-NonInteractive", "-EncodedCommand", encoded],
            timeout=35,
        )
    except (OSError, subprocess.SubprocessError) as exc:
        raise RuntimeError("WSL scan failed. Try native Windows Python (see README.md).") from exc

    seen = set()
    for line in data.splitlines():
        ad = json.loads(line.decode("utf-8", errors="replace"))
        address = ad["address"]
        if address not in seen and matches(ad["name"], ad["ids"], ad["services"]):
            seen.add(address)
            print(f"Candidate {len(seen)}: {ad['name'] or 'unnamed'}, "
                  f"{ad['rssi']} dBm, manufacturer IDs {ad['ids']}")
    if not seen:
        print("No Weber match." if data.strip() else "No Bluetooth advertisements received.")


async def inspect_services(client, device):
    async with client(device, timeout=15, pair=False) as connection:
        recognised = False
        for service in connection.services:
            is_weber = service.uuid.lower() in SERVICES
            recognised |= is_weber
            print(f"{'Weber service' if is_weber else 'Service'} {service.uuid}")
            for characteristic in service.characteristics:
                print(f"  {characteristic.uuid} {characteristic.properties}")
        if not recognised:
            raise RuntimeError("No recognised Weber service on this device.")


async def scan_native(scanner, client, address: str | None):
    devices = await scanner.discover(timeout=20, return_adv=True)
    print(f"Nearby Bluetooth LE devices: {len(devices)}")
    found = False
    for device, ad in devices.values():
        name = ad.local_name or device.name
        services = set(ad.service_uuids).union(ad.service_data)
        if not matches(name, ad.manufacturer_data, services):
            continue
        found = True
        print(f"{device.address}  {name or 'unnamed'}  {ad.rssi} dBm")
        if address and device.address.casefold() == address.casefold():
            await inspect_services(client, device)
            return
    if address:
        raise RuntimeError("Selected Weber device was not detected. No connection attempted.")
    if not found:
        print("No Weber match." if devices else "No Bluetooth advertisements received.")


def discover(address: str | None):
    if sys.platform != "win32" and address:
        raise RuntimeError("Run --inspect using native Windows Python (see README.md).")
    print("Scanning for Weber devices for 20 seconds...", flush=True)
    if sys.platform != "win32":
        scan_wsl()
        return
    try:
        from bleak import BleakClient, BleakScanner
        from bleak.exc import BleakError
    except ImportError as exc:
        raise RuntimeError("Install Bleak in Windows Python. See README.md.") from exc
    try:
        asyncio.run(scan_native(BleakScanner, BleakClient, address))
    except BleakError as exc:
        raise RuntimeError(str(exc)) from exc
