"""One offline companion setup attempt. All times are monotonic seconds.

The caller supplies registration and association results, advances time during
silence and handles any returned outbound frame. No device or network I/O.
"""
import secrets
from enum import Enum, auto

from .adapters import saber

MAX_GREETINGS = 3


class Stage(Enum):
    REGISTRATION = auto()
    GREETING = auto()
    APPROVAL = auto()
    ASSOCIATION = auto()
    VERIFIED = auto()
    REJECTED = auto()
    TIMED_OUT = auto()
    FAILED = auto()


class Setup:
    """Simulated deadlines and retry limits, pending verification on hardware."""

    def __init__(self, now: float, display_name: str = "SmokeFire monitor"):
        saber.encode_name(display_name)  # Validate before registration.
        self.display_name = display_name
        self.companion_id = secrets.token_bytes(16)
        self.appliance_id: bytes | None = None
        self.version = 11
        self._sequence = 0
        self._sent_at = now
        self._seen: set[bytes] = set()
        self.stage = Stage.REGISTRATION
        self.deadline = now + 30

    def _greet(self, now: float) -> bytes:
        self.stage = Stage.GREETING
        self.deadline = now + 5
        self._sequence += 1
        self._sent_at = now
        return saber.greeting(self._sequence, self.companion_id, secrets.token_bytes(32),
                              self.version)

    def registered(self, companion_id: bytes, now: float) -> bytes | None:
        """Only the current companion's registration can start Bluetooth setup."""
        if self.stage is not Stage.REGISTRATION or now < self._sent_at:
            return None
        self.tick(now)
        if self.stage is Stage.TIMED_OUT:
            return None
        if companion_id != self.companion_id:
            self.stage = Stage.FAILED
            return None
        return self._greet(now)

    def tick(self, now: float) -> bytes | None:
        if now < self.deadline:
            return None
        if self.stage is Stage.GREETING and self._sequence < MAX_GREETINGS:
            return self._greet(now)
        if self.stage in (Stage.REGISTRATION, Stage.GREETING, Stage.APPROVAL, Stage.ASSOCIATION):
            self.stage = Stage.TIMED_OUT
        return None

    def receive(self, frame: bytes, now: float, *, received_at: float) -> bytes | None:
        """Use the original arrival time to exclude queued replies from earlier steps."""
        retry = self.tick(now)
        if retry is not None:
            return retry
        if not self._sent_at <= received_at <= now:
            return None
        if self.stage is Stage.GREETING:
            return self._handle_greeting(bytes(frame), now)
        if self.stage is Stage.APPROVAL:
            return self._handle_approval(bytes(frame), now)
        return None

    def _handle_greeting(self, frame: bytes, now: float) -> bytes | None:
        if frame in self._seen:
            return None
        try:
            result, version = saber.greeting_reply(frame)
        except ValueError:
            return None
        if result is saber.GreetingResult.RETRY_VERSION:
            if self._sequence >= MAX_GREETINGS or version == self.version:
                self.stage = Stage.FAILED
                return None
            self._seen.add(frame)
            self.version = version
            return self._greet(now)
        if result is not saber.GreetingResult.PAIRING_REQUIRED or version != self.version:
            self.stage = Stage.FAILED
            return None
        self.stage = Stage.APPROVAL
        self.deadline = now + 60
        self._sent_at = now
        self._sequence += 1
        return saber.pairing_request(self._sequence, self.version, self.companion_id,
                                     secrets.token_bytes(64), self.display_name)

    def _handle_approval(self, frame: bytes, now: float) -> bytes | None:
        try:
            reply = saber.pairing_reply(frame, self.version)
        except ValueError:
            return None
        if reply.approval is saber.Approval.REJECTED:
            self.stage = Stage.REJECTED
            return None
        if reply.approval is saber.Approval.TIMED_OUT:
            self.stage = Stage.TIMED_OUT
            return None
        self.appliance_id = reply.appliance_id
        self.stage = Stage.ASSOCIATION
        self._sent_at = now
        self.deadline = now + 30
        self._sequence += 1
        return saber.greeting(self._sequence, self.companion_id, secrets.token_bytes(32),
                              self.version)

    def check_association(self, companion_id: bytes, appliances: set[bytes],
                          now: float, *, requested_at: float) -> None:
        if self.stage is not Stage.ASSOCIATION:
            return
        self.tick(now)
        if (self.stage is Stage.ASSOCIATION and self._sent_at <= requested_at <= now
                and companion_id == self.companion_id and self.appliance_id in appliances):
            self.stage = Stage.VERIFIED
