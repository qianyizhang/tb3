"""The manual study skill checks paired packages offline without dispatch."""

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import yaml

SKILL = Path(__file__).resolve().parents[1] / ".codex/skills/run-series-study"


class SeriesInputsTest(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        self.tasks = [self.root / name for name in ("joint", "oak", "elm")]
        self.data = [t / "environment/data" for t in self.tasks]
        for i, folder in enumerate(self.data):
            folder.mkdir(parents=True)
            (self.tasks[i] / "instruction.md").write_text("solo" if i else "joint")
        self.rows = []
        for index, name in enumerate(("A.nii.gz", "B.nii.gz"), 1):
            # The pairing check compares opaque bytes. Image QC is separate.
            content = bytes([index])
            (self.data[0] / name).write_bytes(content)
            (self.data[index] / "scan.nii.gz").write_bytes(content)
            self.rows.append(
                {
                    "file": name,
                    "study_date": f"2025-01-0{index}",
                    "manufacturer": "test",
                    "device": "test",
                    "reconstruction_kernel": "test",
                    "shape_xyz": [8, 8, 4],
                    "spacing_mm_xyz": [1, 1, 2],
                }
            )

    def inspect_packages(self, *solo):
        (self.data[0] / "studies.json").write_text(json.dumps(self.rows))
        return subprocess.run(
            [
                sys.executable,
                SKILL / "scripts/check_inputs.py",
                "--joint",
                self.tasks[0],
                "--solo",
                *(solo or self.tasks[1:]),
            ],
            cwd=self.root,
            text=True,
            capture_output=True,
            timeout=10,
        )

    def reject(self, *solo):
        result = self.inspect_packages(*solo)
        self.assertEqual(result.returncode, 1)
        self.assertFalse(result.stdout)
        self.assertNotIn("Traceback", result.stderr)

    def test_manual_invocation_and_one_joint_read(self):
        ui = yaml.safe_load((SKILL / "agents/openai.yaml").read_text())
        self.assertIs(ui["policy"]["allow_implicit_invocation"], False)
        result = self.inspect_packages()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout)["medical_reads"], 3)

    def test_mismatched_or_repeated_exams(self):
        self.reject(self.tasks[1])
        self.reject(self.tasks[2], self.tasks[1])
        (self.data[0] / "B.nii.gz").write_bytes(b"\x01")
        (self.data[2] / "scan.nii.gz").write_bytes(b"\x01")
        self.reject()

    def test_metadata_and_order(self):
        for patch in (
            {"study_date": "2025-01-01"},
            {"study_date": "2024-12-31"},
            {"file": "../B.nii.gz"},
            {"report": "withheld"},
            {"spacing_mm_xyz": [1, 0, 1]},
        ):
            with self.subTest(patch=patch):
                original = self.rows[1]
                self.rows[1] = original | patch
                self.reject()
                self.rows[1] = original

    def test_hidden_material_and_different_prompts(self):
        for folder in self.data:
            with self.subTest(folder=folder):
                hidden = folder / ".report"
                hidden.write_text("private")
                self.reject()
                hidden.rename(self.root / f"extra-{folder.parents[1].name}")
        (self.tasks[2] / "instruction.md").write_text("different")
        self.reject()

    def test_symlink_to_other_input(self):
        scan = self.data[1] / "scan.nii.gz"
        source = scan.rename(self.root / "private")
        scan.symlink_to(source)
        self.reject()
