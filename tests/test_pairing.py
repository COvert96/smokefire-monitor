import unittest

from smokefire.pairing import Setup, Stage
from tests.saber_frames import CONFIRMED, HANDSHAKE, PAIR_REQUIRED, REPLY, RETRY, STATUS


class SetupTests(unittest.TestCase):
    def setUp(self):
        self.setup = Setup(0)
        self.companion = self.setup.companion_id
        self.grill = b"\x01" * 16

    def start(self):
        return self.setup.registered(self.companion, 1)

    def request_approval(self):
        self.start()
        return self.setup.receive(PAIR_REQUIRED, 2, received_at=2)

    def test_registration_required(self):
        self.assertIsNone(self.setup.receive(PAIR_REQUIRED, 0, received_at=0))
        self.assertIsNone(self.setup.registered(b"other", 1))
        self.assertIsNone(self.start())
        self.assertEqual(self.setup.stage, Stage.FAILED)
        late = Setup(0)
        self.assertIsNone(late.registered(late.companion_id, 30))
        self.assertEqual(late.stage, Stage.TIMED_OUT)

    def test_only_fresh_matching_association_completes_setup(self):
        request = self.request_approval()
        self.assertEqual(request[12:30], b"\x0b\x0a" + self.companion)
        final = self.setup.receive(CONFIRMED, 3, received_at=3)
        self.assertEqual(final[12:30], b"\x0b\x70" + self.companion)
        self.assertEqual(self.setup.stage, Stage.ASSOCIATION)
        self.assertIsNone(self.setup.receive(CONFIRMED, 4, received_at=4))
        self.setup.check_association(self.companion, {self.grill}, 5, requested_at=2)
        self.setup.check_association(b"other", {self.grill}, 6, requested_at=5)
        self.setup.check_association(self.companion, {bytes(16)}, 7, requested_at=6)
        self.assertEqual(self.setup.stage, Stage.ASSOCIATION)
        self.setup.check_association(self.companion, {self.grill}, 8, requested_at=7)
        self.setup.tick(500)
        self.assertEqual(self.setup.stage, Stage.VERIFIED)

    def test_negotiation_and_duplicate_retry(self):
        first = self.start()
        second = self.setup.receive(RETRY, 2, received_at=2)
        self.assertEqual(second[:4], (2).to_bytes(4, "little"))
        self.assertEqual(second[12:14], b"\x0a\x70")
        self.assertNotEqual(first[-34:-2], second[-34:-2])
        self.assertIsNone(self.setup.receive(RETRY, 3, received_at=3))
        required = bytes.fromhex("010000000a00ab00000002000af1ca54")
        request = self.setup.receive(required, 4, received_at=4)
        self.assertEqual(request[12:14], b"\x0a\x0a")
        self.assertIsNone(self.setup.receive(CONFIRMED, 5, received_at=5))
        confirmed = CONFIRMED[:12] + b"\x0a" + CONFIRMED[13:-2] + bytes.fromhex("9254")
        self.assertIsNotNone(self.setup.receive(confirmed, 6, received_at=6))
        self.assertEqual(self.setup.stage, Stage.ASSOCIATION)

    def test_three_greetings_maximum(self):
        self.start()
        self.assertIsNone(self.setup.tick(5))
        self.assertIsNotNone(self.setup.tick(6))
        self.assertIsNotNone(self.setup.tick(11))
        self.assertIsNone(self.setup.receive(PAIR_REQUIRED, 12, received_at=10))
        self.assertIsNone(self.setup.tick(16))
        self.assertEqual(self.setup.stage, Stage.TIMED_OUT)

    def test_no_repeated_approval_prompt_or_deadline_extension(self):
        self.request_approval()
        for frame in (PAIR_REQUIRED, STATUS, b"broken"):
            self.assertIsNone(self.setup.receive(frame, 10, received_at=9))
        self.assertIsNone(self.setup.receive(CONFIRMED, 11, received_at=1))
        self.assertEqual(self.setup.stage, Stage.APPROVAL)
        self.assertIsNone(self.setup.receive(CONFIRMED, 62, received_at=62))
        self.assertEqual(self.setup.stage, Stage.TIMED_OUT)

    def test_controller_refusal_is_final(self):
        for tail, stage in (("01d054", Stage.REJECTED), ("023254", Stage.TIMED_OUT)):
            attempt = Setup(0)
            attempt.registered(attempt.companion_id, 1)
            attempt.receive(PAIR_REQUIRED, 2, received_at=2)
            attempt.receive(REPLY + bytes.fromhex(tail), 3, received_at=3)
            self.assertIsNone(attempt.receive(CONFIRMED, 4, received_at=4))
            self.assertEqual(attempt.stage, stage)

    def test_handshake_alone_cannot_pair(self):
        self.start()
        self.assertIsNone(self.setup.receive(HANDSHAKE, 2, received_at=2))
        self.assertEqual(self.setup.stage, Stage.FAILED)

    def test_association_deadline(self):
        self.request_approval()
        self.setup.receive(CONFIRMED, 3, received_at=3)
        self.setup.check_association(self.companion, {self.grill}, 33, requested_at=32)
        self.assertEqual(self.setup.stage, Stage.TIMED_OUT)
