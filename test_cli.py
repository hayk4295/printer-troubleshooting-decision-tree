import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parent


def run(*args, answers=None):
    return subprocess.run([sys.executable, str(ROOT / "troubleshoot.py"), *args, "--json"],
                          input=answers, capture_output=True, text=True, timeout=5)


class CliTests(unittest.TestCase):
    def test_example_paused(self):
        r = run("--input", str(ROOT / "paused-queue.json"))
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(json.loads(r.stdout)["branch"], "paused_queue")

    def test_interactive_stops_on_panel_issue(self):
        r = run("--interactive", answers="yes\njam\n")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(json.loads(r.stdout)["branch"], "paper_jam")
        self.assertNotIn("How is it attached?", r.stderr)

    def test_interactive_follow_through(self):
        r = run("--interactive", answers="yes\nready\nnetwork\nyes\nnormal\nfail\n")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(json.loads(r.stdout)["branch"], "escalate")

    def test_application_when_os_printing_passes(self):
        with tempfile.TemporaryDirectory() as tmp:
            f = Path(tmp) / "case.json"
            f.write_text('{"power":"yes","panel":"ready","connection":"usb","reachable":"yes","test_page":"pass"}')
            r = run("--input", str(f))
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertEqual(json.loads(r.stdout)["branch"], "application_check")

    def test_bad_configuration(self):
        with tempfile.TemporaryDirectory() as tmp:
            f = Path(tmp) / "bad.json"
            f.write_text('{"secret":"unused"}')
            self.assertEqual(run("--input", str(f)).returncode, 2)
