"""Exercise the public launcher with fake Harbor jobs, no Docker or credentials."""

import io
import json
import subprocess
import tempfile
import threading
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest.mock import patch

from harbor_fixture import fake_harbor

from tb3_medical import cli, storage
from tb3_medical.errors import MedicalError
from tb3_medical.experiments import tasks
from tb3_medical.runs import execute, runtime

MARKER = (
    "TB3_CODEX_PREFLIGHT_FAILED no fresh catalog reason=missing_cache probes=3 elapsed_ms=4045\n"
)


def rejected(argv, **kwargs):
    proc = fake_harbor(argv, **kwargs)
    log = Path(argv[-1]).parent / "job/trial/agent/codex.txt"
    log.parent.mkdir()
    log.write_text(MARKER)
    return proc


class LaunchTests(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()
        (self.root / "workbench.toml").write_text("version=1\n")
        storage.write_new(
            self.root / "groups/g/group.json",
            {
                "schema_version": 2,
                "kind": "group",
                "id": "g",
                "title": "Group",
                "experiment_ids": [],
            },
        )
        tasks.new(self.root, "g", "study", "Study")
        self.base = self.root / "groups/g/experiments/study"
        self.enterContext(patch.object(runtime, "directory", return_value=self.root))
        self.enterContext(patch.object(runtime, "selected", return_value=False))
        self.enterContext(patch.object(execute, "harbor_checksum", return_value="a" * 64))
        self.proc = self.enterContext(
            patch.object(execute.subprocess, "run", side_effect=fake_harbor)
        )
        self.args = ["study", "--model", "openai/test", "--effort", "high", "--diagnostic"]
        self.batch = [
            "batch",
            *self.args,
            "--id",
            "blind",
            "--case",
            "default",
            "--preflight-retries",
            "1",
        ]

    def invoke(self, *args, code=0):
        output = io.StringIO()
        err = io.StringIO()
        with redirect_stdout(output), redirect_stderr(err):
            self.assertEqual(
                cli.main(["--root", str(self.root), *args]),
                code,
                err.getvalue() + output.getvalue(),
            )
        return json.loads(output.getvalue()) if output.getvalue() else err.getvalue()

    def test_launcher_success_is_not_a_verdict(self):
        self.proc.side_effect = rejected
        result = self.invoke("run", *self.args, code=1)
        self.assertEqual(result["launcher_state"], "completed")
        self.assertEqual(result["observation_state"], "error")
        self.assertEqual(result["outcome"], "no_verdict")
        self.assertTrue(result["retryable_preflight"])
        raw = self.root / ".local/attempts" / result["attempt_id"] / "execution.json"
        self.assertEqual(storage.read(raw)["execution_state"], "completed")
        self.proc.side_effect = fake_harbor
        self.assertEqual(self.invoke("run", *self.args)["outcome"], "fail")

    def test_missing_partial_unbound_and_ambiguous_results_fail_closed(self):
        for mode in ("missing", "partial", "unbound", "ambiguous", "unknown"):

            def incomplete(argv, mode=mode, **kwargs):
                if mode == "missing":
                    return subprocess.CompletedProcess(argv, 0)
                proc = fake_harbor(argv, **kwargs)
                file = Path(argv[-1]).parent / "job/trial/result.json"
                row = storage.read(file)
                if mode == "partial":
                    row["finished_at"] = None
                elif mode == "unbound":
                    row["task_checksum"] = "b" * 64
                elif mode == "unknown":
                    row["verifier_result"] = None
                else:
                    storage.write_new(file.parent.parent / "second/result.json", row)
                storage.atomic_write(file, row)
                return proc

            with self.subTest(mode=mode):
                self.proc.side_effect = incomplete
                result = self.invoke("run", *self.args, code=1)
                self.assertEqual(result["execution_state"], "error")
                self.assertFalse(result["retryable_preflight"])

    def test_retry_only_verified_preflight_and_resume_without_duplicate(self):
        self.assertFalse(self.invoke(*self.batch)["executes"])
        self.assertFalse(self.proc.called)
        self.proc.side_effect = lambda *a, **kw: (
            rejected if self.proc.call_count == 1 else fake_harbor
        )(*a, **kw)
        result = self.invoke(*self.batch, "--execute")
        history = result["cases"][0]["attempts"]
        self.assertEqual(len({a["attempt_id"] for a in history}), 2)
        self.assertEqual(self.invoke(*self.batch, "--execute", "--resume"), result)
        self.assertIn("already exists", self.invoke(*self.batch, "--execute", code=1))
        (self.base / "task/instruction.md").write_text("changed")
        self.assertIn("original batch", self.invoke(*self.batch, "--execute", "--resume", code=1))
        self.assertEqual(self.proc.call_count, 2)

    def test_resume_after_interruption_never_relaunches_unknown_turn(self):
        self.proc.side_effect = KeyboardInterrupt
        with self.assertRaises(KeyboardInterrupt):
            self.invoke(*self.batch, "--execute")
        result = self.invoke(*self.batch, "--execute", "--resume", code=1)
        self.assertEqual(result["cases"][0]["status"], "unresolved")
        self.assertEqual(self.proc.call_count, 1)

    def test_missing_checkpoint_never_creates_another_attempt(self):
        self.invoke(*self.batch, "--execute")
        checkpoint = self.root / ".local/batches/blind/default.state.json"
        checkpoint.rename(checkpoint.with_suffix(".saved"))
        self.assertIn(
            "Missing batch checkpoint", self.invoke(*self.batch, "--execute", "--resume", code=1)
        )
        self.assertEqual(self.proc.call_count, 1)

    def test_single_run_admission_precedes_attempt_creation(self):
        with (
            patch.object(runtime, "selected", return_value=True),
            patch.object(runtime, "available", return_value=1),
        ):
            self.assertIn("Insufficient Colima space", self.invoke("run", *self.args, code=1))
        self.proc.assert_not_called()
        self.assertFalse((self.root / ".local/attempts").exists())

    def test_saved_answer_prevents_retry(self):
        def with_answer(argv, **kwargs):
            proc = rejected(argv, **kwargs)
            answer = Path(argv[-1]).parent / "job/trial/artifacts/app/answer/report.md"
            answer.parent.mkdir(parents=True)
            answer.write_text("partial answer")
            return proc

        self.proc.side_effect = with_answer
        result = self.invoke(*self.batch, "--execute", code=1)
        self.assertFalse(result["cases"][0]["attempts"][0]["retryable_preflight"])
        self.assertEqual(self.proc.call_count, 1)

    def test_tampered_receipt_cannot_be_accepted_on_resume(self):
        original = self.invoke(*self.batch, "--execute")
        identity = original["cases"][0]["attempts"][0]["attempt_id"]
        raw = self.root / ".local/attempts" / identity / "execution.json"
        raw.write_bytes(raw.read_bytes() + b" ")
        for _ in range(2):
            state = self.invoke(*self.batch, "--execute", "--resume", code=1)
            self.assertEqual(state["counts"]["unresolved"], 1)
        self.assertEqual(self.proc.call_count, 1)

    def test_turn_prevents_retry(self):
        def with_turn(argv, **kwargs):
            proc = rejected(argv, **kwargs)
            log = Path(argv[-1]).parent / "job/trial/agent/codex.txt"
            log.write_text(MARKER + '{"type":"turn.started"}\n')
            return proc

        self.proc.side_effect = with_turn
        result = self.invoke(*self.batch, "--execute", code=1)
        self.assertEqual(result["cases"][0]["status"], "blocked")
        self.assertEqual(self.proc.call_count, 1)

    def test_two_slots_and_independent_capture_after_exhaustion(self):
        path = self.base / "experiment.toml"
        exp = storage.read(path)
        task = exp.pop("task_path")
        exp["tasks"] = [{"id": k, "task_path": task} for k in ("a", "b", "c")]
        storage.atomic_write(path, exp)
        barrier = threading.Barrier(2, timeout=5)

        def mixed(argv, **kwargs):
            config = Path(argv[-1])
            attempt = storage.read(
                self.root / ".local/run-records/study/attempts" / (config.parent.name + ".json")
            )
            if attempt["case"] in ("a", "b") and self.proc.call_count <= 2:
                barrier.wait()
            return (rejected if attempt["case"] == "a" else fake_harbor)(argv, **kwargs)

        self.proc.side_effect = mixed
        args = [
            *self.batch[: self.batch.index("default")],
            "a",
            "--case",
            "b",
            "--case",
            "c",
            "--preflight-retries",
            "1",
            "--jobs",
            "2",
            "--execute",
        ]
        result = self.invoke(*args, code=1)
        self.assertEqual(
            [s["status"] for s in result["cases"]], ["blocked", "completed", "completed"]
        )
        self.assertEqual(self.invoke(*args, "--resume", code=1), result)
        self.assertEqual(self.proc.call_count, 4)


class RuntimeTests(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.enterContext(patch.object(runtime, "directory", return_value=self.root))
        self.query = self.enterContext(patch.object(runtime, "query", return_value=""))
        self.process = self.enterContext(patch.object(runtime.subprocess, "run"))

    def test_quiescence_and_stale_leases(self):
        (self.root / "lease-old").write_text("partial stale file")
        with runtime.lease("batch", "queue"):
            self.assertEqual(runtime.active(self.root)[0]["owner"], "queue")
            with self.assertRaises(MedicalError):
                runtime.stop()
        with runtime.exclusive(self.root / "shutdown"), self.assertRaises(MedicalError):
            with runtime.lease("run", "first"):
                self.fail("shutdown must exclude launch")
        self.query.return_value = "live-container"
        with self.assertRaises(MedicalError):
            runtime.stop()
        self.process.assert_not_called()
        self.query.return_value = ""
        runtime.stop()
        self.process.assert_called_once()

    def test_build_accounts_for_simultaneous_reservations(self):
        (self.root / "Dockerfile").write_text("FROM scratch\n")
        with (
            patch.object(runtime, "available", return_value=3 * runtime.MIB),
            patch.object(runtime.subprocess, "check_output", return_value="image-id\n") as build,
        ):
            with (
                runtime.lease("run", "other", reserve=2 * runtime.MIB),
                self.assertRaises(MedicalError),
            ):
                runtime.build(self.root, 1)
            build.assert_not_called()
            self.assertEqual(runtime.build(self.root, 1)["image"], "image-id")

    def test_doctor_degrades_without_daemon(self):
        self.query.side_effect = OSError
        report = runtime.doctor(self.root)
        self.assertIsNone(report["free_bytes"])
        self.assertFalse(report["base_matches"])
        self.assertEqual(report["catalog"], "not probed")
        self.process.assert_not_called()
