"""Offline Weber Saber setup messages. No Bluetooth, cloud or cooking operations.

Wire format reference: ProspectOre/weber-connect-unofficial, saber_frames.py
and bluetooth.py. Frame integrity does not authenticate the responding device.
"""
import struct
from dataclasses import dataclass, field
from enum import Enum

_HEADER = struct.Struct("<IH4sHBB")
_PLAIN = bytes.fromhex("ab000000")


def _crc8(data: bytes) -> int:
    """CRC-8/MAXIM-DOW over the envelope excluding its markers and checksum."""
    crc = 0
    for byte in data:
        crc ^= byte
        for _ in range(8):
            crc = (crc >> 1) ^ (0x8C if crc & 1 else 0)
    return crc


def _encode(sequence: int, version: int, kind: int, payload: bytes) -> bytes:
    size = len(payload) + 2  # Version and kind are part of the appliance body.
    frame = _HEADER.pack(sequence, size + 8, _PLAIN, size, version, kind) + payload
    return frame + bytes((_crc8(frame[7:]), 0x54))


def greeting(sequence: int, companion_id: bytes, nonce: bytes, version: int = 11) -> bytes:
    if len(companion_id) != 16 or len(nonce) != 32:
        raise ValueError("Expected a 16-byte companion ID and 32-byte nonce")
    return _encode(sequence, version, 0x70, companion_id + nonce)


def encode_name(display_name: str) -> bytes:
    name = display_name.encode("utf-8")
    if not 1 <= len(name) <= 32:
        raise ValueError("Display name must occupy 1 to 32 UTF-8 bytes")
    return bytes([len(name)]) + name


def pairing_request(sequence: int, version: int, companion_id: bytes,
                    pairing_value: bytes, display_name: str) -> bytes:
    if len(companion_id) != 16 or len(pairing_value) != 64:
        raise ValueError("Expected a 16-byte companion ID and 64-byte pairing value")
    payload = companion_id + pairing_value + encode_name(display_name)
    return _encode(sequence, version, 0x0A, payload)


def _decode(frame: bytes) -> tuple[int, int, bytes]:
    if len(frame) < _HEADER.size + 2:
        raise ValueError("Incomplete setup reply")
    _, length, prefix, size, version, kind = _HEADER.unpack_from(frame)
    if (length != len(frame) - 6 or prefix != _PLAIN or size != length - 8
            or frame[-1] != 0x54 or frame[-2] != _crc8(frame[7:-2])):
        raise ValueError("Invalid setup reply")
    return version, kind, frame[_HEADER.size:-2]


class GreetingResult(Enum):
    RETRY_VERSION = 0x87
    PAIRING_REQUIRED = 0xF1
    HANDSHAKE_SUCCESS = 0xF2


def greeting_reply(frame: bytes) -> tuple[GreetingResult, int]:
    """Return a retry only for an explicit unsupported-version error."""
    version, kind, payload = _decode(frame)
    result = GreetingResult(kind)
    if result is GreetingResult.RETRY_VERSION:
        # Error fields use one-byte tags and lengths. Tag zero is the error code.
        code = None
        offset = 0
        while offset < len(payload):
            if len(payload) - offset < 2:
                raise ValueError("Truncated greeting error")
            tag, length = payload[offset:offset + 2]
            offset += 2
            if offset + length > len(payload):
                raise ValueError("Truncated greeting error")
            if tag == 0:
                if code is not None:
                    raise ValueError("Duplicate greeting error code")
                code = payload[offset:offset + length]
            offset += length
        if code != b"\x00":
            raise ValueError("Greeting failed")
    return result, version


class Approval(Enum):
    CONFIRMED = 0
    REJECTED = 1
    TIMED_OUT = 2


@dataclass(frozen=True)
class PairingReply:
    approval: Approval
    appliance_id: bytes | None = field(repr=False)


def pairing_reply(frame: bytes, version: int) -> PairingReply:
    """Physical approval still requires independent cloud association verification."""
    received_version, kind, payload = _decode(frame)
    if received_version != version or kind != 0x85 or len(payload) != 81:
        raise ValueError("Unexpected pairing reply")
    approval = Approval(payload[80])
    # Discard the intervening 64-byte field and retain an ID only on approval.
    return PairingReply(approval, payload[:16] if approval is Approval.CONFIRMED else None)
