"""Synthetic wire examples, independent of the production encoder."""
import unittest

from smokefire.adapters import saber


PAIR_REQUIRED = bytes.fromhex("010000000a00ab00000002000bf10e54")
STATUS = bytes.fromhex("010000000a00ab00000002000b80a854")
REPLY = bytes.fromhex("010000005b00ab00000053000b85") + b"\x01" * 16 + b"\x02" * 64
CONFIRMED = REPLY + bytes.fromhex("008e54")


class SaberTests(unittest.TestCase):
    def test_greeting(self):
        expected = bytes.fromhex("010000003a00ab00000032000b70" + "00" * 48 + "9e54")
        self.assertEqual(saber.greeting(1, bytes(16), bytes(32)), expected)

    def test_pairing_name_length_counts_bytes(self):
        expected = bytes.fromhex("010000005d00ab00000055000b0a" + "00" * 80 + "02c3a9ed54")
        self.assertEqual(saber.pairing_request(1, 11, bytes(16), bytes(64), "é"), expected)
        for name in ("", "é" * 17):
            with self.assertRaises(ValueError):
                saber.pairing_request(1, 11, bytes(16), bytes(64), name)

    def test_invalid_identity_fields(self):
        for size in (15, 17):
            with self.assertRaises(ValueError):
                saber.greeting(1, bytes(size), bytes(32))
            with self.assertRaises(ValueError):
                saber.pairing_request(1, 11, bytes(size), bytes(64), "test")
        with self.assertRaises(ValueError):
            saber.greeting(1, bytes(16), bytes(31))
        with self.assertRaises(ValueError):
            saber.pairing_request(1, 11, bytes(16), bytes(65), "test")

    def test_negotiation(self):
        retry = bytes.fromhex("010000000d00ab00000005000a87000100ef54")
        success = bytes.fromhex("010000000a00ab00000002000bf2ec54")
        result = saber.GreetingResult
        self.assertEqual(saber.greeting_reply(retry), (result.RETRY_VERSION, 10))
        self.assertEqual(saber.greeting_reply(PAIR_REQUIRED), (result.PAIRING_REQUIRED, 11))
        self.assertEqual(saber.greeting_reply(success), (result.HANDSHAKE_SUCCESS, 11))

    def test_unrelated_or_invalid_errors_cannot_trigger_retry(self):
        for frame in (
            bytes.fromhex("010000000d00ab00000005000a87000101b154"),
            bytes.fromhex("010000000d00ab00000005000a87000200ba54"),
            bytes.fromhex("010000001000ab00000008000a87000100000100a754"),
            STATUS, CONFIRMED,
        ):
            with self.assertRaises(ValueError):
                saber.greeting_reply(frame)

    def test_approval(self):
        reply = saber.pairing_reply(CONFIRMED, 11)
        self.assertEqual(reply.approval, saber.Approval.CONFIRMED)
        self.assertEqual(reply.appliance_id, b"\x01" * 16)
        self.assertNotIn("appliance_id", repr(reply))
        for tail, outcome in (("01d054", saber.Approval.REJECTED),
                              ("023254", saber.Approval.TIMED_OUT)):
            reply = saber.pairing_reply(REPLY + bytes.fromhex(tail), 11)
            self.assertEqual(reply.approval, outcome)
            self.assertIsNone(reply.appliance_id)

    def test_invalid_approval(self):
        with self.assertRaises(ValueError):
            saber.pairing_reply(CONFIRMED, 10)
        for frame in (STATUS, PAIR_REQUIRED, REPLY + bytes.fromhex("036c54"),
                      bytes.fromhex("010000000a00ab00000002000b859754"),
                      CONFIRMED * 2, CONFIRMED[:-1], b""):
            with self.assertRaises(ValueError):
                saber.pairing_reply(frame, 11)

    def test_corruption_after_sequence_number(self):
        for offset in range(4, len(CONFIRMED)):
            damaged = bytearray(CONFIRMED)
            damaged[offset] ^= 1
            with self.subTest(offset=offset), self.assertRaises(ValueError):
                saber.pairing_reply(bytes(damaged), 11)
