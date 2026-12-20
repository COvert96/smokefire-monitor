"""Synthetic setup replies, independent of the production encoder."""

PAIR_REQUIRED = bytes.fromhex("010000000a00ab00000002000bf10e54")
STATUS = bytes.fromhex("010000000a00ab00000002000b80a854")
REPLY = bytes.fromhex("010000005b00ab00000053000b85") + b"\x01" * 16 + b"\x02" * 64
CONFIRMED = REPLY + bytes.fromhex("008e54")
RETRY = bytes.fromhex("010000000d00ab00000005000a87000100ef54")
HANDSHAKE = bytes.fromhex("010000000a00ab00000002000bf2ec54")
