"""Tests of the drill's bounded status polling and HTTP assertion logic."""
import unittest
from unittest.mock import patch
import compose_drill as drill


def state(status, running=True):
    return {"State": {"Running": running, "Health": {"Status": status}}}


class DrillTests(unittest.TestCase):
    @patch("compose_drill.inspect", side_effect=[state("starting"), state("healthy")])
    def test_wait_until_healthy(self, inspect):
        pauses = []
        drill.wait_health("fixture", "healthy", clock=lambda: 0, pause=pauses.append)
        self.assertEqual(inspect.call_count, 2)
        self.assertEqual(pauses, [1])

    @patch("compose_drill.inspect", return_value=state("healthy"))
    def test_timeout(self, inspect):
        ticks = iter([0, 2])
        with self.assertRaisesRegex(TimeoutError, "last status healthy"):
            drill.wait_health("fixture", "unhealthy", timeout=1, clock=lambda: next(ticks))

    @patch("compose_drill.inspect", return_value=state("unhealthy", False))
    def test_stopped_container(self, inspect):
        with self.assertRaisesRegex(RuntimeError, "no longer running"):
            drill.wait_health("fixture", "healthy")

    @patch("compose_drill.request", return_value=(503, {"ready": False}))
    def test_http_assertion_detects_wrong_status(self, request):
        with self.assertRaises(AssertionError):
            drill.require_http("/readyz", 200, {"ready": True})


if __name__ == "__main__":
    unittest.main(verbosity=2)
