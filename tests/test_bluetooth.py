import io
import unittest
from contextlib import redirect_stdout
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch

from smokefire.adapters.windows import APPLIANCE, scan_native, scan_wsl


class DiscoveryTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.device = SimpleNamespace(address="AA:BB", name=None)
        self.ad = SimpleNamespace(local_name=None, manufacturer_data={3570: b""},
                                  service_uuids=[], service_data={}, rssi=-50)
        self.scanner = MagicMock()
        self.scanner.discover = AsyncMock(return_value={"test": (self.device, self.ad)})
        self.client = MagicMock()
        self.output = io.StringIO()
        redirect = redirect_stdout(self.output)
        redirect.__enter__()
        self.addCleanup(redirect.__exit__, None, None, None)

    async def test_scan_never_connects(self):
        await scan_native(self.scanner, self.client, None)
        self.client.assert_not_called()
        self.assertIn("AA:BB", self.output.getvalue())

    async def test_service_data_only(self):
        self.ad.manufacturer_data = {}
        self.ad.service_data = {APPLIANCE.upper(): b"private"}
        await scan_native(self.scanner, self.client, None)
        self.assertIn("AA:BB", self.output.getvalue())
        self.assertNotIn("private", self.output.getvalue())
        self.client.assert_not_called()

    async def test_unrelated_devices_counted_but_private(self):
        self.ad.manufacturer_data = {}
        self.ad.local_name = "Headphones"
        await scan_native(self.scanner, self.client, None)
        output = self.output.getvalue()
        self.assertIn("devices: 1", output)
        self.assertIn("No Weber match", output)
        self.assertNotIn("Headphones", output)
        self.assertNotIn("AA:BB", output)

    async def test_inspect_only_selected_weber(self):
        self.ad.manufacturer_data = {}
        with self.assertRaises(RuntimeError):
            await scan_native(self.scanner, self.client, "AA:BB")
        self.ad.local_name = "SmokeFire"
        with self.assertRaises(RuntimeError):
            await scan_native(self.scanner, self.client, "CC:DD")
        self.client.assert_not_called()

    async def test_inspection_disconnects_without_pairing(self):
        service = SimpleNamespace(uuid=APPLIANCE, characteristics=[])
        context = self.client.return_value
        char = SimpleNamespace(uuid="other-char", properties=["notify"])
        other = SimpleNamespace(uuid="other-service", characteristics=[char])
        context.__aenter__.return_value = SimpleNamespace(services=[service, other])
        await scan_native(self.scanner, self.client, "aa:bb")
        self.client.assert_called_once_with(self.device, timeout=15, pair=False)
        context.__aexit__.assert_awaited_once()
        self.assertIn(APPLIANCE, self.output.getvalue())
        self.assertIn("other-service", self.output.getvalue())
        self.assertIn("other-char ['notify']", self.output.getvalue())

    async def test_unrecognised_profile_disconnects(self):
        context = self.client.return_value
        service = SimpleNamespace(uuid="unknown", characteristics=[])
        context.__aenter__.return_value = SimpleNamespace(services=[service])
        with self.assertRaisesRegex(RuntimeError, "No recognised Weber service"):
            await scan_native(self.scanner, self.client, "AA:BB")
        context.__aexit__.assert_awaited_once()
        self.assertIn("Service unknown", self.output.getvalue())

    @patch("smokefire.adapters.windows.subprocess.check_output")
    def test_wsl_deduplicates(self, run):
        run.return_value = (b'{"address":"123","ids":[1989],"services":[],'
                            b'"name":null,"rssi":-42}\n') * 2
        scan_wsl()
        self.assertEqual(self.output.getvalue().count("Candidate"), 1)
