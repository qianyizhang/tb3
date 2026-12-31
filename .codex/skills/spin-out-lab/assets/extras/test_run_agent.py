"""Offline checks for the optional launcher. No CLI, Docker or model required."""

import io
import json
import os
import subprocess
import sys
import tempfile
import tomllib
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch

from extras import run_agent, stage_med


class AgentTests(unittest.TestCase):
    def setUp(self):
        base = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()
        self.root = base / "lab"
        self.root.mkdir()
        self.bins = base / "tb3/.venv/bin"
        self.enterContext(patch.object(run_agent, "ROOT", self.root))
        self.enterContext(patch.dict(os.environ, {}, clear=True))
        self.enterContext(redirect_stdout(io.StringIO()))

    def invoke(self, *args):
        with patch.object(sys, "argv", ["launcher", *args]):
            return run_agent.main()

    def test_absent_tb3_previews_then_uses_native_harbor(self):
        with patch("subprocess.run") as launch:
            self.assertEqual(self.invoke(), 0)
            launch.assert_not_called()
            launch.return_value.returncode = 7
            self.assertEqual(self.invoke("--execute", "--model", "openai/example"), 7)
            launch.assert_called_once()
            command = launch.call_args.args[0]
            self.assertEqual(command[0], "uvx")
            self.assertIn(f"tasks/{stage_med.TASK}", command)
            self.assertIn("openai/example", command)
            self.assertIn("reasoning_effort=medium", command)
            self.assertEqual(command[command.index("--max-retries") + 1], "0")

    def test_incomplete_install_requires_explicit_fallback(self):
        self.bins.mkdir(parents=True)
        (self.bins / "med").touch(mode=0o755)
        with self.assertRaisesRegex(ValueError, "harbor"):
            run_agent.select_backend("auto")
        self.assertIsNone(run_agent.select_backend("harbor"))

    def test_tb3_failure_keeps_receipt_removes_login_and_never_relaunches(self):
        self.bins.mkdir(parents=True)
        for name in ("med", "harbor"):
            (self.bins / name).touch(mode=0o755)
        login = self.root / "login"
        login.write_text("test login")
        login.chmod(0o600)
        os.environ["CODEX_AUTH_JSON_PATH"] = str(login)
        image = "sha256:" + "a" * 64
        attempts = []

        def fake_med(command, **kwargs):
            self.assertEqual(command[0], str(self.bins / "med"))
            root = Path(command[2])
            task = (
                root
                / "groups"
                / stage_med.GROUP
                / "experiments"
                / stage_med.TASK
                / "task"
            )
            if command[3] == "new":
                (task / "environment").mkdir(parents=True)
                (task / "environment/Dockerfile").write_text("FROM solver\n")
                return subprocess.CompletedProcess(command, 0)
            self.assertEqual(command[3], "run")
            self.assertEqual(kwargs["env"]["DOCKER_CONTEXT"], "colima")
            self.assertIn("--diagnostic", command)
            self.assertEqual(command[4], stage_med.TASK)
            self.assertIn(
                stage_med.SOLVER_SETUP, (task / "environment/Dockerfile").read_text()
            )
            self.assertEqual(
                tomllib.loads((task / "task.toml").read_text())["environment"][
                    "docker_image"
                ],
                image,
            )
            profile = Path(command[command.index("--agent-env-file") + 1])
            auth = Path(json.loads(profile.read_text())["CODEX_AUTH_JSON_PATH"])
            self.assertNotEqual(auth, login)
            self.assertEqual(auth.read_text(), login.read_text())
            self.assertEqual(auth.stat().st_mode & 0o777, 0o644)
            self.assertEqual(auth.parent.stat().st_mode & 0o777, 0o700)
            attempts.append(auth)
            kwargs["stdout"].write('{"outcome":"no_verdict"}')
            return subprocess.CompletedProcess(command, 1)

        with (
            patch("subprocess.check_output", return_value=json.dumps({"image": image})),
            patch("subprocess.run", side_effect=fake_med),
        ):
            self.assertEqual(self.invoke("--execute"), 1)
        self.assertEqual(len(attempts), 1)
        self.assertFalse(attempts[0].parent.exists())
        self.assertEqual(login.stat().st_mode & 0o777, 0o600)
        (receipt,) = self.root.glob(".local/agent/*/result.json")
        self.assertEqual(json.loads(receipt.read_text())["outcome"], "no_verdict")
