"""Exercise the solver entry point with a local stand-in, no model or Docker."""

import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from tb3_medical.experiments import codex_preflight

CLIENT = """#!/usr/bin/env python3
import json, os, sys
from pathlib import Path
mode = os.environ["MODE"]
args = sys.argv[1:]
if args == ["--version"]:
    print("codex-cli 0.155.1" if mode == "old" else "codex-cli 0.180.0")
elif args == ["login", "status"]:
    print("API key" if mode == "key" else "ChatGPT", "SECRET", file=sys.stderr)
    sys.exit(int(mode == "unauthenticated"))
elif args == ["debug", "models"]:
    print("SECRET")
    count = Path("count")
    n = int(count.read_text())+1 if count.exists() else 1
    count.write_text(str(n))
    if mode == "revoked":
        print("401 Unauthorized SECRET",file=sys.stderr)
        sys.exit(0)
    if mode != "fallback" and (mode != "transient" or n>1):
        data = {"client_version": "0.180.0", "fetched_at": "2026-12-29T00:00:00Z",
                "models": [{"slug": "target", "visibility": "list"},
                           {"slug": "hidden", "visibility": "hide"}]}
        Path("models_cache.json").write_text("SECRET" if mode == "bad" else json.dumps(data))
else:
    Path(__file__).with_name("forwarded").write_text(json.dumps(args))
    if mode in ("stall", "finish", "reconnect", "done", "progress", "failed-command", "repeat"):
        import time
        def emit(**data):
            print(json.dumps(data), flush=True)
        emit(type="turn.started")
        emit(type="error", message="Reconnecting... 2/5 (websocket closed by server)")
        message = "Falling back from WebSockets to HTTPS transport. stream disconnected before completion"
        emit(type="item.completed", item={"type":"agent_message","message":message})
        if mode != "reconnect":
            emit(type="item.completed", item={"type":"error", "severity":"warning","message":message})
        if mode in ("progress","failed-command","repeat"):
            for _ in range(12 if mode=="repeat" else 1):
                emit(type="item.completed",item={"type":"command_execution","status":"completed","exit_code":int(mode=="failed-command")})
                time.sleep(.04)
            time.sleep(.3)
        if mode == "stall":
            time.sleep(30)
        if mode in ("finish","reconnect"):
            time.sleep(.8)
        emit(type="turn.completed")
        time.sleep(.6)
"""


class CodexPreflightTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.home = Path(temp.name)
        self.wrapper = self.home / "codex"
        shutil.copyfile(codex_preflight.__file__, self.wrapper)
        client = self.home / "codex-original"
        client.write_text(CLIENT)
        client.chmod(0o700)
        self.forwarded = self.home / "forwarded"

    def invoke(self, *args, mode="normal"):
        return subprocess.run(
            [sys.executable, self.wrapper, *args],
            cwd=self.home,
            env={
                "PATH": str(Path(sys.executable).parent) + os.pathsep + os.environ["PATH"],
                "CODEX_HOME": str(self.home),
                "MODE": mode,
            },
            capture_output=True,
            text=True,
            timeout=10,
        )

    def test_json_stream_stops_silent_client_and_preserves_original_events(self):
        result = self.invoke("exec", "--json", "--model", "target", mode="stall")
        self.assertEqual(result.returncode, 75, result.stderr)
        self.assertIn('"type": "turn.started"', result.stdout)
        self.assertIn("Falling back from WebSockets to HTTPS transport.", result.stdout)
        log = self.home / "codex.txt"
        log.write_text(result.stdout)
        self.assertEqual(codex_preflight.transport_stop(log), "absent")

    def test_reconnect_quoted_warning_and_completed_turn_do_not_trigger(self):
        for mode in ("reconnect", "done"):
            with self.subTest(mode=mode):
                result = self.invoke("exec", "--json", "--model", "target", mode=mode)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertIn("turn.completed", result.stdout)
                self.assertNotIn(codex_preflight.STOP, result.stdout)
                (self.home / "models_cache.json").unlink()

    def test_successful_progress_extends_idle_wait_but_never_the_absolute_limit(self):
        script = """from pathlib import Path
import runpy, sys
client=Path(sys.argv[1])
watch=runpy.run_path(str(client.with_name("codex")))["watch"]
raise SystemExit(watch(client, ["exec","--json"], client.parent/"answer",
                       float(sys.argv[2]), initial_wait=.15, progress_wait=1))
"""
        for mode, cap, code in (
            ("progress", 2, 0),
            ("failed-command", 2, 75),
            ("repeat", 0.25, 75),
        ):
            with self.subTest(mode=mode):
                result = subprocess.run(
                    [sys.executable, "-c", script, self.home / "codex-original", str(cap)],
                    env={**os.environ, "MODE": mode},
                    capture_output=True,
                    timeout=5,
                )
                self.assertEqual(result.returncode, code, result.stderr)
                log = self.home / "codex.txt"
                log.write_bytes(result.stdout)
                self.assertEqual(codex_preflight.transport_stop(log), "absent" if code else None)
                if code == 0:
                    self.assertIn(b"turn.completed", result.stdout)

    def test_answer_gets_bounded_grace_even_on_silent_stream(self):
        folder = self.home / "answer"
        folder.mkdir()
        (folder / "report.md").write_text("partial answer")
        script = """from pathlib import Path
import runpy, sys
client = Path(sys.argv[1])
watch = runpy.run_path(str(client.with_name("codex")))["watch"]
raise SystemExit(watch(client, ['exec', '--json'], Path(sys.argv[2]), float(sys.argv[3])))
"""
        for mode, grace, code in (("stall", 0.1, 75), ("finish", 3, 0)):
            result = subprocess.run(
                [sys.executable, "-c", script, self.home / "codex-original", folder, str(grace)],
                env={**os.environ, "MODE": mode},
                capture_output=True,
                text=True,
                timeout=6,
            )
            self.assertEqual(result.returncode, code, result.stderr)
            if code:
                self.assertIn("answer=present", result.stdout)
            else:
                self.assertIn("turn.completed", result.stdout)
                self.assertNotIn(codex_preflight.STOP, result.stdout)

    def test_harbor_command_preserved(self):
        args = [
            "exec",
            "--model",
            "target",
            "--json",
            "-c",
            'model_reasoning_effort="high"',
            "--",
            "read images --model other",
        ]
        result = self.invoke(*args)
        self.assertEqual((result.returncode, result.stdout, result.stderr), (0, "", ""))
        self.assertEqual(json.loads(self.forwarded.read_text()), args)

    def test_transient_catalog_recovers_in_one_home(self):
        result = self.invoke("exec", "--model", "target", mode="transient")
        self.assertEqual(result.returncode, 0)
        self.assertEqual((self.home / "count").read_text(), "2")
        self.assertEqual(json.loads(self.forwarded.read_text()), ["exec", "--model", "target"])

    def test_catalog_rejection_is_not_retried(self):
        result = self.invoke("exec", "--model", "target", mode="revoked")
        self.assertEqual(result.returncode, 1)
        self.assertEqual((self.home / "count").read_text(), "1")
        self.assertNotIn("SECRET", result.stderr)
        self.assertIn("authentication rejected", result.stderr)
        self.assertFalse(self.forwarded.exists())

    def test_proxy_readiness_and_permanent_failures(self):
        from unittest.mock import patch

        with (
            patch.dict(os.environ, {"https_proxy": "http://transport:3128"}),
            patch.object(
                codex_preflight.socket, "create_connection", side_effect=OSError("SECRET")
            ) as connect,
        ):
            self.assertFalse(codex_preflight.transport_ready())
            connect.assert_called_once_with(("transport", 3128), timeout=2)
        result = self.invoke("exec", "--model", "hidden")
        self.assertEqual(result.returncode, 1)
        self.assertEqual((self.home / "count").read_text(), "1")
        self.assertFalse(self.forwarded.exists())

    def test_catalog_only_and_stale_cache(self):
        result = self.invoke("preflight", "--model", "openai/target")
        self.assertEqual(result.returncode, 0)
        self.assertIn("fresh ChatGPT catalog", result.stdout)
        stale = self.invoke("exec", "--model", "target")
        self.assertEqual(stale.returncode, 1)
        self.assertIn("existing model cache", stale.stderr)
        self.assertFalse(self.forwarded.exists())

    def test_preflight_rejects_without_forwarding_or_leaking(self):
        for mode, slug in (
            ("old", "target"),
            ("unauthenticated", "target"),
            ("fallback", "target"),
            ("bad", "target"),
            ("normal", "hidden"),
            ("normal", "another"),
            ("normal", ""),
        ):
            with self.subTest(mode=mode, slug=slug):
                (self.home / "models_cache.json").unlink(missing_ok=True)
                args = ["--model", slug] if slug else []
                result = self.invoke("exec", *args, "--", "--model", "target", mode=mode)
                self.assertEqual(result.returncode, 1)
                self.assertTrue(result.stderr.startswith("TB3_CODEX_PREFLIGHT_FAILED "))
                if mode == "fallback":
                    self.assertIn("reason=missing_cache probes=3 elapsed_ms=", result.stderr)
                self.assertNotIn("SECRET", result.stdout + result.stderr)
                self.assertFalse(self.forwarded.exists())

    def test_api_key_does_not_claim_chatgpt_visibility(self):
        result = self.invoke("preflight", "--model", "custom", mode="key")
        self.assertEqual(result.returncode, 0)
        self.assertIn("catalog unchecked", result.stdout)
        self.assertFalse((self.home / "models_cache.json").exists())
        self.assertFalse(self.forwarded.exists())

    def test_version_does_not_require_login(self):
        result = self.invoke("--version", mode="unauthenticated")
        self.assertEqual(result.stdout.strip(), "codex-cli 0.180.0")
