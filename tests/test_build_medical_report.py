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
        cell["view"]["locator"] = {
            "file": "view.png",
            "box": [90, 5, 15, 15],
            "source": "z 17",
            "alt": "Whole",
        }
        self.assertIn("locator box", self.build(success=False))
        cell["view"]["locator"]["box"] = [10, 20, 30, 40]
        page = self.build()
        for text in (
            'viewBox="0 0 200 100"',
            'cx="40.0"',
            'width="12.0"',
            "13 mm",
            r"\u003c/script>",
            "Cyan box",
            '"box":[20.0,20.0,60.0,40.0]',
            'data-locator="1"',
        ):
            self.assertIn(text, page)
        self.assertNotIn('preserveAspectRatio="none"', page)

    def audit(self, path):
        result = subprocess.run(
            [sys.executable, str(SKILL / "scripts/audit.py"), str(path), "--series", "--strict"],
            cwd=self.root,
            capture_output=True,
            text=True,
            check=False,
        )
        return result.returncode, json.loads(result.stdout)

    def test_audits_the_rendered_report_and_ignores_inert_json(self):
        page = self.build()
        code, report = self.audit(self.target)
        self.assertEqual(code, 0, report)
        self.assertEqual(report["structured_readings"], 3)
        data = "data:image/png;base64," + "A" * 300
        broken = self.root / "custom.html"
        broken.write_text(
            f'<h1>Study</h1><a href="#absent">Missing</a><article id="site"></article><details id="original-a"><summary>A</summary><pre>private</pre></details><dialog><img alt=""></dialog><script type="application/json">"{data}"</script>'
        )
        code, report = self.audit(broken)
        self.assertEqual(code, 1)
        self.assertEqual(report["issues"], ["Unresolved local fragment"])
        self.assertIn("comparison before first panel", report["review"])
        self.assertIn("structured original readings", report["review"])
        self.assertEqual(report["directly_linked"], 0)
        broken.write_text(
            page.replace("</body>", f'<script>const frames=["{data}"]</script></body>')
        )
        self.assertIn("Image bytes inside executable JavaScript", self.audit(broken)[1]["issues"])

    def test_point_check_needs_explicit_paired_classification_and_sampling_rule(self):
        a, b = self.case["findings"][0]["exams"].values()
        a["location"] = {"solo": "point"}
        self.assertIn("reader roles", self.build(success=False))
        a["location"]["series"] = "range"
        b["location"] = {"solo": "point", "series": "point"}
        self.case.pop("point_rule", None)
        self.assertIn("point rule", self.build(success=False))
        self.case["point_rule"] = "Both points and ranges accepted. Only explicit points counted."
        page = self.build()
        self.assertIn("Solo 2/2", page)
        self.assertIn("Series 1/2", page)
        self.assertIn("Slice range (1)", page)

    def test_omitted_site_date_and_attempt_binding(self):
        a, b = self.case["findings"][0]["exams"].values()
        a["location"] = {"solo": "description", "series": "disputed"}
        b.pop("location", None)
        self.case["point_rule"] = "One selected marker."
        self.case["series"]["run_id"] = "unknown"
        self.assertIn("unknown", self.build(success=False))
        self.case["series"]["run_id"] = "demo-3"
        page = self.build()
        self.assertIn("Series 0/1", page)
        self.assertIn("Outside sample", page)
        self.assertIn("27,000 tokens", page)
        self.assertIn('href="#read-1"', page)

    def test_intermediate_measurement_does_not_change_final_point_count(self):
        cell = next(iter(self.case["findings"][0]["exams"].values()))
        cell["location"] = {"solo": "point", "series": "group"}
        self.case["point_rule"] = "One selected observation. Ranges were also allowed."
        cell["trace"] = {"series": {"stage": "measured", "note": "Measured a nearby marker."}}
        self.assertIn("source locator", self.build(success=False))
        cell["trace"]["series"]["source"] = "Synthetic step 3"
        page = self.build()
        self.assertIn("Series 0/1", page)
        self.assertIn("Series · Measured", page)
        self.assertIn("Regional or grouped description", page)
        self.assertIn("Synthetic step 3", page)

    def test_audit_locates_broken_attribute_without_disclosing_label(self):
        self.target.write_text(
            '<h1>Example</h1>\n<img alt="Private phrase <a class="term">word</a>" src="data:image/png;base64,AAAA">\n<h4>Reading</h4>'
        )
        code, result = self.audit(self.target)
        self.assertEqual(code, 1)
        self.assertEqual(
            result["example_lines"]["Link markup inside image or accessible label"], [2]
        )
        self.assertEqual(result["example_lines"]["Skipped heading level"], [3])
        self.assertNotIn("Private phrase", json.dumps(result))

    def test_worked_series_has_separate_trace_and_usable_links(self):
        self.case = json.loads((SKILL / "assets/series.json").read_text())
        page = self.build()
        self.assertIn("Solo 3/3", page)
        self.assertIn("Series 2/3", page)
        self.assertIn("Simulated measurement log", page)
        code, result = self.audit(self.target)
        self.assertEqual(code, 0, result)
        self.assertEqual(result["reading_cards"], 4)

    def test_baseline_compares_distinct_images_including_lazy_data(self):
        original = self.root / "before.html"
        original.write_text(
            '<div id="keep"></div><img alt="one" src="data:image/png;base64,YQ==">' * 2
            + '<script type="application/json">"data:image/png;base64,Yg=="</script>'
        )
        self.target.write_text('<img alt="one" src="data:image/png;base64,YQ==">')
        command = [
            sys.executable,
            str(SKILL / "scripts/audit.py"),
            str(self.target),
            "--baseline",
            str(original),
        ]
        result = json.loads(subprocess.check_output(command, cwd=self.root))
        self.assertEqual(result["removed_ids"], 1)
        self.assertEqual(result["baseline_images"], 2)
        self.assertEqual(result["missing_images"], 1)
