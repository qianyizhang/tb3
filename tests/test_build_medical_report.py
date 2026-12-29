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

    def test_flat_prices_keep_precision_and_tier_needs_threshold(self):
        rate = self.case["rates"]["demo"]
        rate.pop("threshold")
        rate["standard"]["cached"] = 0.075
        rate["long"] = rate["standard"]
        self.assertIn("threshold", self.build(success=False))
        rate.pop("long")
        self.assertIn("$0.075", self.build())

    def test_sections_dates_terms_and_raw_text(self):
        for exam, day in zip(self.case["exams"], ("2026-01-01", "2026-01-08"), strict=True):
            exam["date"] = day
        self.case["findings"][0]["section"] = "Upper field"
        self.case["takeaway"] = "A [marker|spot] appears."
        self.case["exams"][0]["original"]["text"] = "[marker|spot]"
        self.assertIn("spot", self.build(success=False))
        self.case["glossary"] = {"spot": {"term": "Marker", "definition": "A test object."}}
        page = self.build()
        for text in (
            'href="#section-1"',
            "+7d",
            'href="#term-0"',
            "<pre>[marker|spot]</pre>",
            'href="#series"',
        ):
            self.assertIn(text, page)

    def test_non_square_markers_and_lazy_slices(self):
        import struct
        import zlib

        def chunk(tag, content):
            return (
                struct.pack(">I", len(content))
                + tag
                + content
                + struct.pack(">I", zlib.crc32(tag + content))
            )

        def png(width):
            return (
                b"\x89PNG\r\n\x1a\n"
                + chunk(b"IHDR", struct.pack(">IIBBBBB", width, 100, 8, 0, 0, 0, 0))
                + chunk(b"IDAT", zlib.compress(bytes((width + 1) * 100)))
                + chunk(b"IEND", b"")
            )

        (self.root / "view.png").write_bytes(png(200))
        (self.root / "next.png").write_bytes(png(220))
        cell = next(iter(self.case["findings"][0]["exams"].values()))
        cell["metric"] = "13 mm"
        cell["view"] = {
            "file": "view.png",
            "source": "Test",
            "alt": "Test",
            "marks": [
                {"kind": "arrow", "at": [50, 50], "legend": "region"},
                {"kind": "box", "at": [70, 45], "radius": 6, "legend": "second", "color": "cyan"},
                {"kind": "circle", "at": [20, 35], "radius": 7, "legend": "third"},
            ],
            "slices": [{"offset": 1, "source": "</script>", "file": "next.png"}],
        }
        self.assertIn("dimensions", self.build(success=False))
        (self.root / "next.png").write_bytes(png(200))
        page = self.build()
        for text in (
            'viewBox="0 0 200 100"',
            'cx="40.0"',
            'width="12.0"',
            "13 mm",
            r"\u003c/script>",
            "Cyan box",
        ):
            self.assertIn(text, page)
        self.assertNotIn('preserveAspectRatio="none"', page)
