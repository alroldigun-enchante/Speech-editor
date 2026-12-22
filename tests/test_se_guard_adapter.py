from __future__ import annotations

import unittest

from se_guard_adapter import SpeechEditorGuardBridge


class TestSpeechEditorGuardBridge(unittest.TestCase):
    def test_closed_window_blocks_cues(self) -> None:
        bridge = SpeechEditorGuardBridge(ttl_ms=220, heartbeat_timeout_ms=500)
        bridge.ingest_frame(1000)

        self.assertFalse(bridge.push_cue("темп_ровный", now_ms=1000))
        healthy, cue = bridge.poll_cue(1050)
        self.assertTrue(healthy)
        self.assertIsNone(cue)

    def test_window_ttl_and_heartbeat_recovery(self) -> None:
        bridge = SpeechEditorGuardBridge(ttl_ms=200, heartbeat_timeout_ms=500)
        self.assertTrue(bridge.toggle_window())
        bridge.ingest_frame(1000)

        self.assertTrue(bridge.push_cue("старое", now_ms=1000, priority=2))
        self.assertTrue(bridge.push_cue("срочное", now_ms=1050, priority=0))

        healthy, cue = bridge.poll_cue(1260)
        self.assertTrue(healthy)
        self.assertIsNotNone(cue)
        self.assertEqual(cue.payload, "срочное")

        bridge.push_cue("после_обрыва", now_ms=1260, priority=1)
        healthy, cue = bridge.poll_cue(1800)
        self.assertFalse(healthy)
        self.assertIsNone(cue)

        bridge.ingest_frame(1850)
        healthy, cue = bridge.poll_cue(1850)
        self.assertTrue(healthy)
        self.assertIsNotNone(cue)
        self.assertEqual(cue.payload, "после_обрыва")


if __name__ == "__main__":
    unittest.main()
