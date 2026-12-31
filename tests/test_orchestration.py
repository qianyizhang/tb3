"""Exercise the public launcher with fake Harbor jobs, no Docker or credentials."""

import io
import json
import subprocess
import sys
import tempfile
import threading
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest.mock import patch

from harbor_fixture import fake_harbor

from tb3_medical import cli, core, storage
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
    artifacts = log.parents[1] / "artifacts"
    (artifacts / "app/answer").mkdir(parents=True)
    (artifacts / "manifest.json").write_text(
        json.dumps(
            [
                {
                    "source": "/logs/artifacts",
                    "destination": "artifacts/logs/artifacts",
                    "status": "empty",
                    "type": "directory",
                    "service": None,
                },
                {
                    "source": "/app/answer",
                    "destination": "artifacts/app/answer",
                    "status": "ok",
                    "type": "directory",
                    "service": None,
                },
                {
                    "source": "/app",
                    "destination": "artifacts/app",
                    "status": "skipped",
                    "type": "directory",
                    "service": None,
                },
            ]
        )
    )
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
        self.proc = self.enterContext(patch.object(execute, "run_harbor", side_effect=fake_harbor))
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

    def test_condition_mismatch_cannot_supply_a_control_or_a_verdict(self):
        self.invoke("run", "study", "--agent", "nop", "--diagnostic")
        for field in ("agent", "model", "effort", "missing"):

            def different(argv, field=field, **kwargs):
                proc = fake_harbor(argv, **kwargs)
                source = Path(argv[-1]).parent / "job/trial/result.json"
                trial = storage.read(source)
                agent = trial["config"]["agent"]
                if field == "agent":
                    trial["config"]["agent"] = {"name": "oracle"}
                    trial["verifier_result"]["rewards"]["reward"] = 1
                elif field == "model":
                    agent["model_name"] = "openai/another"
                elif field == "missing":
                    del agent["model_name"]
                else:
                    agent["kwargs"]["reasoning_effort"] = "low"
                storage.atomic_write(source, trial)
                return proc

            self.proc.side_effect = different
            result = self.invoke("run", *self.args, code=1)
            self.assertEqual(result["failure_reason"], "condition_mismatch")
            self.assertEqual(result["outcome"], "no_verdict")
            observation = core.lookup(self.root, result["collected"][0])
            self.assertFalse(observation["freeze_checksum_verified"])
            self.assertEqual(observation["outcome"], "no_verdict")
        self.assertIn("oracle", self.invoke("run", *self.args[:-1], code=1))
        self.assertEqual(self.proc.call_count, 5)

    def test_conflicting_collection_evidence_blocks_both_retry_paths(self):
        for template in (rejected, degraded):
            for mode in (
                "failed",
                "bad-json",
                "missing-directory",
                "empty-file",
                "missing",
                "wrong-target",
                "session",
                "missing-entry",
            ):

                def conflict(argv, template=template, mode=mode, **kwargs):
                    proc = template(argv, **kwargs)
                    trial = Path(argv[-1]).parent / "job/trial"
                    path = trial / "artifacts/manifest.json"
                    manifest = json.loads(path.read_text())
                    if mode == "failed":
                        manifest[1]["status"] = "failed"
                        path.write_text(json.dumps(manifest))
                    elif mode == "empty-file":
                        (trial / "artifacts/app/answer/report").touch()
                    elif mode == "missing-directory":
                        (trial / "artifacts/app/answer").rmdir()
                    elif mode == "missing":
                        path.unlink()
                    elif mode == "missing-entry":
                        path.write_text(json.dumps(manifest[:1]))
                    elif mode == "wrong-target":
                        manifest[1]["destination"] = "somewhere-else"
                        path.write_text(json.dumps(manifest))
                    elif mode == "session":
                        folder = trial / "agent/sessions"
                        folder.mkdir()
                        (folder / "test.jsonl").write_text(
                            '{"type":"event_msg","payload":{"type":"task_complete"}}\n'
                        )
                    else:
                        path.write_text("{")
                    return proc

                self.proc.side_effect = conflict
                with self.subTest(mode=mode, template=template.__name__):
                    result = self.invoke("run", *self.args, code=1)
                    self.assertFalse(result.get("retryable_transport"))
                    self.assertFalse(result["retryable_preflight"])

    def test_checkpoint_cannot_shorten_or_replace_immutable_retry_history(self):
        self.proc.side_effect = degraded
        args = [*self.batch, "--execute"]
        self.invoke(*args, code=1)
        path = self.root / ".local/batches/blind/default.state.json"
        state = storage.read(path)
        history = state["attempts"]
        for changed in ([], history[1:], list(reversed(history)), [history[-1]] * 3):
            storage.atomic_write(path, {**state, "attempts": changed})
            result = self.invoke(*args, "--resume", code=1)
            self.assertEqual(result["counts"]["unresolved"], 1)
            self.assertEqual(self.proc.call_count, 3)
        history[0]["retryable_transport"] = False
        storage.atomic_write(path, state)
        self.assertEqual(self.invoke(*args, "--resume", code=1)["counts"]["unresolved"], 1)
        self.assertEqual(self.proc.call_count, 3)

    def test_recollection_closes_missing_partial_and_interrupted_without_relaunch(self):
        for mode in ("missing", "partial", "interrupted"):

            def unfinished(argv, mode=mode, **kwargs):
                proc = fake_harbor(argv, **kwargs)
                source = Path(argv[-1]).parent / "job/trial/result.json"
                if mode == "missing":
                    source.rename(source.with_suffix(".pending"))
                elif mode == "partial":
                    trial = storage.read(source)
                    trial["finished_at"] = None
                    storage.atomic_write(source, trial)
                else:
                    raise KeyboardInterrupt
                return proc

            self.proc.side_effect = unfinished
            args = [*self.batch, "--id", mode, "--execute"]
            with self.subTest(mode=mode):
                if mode == "interrupted":
                    with self.assertRaises(KeyboardInterrupt):
                        self.invoke(*args)
                else:
                    self.invoke(*args, code=1)
                count = self.proc.call_count
                state = storage.read(self.root / f".local/batches/{mode}/default.state.json")
                identity = state.get("active_attempt") or state["attempts"][0]["attempt_id"]
                source = Path(".local/attempts") / identity / "job/trial/result.json"
                if mode == "missing":
                    (self.root / source.with_suffix(".pending")).rename(self.root / source)
                elif mode == "partial":
                    trial = storage.read(self.root / source)
                    trial["finished_at"] = "2026-09-20T00:00:01Z"
                    storage.atomic_write(self.root / source, trial)
                self.invoke("collect", "study", str(source))
                resumed = self.invoke(*args, "--resume")
                self.assertEqual(resumed["counts"]["completed"], 1)
                self.assertEqual(resumed["cases"][0]["attempts"][0]["outcome"], "fail")
                self.assertEqual(self.invoke(*args, "--resume"), resumed)
                self.assertEqual(self.proc.call_count, count)

    def test_legacy_plan_can_confirm_completion_but_cannot_restart_from_empty_history(self):
        args = [*self.batch, "--execute"]
        self.invoke(*args)
        folder = self.root / ".local/batches/blind"
        plan = storage.read(folder / "plan.json")
        del plan["indexed_attempts"]
        storage.atomic_write(folder / "plan.json", plan)
        path = folder / "default.state.json"
        checkpoint = storage.read(path)
        attempt = checkpoint["attempts"][0]["attempt_id"]
        record_path = self.root / ".local/run-records/study/attempts" / (attempt + ".json")
        record = storage.read(record_path)
        del record["batch_id"], record["batch_index"]
        storage.atomic_write(record_path, record)
        self.assertEqual(self.invoke(*args, "--resume")["counts"]["completed"], 1)
        storage.atomic_write(path, {"case": "default", "attempts": [], "status": "pending"})
        self.assertEqual(self.invoke(*args, "--resume", code=1)["counts"]["unresolved"], 1)
        self.assertEqual(self.proc.call_count, 1)

    def test_new_trial_or_changed_manifest_blocks_resume(self):
        for mode in ("manifest", "extra-trial"):
            self.proc.side_effect = degraded if mode == "manifest" else fake_harbor
            args = [*self.batch, "--id", mode, "--execute", "--transport-retries", "0"]
            result = self.invoke(*args, code=int(mode == "manifest"))
            identity = result["cases"][0]["attempts"][0]["attempt_id"]
            job = self.root / ".local/attempts" / identity / "job"
            if mode == "manifest":
                manifest = job / "trial/artifacts/manifest.json"
                manifest.write_bytes(manifest.read_bytes() + b" ")
            else:
                storage.write_new(
                    job / "other/result.json", storage.read(job / "trial/result.json")
                )
            self.assertEqual(self.invoke(*args, "--resume", code=1)["counts"]["unresolved"], 1)
        self.assertEqual(self.proc.call_count, 2)

    def test_status_is_read_only_reports_activity_and_actual_retry_charges(self):
        def observe(argv, **kwargs):
            if self.proc.call_count == 1:
                return rejected(argv, **kwargs)
            path = Path(argv[-1]).parent / "job/trial/agent/codex.txt"
            path.parent.mkdir(parents=True)
            path.write_text("private contents")
            report = self.invoke("batch", "status", "--id", "blind")
            self.assertNotIn("private", str(report))
            item = report["cases"][0]
            self.assertEqual(item["phase"], "agent")
            self.assertIsNotNone(item["last_activity_at"])
            self.assertEqual(item["retries"]["preflight"], {"used": 1, "budget": 1})
            return fake_harbor(argv, **kwargs)

        self.proc.side_effect = observe
        self.invoke(*self.batch, "--execute")
        path = self.root / ".local/batches/blind/default.state.json"
        before = path.stat().st_mtime_ns
        item = self.invoke("batch", "status", "--id", "blind")["cases"][0]
        self.assertEqual(item["attempt_count"], 2)
        self.assertEqual(item["phase_seconds"]["agent_execution"], 1.0)
        self.assertEqual(item["phase_seconds"]["verifier"], 1.0)
        self.assertEqual(item["phase"], "completed")
        self.assertIn(
            "read-only", self.invoke("batch", "status", "--id", "blind", "--execute", code=1)
        )
        self.assertEqual(path.stat().st_mtime_ns, before)
        self.assertEqual(self.proc.call_count, 2)

    def test_launcher_timeout_records_error_and_never_auto_retries(self):
        self.proc.side_effect = subprocess.TimeoutExpired(["fake"], 1)
        result = self.invoke(*self.batch, "--execute", code=1)
        attempt = result["cases"][0]["attempts"][0]
        self.assertEqual(attempt["failure_reason"], "launcher_timeout")
        self.assertEqual(attempt["timeout_seconds"], 4560)
        self.assertEqual(attempt["outcome"], "no_verdict")
        self.assertEqual(self.proc.call_count, 1)
        self.invoke(*self.batch, "--execute", "--resume", code=1)
        self.assertEqual(self.proc.call_count, 1)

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
                    answer.parent.mkdir(parents=True, exist_ok=True)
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
            answer.parent.mkdir(parents=True, exist_ok=True)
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

    def test_plan_reuses_catalog_and_shared_task_hashes_only_within_preview(self):
        path = self.base / "experiment.toml"
        exp = storage.read(path)
        task = exp.pop("task_path")
        exp["tasks"] = [{"id": k, "task_path": task} for k in ("a", "b")]
        storage.atomic_write(path, exp)
        args = [*self.batch[: self.batch.index("default")], "a", "--case", "b"]
        with (
            patch.object(core, "load", wraps=core.load) as load,
            patch.object(tasks, "task_files", wraps=tasks.task_files) as hashes,
        ):
            plan = self.invoke(*args)
            self.assertEqual(load.call_count, 1)
            self.assertEqual(hashes.call_count, 1)
            (self.base / "task/instruction.md").write_text("new content")
            second = self.invoke(*args)
            self.assertNotEqual(
                plan["cases"]["a"]["task_digest"], second["cases"]["a"]["task_digest"]
            )
        self.proc.assert_not_called()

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

    def test_outer_deadline_stops_a_real_silent_subprocess(self):
        with (
            (self.root / "output").open("w") as stream,
            self.assertRaises(subprocess.TimeoutExpired),
        ):
            execute.run_harbor(
                [sys.executable, "-c", "import time; time.sleep(30)"],
                cwd=self.root,
                stdout=stream,
                timeout=0.15,
            )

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
