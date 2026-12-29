"""Exercise the portable report builder as an installed user would."""

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SKILL = Path(__file__).resolve().parents[1] / "skills/build-medical-report"


class ReportBuilderTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.source = self.root / "case.json"
        self.target = self.root / "report.html"
        self.case = json.loads((SKILL / "assets/example.json").read_text())

    def build(self, *, success=True):
        self.source.write_text(json.dumps(self.case))
        result = subprocess.run(
            [sys.executable, str(SKILL / "scripts/build.py"), self.source, self.target],
            cwd=self.root,
            capture_output=True,
            text=True,
            check=False,
        )
        if not success:
            self.assertNotEqual(result.returncode, 0)
            return result.stderr
        self.assertEqual(result.returncode, 0, result.stderr)
        return self.target.read_text()

    def test_overlap_idle_gap_and_immutable_output(self):
        page = self.build()
        self.assertIn("8m 00s</b> active", page)
        self.assertIn("10m 00s</b> summed", page)
        self.assertIn("$0.13</b> API", page)
        self.case["title"] = "Changed"
        self.build(success=False)
        self.assertEqual(self.target.read_text(), page)

    def test_tier_per_call_and_disjoint_buckets(self):
        run = self.case["runs"][0]
        self.case["runs"] = [run]
        self.case["rates"]["demo"]["long"] = {"input": 4, "cached": 1, "write": 5, "output": 15}
        run["calls"] = [
            {"input": 70000, "cached": 20000, "write": 10000, "output": 1000},
            {"input": 71000, "cached": 20000, "write": 10000, "output": 1000},
        ]
        # First call is at threshold ($0.185), second above ($0.369).
        page = self.build()
        self.assertIn("$0.55</b> API", page)
        self.assertIn("203,000 tokens", page)

    def test_incomplete_usage_and_unpriced_model(self):
        self.case["runs"][0].pop("calls")
        self.case["runs"][1]["model"] = "unknown"
        page = self.build()
        self.assertIn("2/3 runs", page)
        self.assertIn("1/3 priced", page)
        self.assertIn("Unpriced", page)

    def test_single_exam_escapes_text_without_joint_claim(self):
        first = self.case["exams"][0]
        first["original"]["text"] = "<script>alert(1)</script>"
        self.case["exams"] = [first]
        self.case.pop("series")
        self.case.pop("runs")
        finding = self.case["findings"][0]
        finding.pop("series")
        finding["exams"] = {first["label"]: finding["exams"][first["label"]]}
        page = self.build()
        self.assertIn("&lt;script&gt;", page)
        self.assertNotIn("<th>Series</th>", page)
        self.assertNotIn("$0.00", page)

    def test_refuses_outside_image_missing_exam_and_duplicate_id(self):
        cells = self.case["findings"][0]["exams"]
        key = self.case["exams"][0]["label"]
        cells[key]["view"] = {"file": "../outside.png"}
        self.assertIn("private input directory", self.build(success=False))
        cell = cells.pop(key)
        self.assertIn("per exam", self.build(success=False))
        cell.pop("view")
        cells[key] = cell
        self.case["runs"].append(self.case["runs"][0])
        self.assertIn("distinct ID", self.build(success=False))
        self.assertFalse(self.target.exists())
