from __future__ import annotations

import unittest

from signal_guard import HysteresisHoldGate, PrioritizedEvent, PriorityTTLQueue


class TestSignalGuard(unittest.TestCase):
    def test_event_ttl(self) -> None:
        ev = PrioritizedEvent(priority=1, created_ms=100, ttl_ms=200, payload="cue")
        self.assertFalse(ev.is_expired(300))
        self.assertTrue(ev.is_expired(301))

    def test_heartbeat_and_priority(self) -> None:
        q = PriorityTTLQueue(heartbeat_timeout_ms=500)
        self.assertFalse(q.is_healthy(1000))

        q.record_heartbeat(1000)
        self.assertTrue(q.is_healthy(1500))
        self.assertFalse(q.is_healthy(1501))

        q.push(PrioritizedEvent(priority=2, created_ms=1000, ttl_ms=50, payload="old"))
        q.push(PrioritizedEvent(priority=0, created_ms=1100, ttl_ms=500, payload="urgent"))

        got = q.pop_valid(1200)
        self.assertIsNotNone(got)
        self.assertEqual(got.payload, "urgent")
        self.assertIsNone(q.pop_valid(1200))

    def test_hysteresis_hold_and_cooldown(self) -> None:
        gate = HysteresisHoldGate(
            low_threshold=10.0,
            high_threshold=20.0,
            hold_ms=150,
            cooldown_ms=100,
        )
        self.assertFalse(gate.step(20.0, 200))
        self.assertTrue(gate.step(20.0, 350))
        self.assertFalse(gate.step(10.0, 400))
        self.assertFalse(gate.step(30.0, 449))


if __name__ == "__main__":
    unittest.main()
