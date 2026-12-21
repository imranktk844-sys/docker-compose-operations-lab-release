"""Black-box tests against the actual HTTP process, no pip packages."""
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import urlopen


def request(base, endpoint):
    try:
        response = urlopen(base + endpoint, timeout=3)
    except HTTPError as exc:
        response = exc
    with response:
        return response.status, json.load(response)


class ServiceSmoke(unittest.TestCase):
    def test_start_failure_and_recovery(self):
        with tempfile.TemporaryDirectory() as temp:
            marker = Path(temp) / "ready"
            service = Path(__file__).with_name("service.py")
            with subprocess.Popen(
                [sys.executable, str(service)],
                env={**os.environ, "HOST": "127.0.0.1", "PORT": "0", "READY_FILE": str(marker)},
                stdout=subprocess.PIPE,
                text=True,
            ) as process:
                try:
                    startup = process.stdout.readline()
                    self.assertTrue(startup.startswith("listening on "), startup)
                    base = "http://127.0.0.1:" + startup.split()[-1]
                    self.assertEqual(request(base, "/healthz"), (200, {"alive": True}))
                    self.assertEqual(request(base, "/readyz"), (200, {"ready": True}))
                    self.assertEqual(request(base, "/")[1]["service"], "compose-ops-lab")
                    self.assertEqual(request(base, "/missing")[0], 404)

                    marker.unlink()
                    self.assertEqual(request(base, "/healthz")[0], 200)
                    self.assertEqual(request(base, "/readyz"), (503, {"ready": False}))
                    self.assertEqual(request(base, "/"), (503, {"ready": False}))

                    marker.touch()
                    self.assertEqual(request(base, "/readyz")[0], 200)
                    self.assertEqual(request(base, "/")[0], 200)
                finally:
                    process.terminate()
                    process.wait(timeout=5)


if __name__ == "__main__":
    unittest.main(verbosity=2)
