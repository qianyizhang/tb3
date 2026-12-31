"""Smoke-test the optional launcher as shipped in an independent lab."""

import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SKILL = Path(__file__).resolve().parents[1] / ".codex/skills/spin-out-lab"


class LabScaffoldTest(unittest.TestCase):
    def test_copied_launcher_without_parent_or_docker(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            lab = Path(directory) / "lab"
            extras = lab / "extras"
            shutil.copytree(SKILL / "assets/extras", extras)
            task = lab / "tasks/visit-links"
            (task / "environment").mkdir(parents=True)
            (task / "environment/visits.json").write_text("[]")
            (task / "task.toml").write_text('[environment]\nnetwork_mode = "public"\n')

            def invoke(*args: str) -> str:
                result = subprocess.run(
                    [sys.executable, *args], cwd=lab, env={}, capture_output=True, text=True
                )
                self.assertEqual(result.returncode, 0, result.stderr)
                return result.stdout

            preview = invoke("-m", "extras.run_agent")
            self.assertIn("harbor run -e docker -p tasks/visit-links -a codex", preview)
            self.assertFalse((lab / ".local").exists())
            invoke("extras/stage_med.py", "export")
            group = lab / "export/groups/longitudinal"
            self.assertEqual(json.loads((group / "group.json").read_text())["id"], group.name)
            snapshot = group / "experiments/visit-links/task"
            self.assertEqual(
                (snapshot / "task.toml").read_bytes(), (task / "task.toml").read_bytes()
            )
            invoke("-m", "unittest", "extras.test_run_agent")
