"""Hub preflight must reject copied credentials before invoking Harbor."""

import json
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from tb3_medical import harbor, hub
from tb3_medical.errors import MedicalError


class HubTest(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.root = Path(self.directory.name)
        self.job = self.root / ".local/attempts/attempt-example/job"
        trial = self.job / "task__one"
        trial.mkdir(parents=True)
        (self.job / "config.json").write_text('{"agents": [{"env": {}}]}')
        (self.job / "result.json").write_text(
            '{"id": "job-1", "finished_at": "2026-09-23", "n_total_trials": 1}'
        )
        (trial / "config.json").write_text('{"agent": {"env": {}}}')
        (trial / "result.json").write_text(
            '{"id": "trial-1", "finished_at": "2026-09-23", "config": {"agent": {"env": {}}}}'
        )
        (trial / "agent").mkdir()
        (trial / "agent/trajectory.json").write_text("[]")

    def test_inspect_includes_trajectory_and_refuses_copied_env(self):
        row = hub.inspect(self.root, "attempt-example")
        self.assertEqual(row["status"], "ready_for_content_review")
        self.assertEqual(row["trajectories"], 1)
        self.assertIn("task__one/agent/trajectory.json", row["files"])
        trial_result = self.job / "task__one/result.json"
        trial_result.write_text(
            json.dumps(
                {
                    "id": "trial-1",
                    "finished_at": "2026-09-23",
                    "config": {"agent": {"env": {"API_KEY": "secret"}}},
                }
            )
        )
        row = hub.inspect(self.root, "attempt-example")
        self.assertEqual(row["status"], "blocked")
        self.assertIn("nonempty environment values in upload payload", row["problems"])
        with patch("tb3_medical.hub.subprocess.run") as run:
            with self.assertRaises(MedicalError):
                hub.upload(
                    self.root, "attempt-example", reviewed=True, public=False, executable="harbor"
                )
            run.assert_not_called()

    def test_scan_links_a_local_receipt_and_skips_unreadable_receipts(self):
        receipts = self.root / ".local/run-records/study/attempts"
        receipts.mkdir(parents=True)
        (receipts / "attempt-example.json").write_text('{"experiment_id":"study"}')
        (receipts / "attempt-other.json").write_text("{unfinished")
        (receipts / "attempt-bad-date.json").write_text(
            '{"experiment_id":"study","collected_at":17}'
        )
        (row,) = hub.scan(self.root)["rows"]
        self.assertEqual(row["experiment_id"], "study")

    def test_scan_filters_by_explicit_smoke_or_experiment_evidence(self):
        receipts = self.root / ".local/run-records/study/attempts"
        receipts.mkdir(parents=True)
        (receipts / "attempt-example.json").write_text(
            '{"experiment_id":"study","agent":"custom","model":"test/model"}'
        )
        (receipts / "attempt-legacy.json").write_text(
            '{"experiment_id":"study","source_result":"runs/legacy/task__one/result.json"}'
        )
        legacy = self.root / "runs/legacy"
        shutil.copytree(self.job, legacy)
        result = legacy / "task__one/result.json"
        trial = json.loads(result.read_text())
        trial["agent_info"] = {"name": "oracle"}
        result.write_text(json.dumps(trial))
        shutil.copytree(self.job, self.root / "runs/smoke-in-name-only")
        smoke = ".artifacts/known-check/jobs/example"
        shutil.copytree(self.job, self.root / smoke)
        (self.root / harbor.SMOKE_JOBS).write_text(json.dumps({"jobs": [smoke]}))

        scan = hub.scan(self.root)
        indexed = {row["job"]: row for row in scan["rows"]}
        self.assertEqual(scan["by_purpose"], dict.fromkeys(hub.PURPOSES, 1))
        self.assertEqual(indexed[".local/attempts/attempt-example/job"]["purpose"], "research")
        self.assertEqual(indexed["runs/legacy"]["purpose"], "control")
        self.assertEqual(indexed["runs/legacy"]["experiment_id"], "study")
        self.assertEqual(indexed["runs/smoke-in-name-only"]["purpose"], "unknown")
        self.assertEqual(hub.scan(self.root, purpose="smoke")["rows"], [indexed[smoke]])

        shutil.copytree(legacy / "task__one", legacy / "task__unlinked")
        self.assertEqual(len(hub.scan(self.root, purpose="control")["rows"]), 0)

    def test_scan_uses_selected_execution_and_preserves_smoke_ownership(self):
        records = self.root / ".local/run-records/study"
        (records / "attempts").mkdir(parents=True)
        (records / "evaluations").mkdir()
        attempt = {"experiment_id": "study", "agent": "codex"}
        for name in ("attempt-example", "attempt-import"):
            (records / "attempts" / f"{name}.json").write_text(json.dumps(attempt))
        legacy = self.root / "jobs/legacy"
        shutil.copytree(self.job, legacy)
        for identity, kind, date, agent in [
            ("result-a", "result", "2026-09-23", "oracle"),
            ("replay-a", "saved_output_replay", "2026-09-24", "codex"),
        ]:
            observation = {
                "schema_version": 2,
                "kind": "evaluation",
                "id": identity,
                "experiment_id": "study",
                "attempt_id": "attempt-import",
                "evaluation_kind": kind,
                "collected_at": date,
                "execution_state": "completed",
                "outcome": "pass",
                "agent": agent,
                "source_result": "jobs/legacy/task__one/result.json",
            }
            (records / "evaluations" / f"{identity}.json").write_text(json.dumps(observation))
        job = ".local/attempts/attempt-example/job"
        (self.root / harbor.SMOKE_JOBS).write_text(json.dumps({"jobs": [job]}))
        rows = {r["job"]: r for r in hub.scan(self.root)["rows"]}
        self.assertEqual((rows[job]["purpose"], rows[job]["experiment_id"]), ("smoke", "study"))
        self.assertEqual(
            (rows["jobs/legacy"]["purpose"], rows["jobs/legacy"]["experiment_id"]),
            ("control", "study"),
        )
        (legacy / "partial").mkdir()
        (legacy / "partial/trial.log").touch()
        self.assertEqual(hub.scan(self.root, purpose="unknown")["jobs"], 1)

    def test_upload_requires_review_and_passes_explicit_visibility(self):
        executable = self.root / "harbor"
        executable.write_text("#!/bin/sh\n")
        executable.chmod(0o755)
        with patch("tb3_medical.hub.subprocess.run") as run:
            with self.assertRaisesRegex(MedicalError, "--reviewed"):
                hub.upload(
                    self.root,
                    "attempt-example",
                    reviewed=False,
                    public=False,
                    executable=str(executable),
                )
            run.assert_not_called()
            run.return_value = subprocess.CompletedProcess(
                [], 0, "View at https://hub.harborframework.com/jobs/job-1", ""
            )
            result = hub.upload(
                self.root,
                "attempt-example",
                reviewed=True,
                public=False,
                executable=str(executable),
            )
            self.assertEqual(result["visibility"], "private")
            self.assertEqual(run.call_args.args[0][-1], "--private")
            hub.upload(
                self.root, "attempt-example", reviewed=True, public=True, executable=str(executable)
            )
            self.assertEqual(run.call_args.args[0][-1], "--public")
            run.return_value = subprocess.CompletedProcess(
                [], 0, "failed 1 trial(s)\nView at https://hub.harborframework.com/jobs/job-1", ""
            )
            partial = hub.upload(
                self.root,
                "attempt-example",
                reviewed=True,
                public=False,
                executable=str(executable),
            )
            self.assertFalse(partial["uploaded"])
            self.assertEqual(partial["failed_trials"], 1)

    def test_unfinished_and_symlink_jobs_are_blocked(self):
        (self.job / "result.json").write_text('{"id": "job-1", "n_total_trials": 1}')
        self.assertIn("job is unfinished", hub.inspect(self.root, "attempt-example")["problems"])
        (self.job / "result.json").write_text(
            '{"id": "job-1", "finished_at": "2026-09-23", "n_total_trials": 1}'
        )
        (self.job / "task__one/agent/link").symlink_to(self.root / "private")
        self.assertEqual(hub.inspect(self.root, "attempt-example")["status"], "blocked")


if __name__ == "__main__":
    unittest.main()
