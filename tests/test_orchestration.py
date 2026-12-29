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


DROP = '{"type":"turn.started"}\n{"type":"item.completed","item":{"type":"error","message":"Falling back from WebSockets to HTTPS transport. stream disconnected before completion"}}\n'
STOPPED = "TB3_CODEX_TRANSPORT_DEGRADED answer=absent\n"


def degraded(argv, **kwargs):
    proc = rejected(argv, **kwargs)
    log = Path(argv[-1]).parent / "job/trial/agent/codex.txt"
    log.write_text(DROP + STOPPED)
    return proc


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

    def test_transport_replacement_uses_fresh_attempt_and_independent_budgets(self):
        self.assertEqual(self.invoke(*self.batch)["transport_retries"], 2)
        sequence = iter([degraded, rejected, degraded, fake_harbor])
        self.proc.side_effect = lambda *a, **kw: next(sequence)(*a, **kw)
        result = self.invoke(*self.batch, "--execute")
        history = result["cases"][0]["attempts"]
        self.assertEqual(len({a["attempt_id"] for a in history}), 4)
        self.assertEqual(history[0]["failure_reason"], "transport_degraded")
        self.assertEqual(history[0]["outcome"], "no_verdict")
        self.assertTrue(history[0]["retryable_transport"])
        self.assertTrue(history[1]["retryable_preflight"])
        self.assertEqual(history[-1]["outcome"], "fail")
        self.assertEqual(self.invoke(*self.batch, "--execute", "--resume"), result)
        self.assertEqual(self.proc.call_count, 4)

    def test_transport_budget_is_bounded_and_does_not_reset_on_resume(self):
        self.proc.side_effect = degraded
        args = [*self.batch, "--execute"]
        result = self.invoke(*args, code=1)
        self.assertEqual(result["counts"]["blocked"], 1)
        self.assertEqual(self.invoke(*args, "--resume", code=1), result)
        self.assertEqual(self.proc.call_count, 3)
        self.assertIn(
            "original batch", self.invoke(*args, "--resume", "--transport-retries", "1", code=1)
        )
        self.assertEqual(self.proc.call_count, 3)

    def test_stopped_run_without_budget_and_legacy_plan(self):
        self.proc.side_effect = degraded
        args = [*self.batch, "--execute", "--transport-retries", "0"]
        result = self.invoke(*args, code=1)
        self.assertEqual(result["counts"]["blocked"], 1)
        plan = self.root / ".local/batches/blind/plan.json"
        saved = storage.read(plan)
        del saved["transport_retries"]
        storage.atomic_write(plan, saved)
        self.assertEqual(self.invoke(*self.batch, "--execute", "--resume", code=1), result)
        self.assertEqual(self.proc.call_count, 1)

    def test_transport_proof_required_and_protected_output_prevents_retry(self):
        for mode in (
            "unmarked",
            "completed",
            "protected",
            "artifact",
            "timeout",
            "passed",
            "partial",
            "mismatch",
        ):

            def scenario(argv, mode=mode, **kwargs):
                proc = degraded(argv, **kwargs)
                trial = Path(argv[-1]).parent / "job/trial"
                log = trial / "agent/codex.txt"
                if mode == "unmarked":
                    log.write_text(DROP)
                elif mode == "completed":
                    log.write_text(DROP + '{"type":"turn.completed"}\n' + STOPPED)
                elif mode == "protected":
                    log.write_text(DROP + STOPPED.replace("absent", "present"))
                elif mode == "artifact":
                    answer = trial / "artifacts/app/answer/report.md"
                    answer.parent.mkdir(parents=True)
                    answer.write_text("submitted")
                else:
                    p = trial / "result.json"
                    row = storage.read(p)
                    if mode == "timeout":
                        row["exception_info"] = {"exception_type": "AgentTimeoutError"}
                    elif mode == "passed":
                        row["verifier_result"]["rewards"]["reward"] = 1
                    elif mode == "partial":
                        row["finished_at"] = None
                    else:
                        row["task_checksum"] = "b" * 64
                    storage.atomic_write(p, row)
                return proc

            with self.subTest(mode=mode):
                self.proc.side_effect = scenario
                args = ["batch", *self.args, "--case", "default", "--id", mode, "--execute"]
                result = self.invoke(*args, code=0 if mode in ("completed", "unmarked") else 1)
                history = result["cases"][0]["attempts"]
                self.assertEqual(len(history), 1)
                self.assertFalse(history[0].get("retryable_transport"))

    def test_log_changed_before_replacement_blocks_dispatch(self):
        self.proc.side_effect = degraded
        real = execute.launch_result

        def change(folder, receipt, rows):
            result = real(folder, receipt, rows)
            (folder / "job/trial/agent/codex.txt").write_text("changed")
            return result

        with patch.object(execute, "launch_result", side_effect=change):
            result = self.invoke(*self.batch, "--execute", code=1)
        self.assertEqual(result["counts"]["unresolved"], 1)
        self.assertEqual(self.proc.call_count, 1)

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
