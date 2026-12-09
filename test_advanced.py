import json
import subprocess
import sys
import unittest
from copy import deepcopy
from pathlib import Path
from main import analyze
DATA = json.loads((Path(__file__).parent / 'examples' / 'extended.json').read_text())

class Advanced(unittest.TestCase):
    def test_revisions_and_conflicting_sources(self):
        x=analyze(DATA)
        self.assertEqual([r["status"] for r in x["requirements"]],["conflict","covered"])
        self.assertEqual(x["ignored"],[{"id":"R1","reason":"inactive_requirement_revision"}])
    def test_expiry_and_source_quorum(self):
        d=deepcopy(DATA)
        d["evidence"][2]["outcome"]="satisfied"
        self.assertEqual(analyze(d)["covered_count"],2)
        d["evidence"][2]["source"]="audit"
        self.assertEqual(analyze(d)["requirements"][0]["status"],"gap")
    def test_expired_latest_does_not_resurrect_previous(self):
        d=deepcopy(DATA)
        d["evidence"][4]["source"]="design"
        d["evidence"][4]["expires_at"]="2026-09-30T00:00:00Z"
        c=analyze(d)["requirements"][1]["criteria"][0]
        self.assertEqual(c["excluded"],{"R4":"superseded","R5":"expired"})
    def test_rejects_overlapping_revisions(self):
        d=deepcopy(DATA); d["requirements"][0]["retired_at"]="2026-10-01T00:00:00Z"
        with self.assertRaisesRegex(ValueError,"overlapping"):
            analyze(d)
    def test_advanced_cli(self):
        p=subprocess.run([sys.executable,"main.py","examples/extended.json"],check=True,capture_output=True,text=True)
        self.assertEqual(json.loads(p.stdout),analyze(DATA))
