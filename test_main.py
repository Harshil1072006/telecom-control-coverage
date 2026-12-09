import unittest
from copy import deepcopy
from pathlib import Path
import json
import subprocess
import sys

from main import analyze

FIXTURE = json.loads((Path(__file__).parent / "examples" / "demo.json").read_text())


class CoverageTests(unittest.TestCase):
    def test_coverage_gaps_and_orphans(self):
        result = analyze(FIXTURE)
        self.assertEqual(result["covered"], 1)
        self.assertEqual(result["orphaned_evidence"], ["EV4"])
        self.assertEqual(result["controls"][1]["missing_kinds"], ["review"])
        self.assertEqual(result["controls"][1]["excluded"], {"EV3": "stale"})

    def test_exact_age_boundary_is_accepted(self):
        self.assertEqual(analyze(FIXTURE)["controls"][0]["usable"]["record"], ["EV2"])

    def test_pending_and_future_excluded(self):
        data = deepcopy(FIXTURE)
        data["evidence"][0]["status"] = "pending"
        data["evidence"][1]["collected_at"] = "2026-04-06T00:00:00Z"
        self.assertEqual(analyze(data)["controls"][0]["excluded"], {"EV1": "pending", "EV2": "future"})

    def test_duplicate_kind_fails_closed(self):
        data = deepcopy(FIXTURE)
        data["controls"][0]["required_kinds"] = ["record", "record"]
        with self.assertRaisesRegex(ValueError, "cannot repeat"):
            analyze(data)

    def test_cli_fixture(self):
        result = subprocess.run([sys.executable, "main.py", "examples/demo.json"], check=True, capture_output=True, text=True)
        self.assertEqual(json.loads(result.stdout), analyze(FIXTURE))
