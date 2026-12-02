"""Run CLI contracts over disposable workbenches and Harbor fixtures."""

import io
import json
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest.mock import patch

from tb3_medical import cli, core, harbor, storage, workflow


class RunsTests(unittest.TestCase):
    def setUp(self):
        tmp = self.enterContext(tempfile.TemporaryDirectory())
        self.root = Path(tmp).resolve()
        (self.root / "workbench.toml").write_text("version = 1\n")
        self.write("groups/g/group.json", schema_version=2, kind="group", id="g", title="Group")
        for study in ("pilot", "mixed", "other"):
            workflow.new(self.root, "g", study, study)
        self.write(
            "presentation/task-explorer/catalog.json",
            entries=[
                {
                    "id": "organ-task",
                    "role": "task",
                    "experiments": [{"id": "pilot", "scope": "Pilot only"}],
                },
                {
                    "id": "airway-task",
                    "role": "task",
                    "experiments": [{"id": "mixed", "scope": "Airway pilot"}],
                },
                {
                    "id": "topbrain-screen",
                    "role": "source-study",
                    "experiments": [{"id": "mixed", "scope": "Source only"}],
                },
            ],
        )

    def write(self, path, **row):
        storage.atomic_write(self.root / path, row)

    def text(self, path, content):
        file = self.root / path
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_text(content)
        return file

    def record(self, kind, identity, study="pilot", *, retained=False, **values):
        row = dict(
            schema_version=2, kind=kind, id=identity, experiment_id=study, group_id="g", **values
        )
        folder = f"groups/g/experiments/{study}" if retained else f".local/run-records/{study}"
        self.write(Path(folder) / core.run_record_filename(row), **row)
        return row

    def attempt(self, identity, study="pilot", **values):
        return self.record("attempt", identity, study, **values)

    def observation(self, identity, attempt, study="pilot", **values):
        defaults = {
            "evaluation_kind": "result",
            "collected_at": "2026-09-14T08:00:00Z",
            "execution_state": "completed",
            "outcome": "no_verdict",
            "partial": False,
        }
        return self.record("evaluation", identity, study, attempt_id=attempt, **(defaults | values))

    def invoke(self, *args):
        output, error = io.StringIO(), io.StringIO()
        with redirect_stdout(output), redirect_stderr(error):
            status = cli.main(["--root", str(self.root), "runs", *args])
        return status, output.getvalue(), error.getvalue()

    def data(self, *args):
        status, output, error = self.invoke(*args, "--json")
        self.assertEqual(status, 0, error)
        return json.loads(output)

    def test_index_uses_one_load_and_only_execution_observations(self):
        self.attempt(
            "attempt-score",
            case="default",
            diagnostic=True,
            agent="codex",
            model="test/model",
            task_digest="a" * 64,
        )
        self.observation(
            "score",
            "attempt-score",
            reward=0.734191,
            task_id="task",
            evidence=[{"path": "runs/imported/trial/agent/trajectory.json"}],
            timing={"total": 12.5},
            usage={"n_input_tokens": 10, "n_output_tokens": 2},
        )
        self.observation(
            "late-replay",
            "attempt-score",
            evaluation_kind="replay",
            collected_at="2026-09-15T08:00Z",
            reward=1,
            outcome="pass",
        )
        self.observation(
            "late-trace", "attempt-score", evaluation_kind="trace", collected_at="2026-09-16T08:00Z"
        )
        self.attempt("attempt-error", "mixed", agent="codex")
        self.observation(
            "error",
            "attempt-error",
            "mixed",
            task_id="airway",
            reward=0,
            execution_state="error",
            exception_type="AgentError",
            partial=True,
        )
        self.attempt(
            "attempt-running",
            agent="codex",
            execution_state="running",
            observed_at="2026-09-17T13:00Z",
        )
        self.attempt("attempt-control", agent="oracle")
        self.attempt("attempt-unidentified")
        self.attempt(
            "attempt-smoke",
            agent="codex",
            execution_path=".local/attempts/attempt-smoke/execution.json",
        )
        self.write(harbor.SMOKE_JOBS, jobs=[".local/attempts/attempt-smoke/job"])
        with (
            patch.object(core, "load", wraps=core.load) as load,
            patch.object(harbor, "trace_locations") as locate,
        ):
            listing = self.data("list")
            self.assertEqual(load.call_count, 1)
            locate.assert_not_called()
        self.assertEqual(
            [row["attempt_id"] for row in listing["rows"]],
            ["attempt-running", "attempt-error", "attempt-score"],
        )
        self.assertEqual(self.data("list", "--all")["matched"], 6)
        self.assertEqual(
            self.data("list", "--all", "--agent", "oracle")["rows"][0]["purpose"], "control"
        )
        self.assertEqual(self.data("show", "attempt-smoke")["run"]["purpose"], "smoke")
        self.assertEqual(self.data("show", "attempt-control")["run"]["purpose"], "control")
        self.assertIsNone(self.data("show", "attempt-running")["run"]["evaluation_id"])
        scored = self.data("show", "attempt-score")
        self.assertEqual(scored["run"]["task_label"], "organ-task")
        self.assertIsNone(scored["run"]["harbor_task_id"])
        self.assertEqual(scored["run"]["evaluation_id"], "score")
        self.assertEqual(scored["run"]["outcome"], "no_verdict")
        self.assertEqual(scored["run"]["reward"], 0.734191)
        self.assertTrue(scored["run"]["trace_declared"])
        self.assertEqual(
            [row["id"] for row in scored["history"]], ["late-trace", "late-replay", "score"]
        )
        self.assertEqual(
            self.data(
                "list",
                "--case",
                "default",
                "--task",
                "organ-task",
                "--group",
                "g",
                "--experiment",
                "pilot",
                "--model",
                "test/model",
                "--diagnostic",
                "--outcome",
                "no_verdict",
            )["matched"],
            1,
        )
        self.assertEqual(self.data("list", "--task", "task")["matched"], 0)
        self.assertEqual(self.data("list", "--task", "topbrain-screen")["matched"], 0)
        self.assertEqual(self.data("list", "--task", "airway-task")["matched"], 0)
        error = self.data("list", "--task", "airway", "--state", "error")["rows"][0]
        self.assertEqual(
            {link["role"] for link in error["catalogue_tasks"]}, {"task", "source-study"}
        )
        self.assertEqual(error["reward"], 0)
        self.assertEqual(error["exception_type"], "AgentError")
        self.assertIn(
            "error  no_verdict  0",
            "  ".join(self.invoke("list", "--state", "error")[1].splitlines()[1].split()),
        )
        self.assertEqual(
            self.data("list", "--sort", "reward", "--limit", "1")["rows"][0]["attempt_id"],
            "attempt-score",
        )
        self.assertIn("attempt-running", self.invoke("show", "attempt-running")[1])
        self.assertIn("Unknown indexed attempt", self.invoke("show", "bad")[2])

    def test_retention_copy_and_conflict_follow_core(self):
        attempt = self.attempt("attempt-kept", agent="oracle")
        self.attempt("attempt-kept", retained=True, agent="oracle")
        self.assertTrue(self.data("show", "attempt-kept")["run"]["retained"])
        local = core.local_run_path(self.root, attempt)
        storage.atomic_write(local, {**attempt, "agent": "nop"})
        self.assertIn("Duplicate record ID", self.invoke("show", "attempt-kept")[2])

    def test_collected_import_lists_nested_trace_and_prints_a_choice(self):
        trial = "runs/imported/trial"
        source = f"{trial}/result.json"
        trajectory = f"{trial}/agent/trajectory.json"
        session = f"{trial}/agent/sessions/2026/09/session.jsonl"
        self.write(
            source,
            config={"agent": {"name": "codex", "model_name": "test/model"}},
            task_name="real-task",
            started_at="2026-09-13T09:00Z",
            finished_at="2026-09-13T09:01Z",
            verifier_result={"rewards": {"reward": 0.75}},
        )
        self.text(trajectory, "[]\n")
        self.text(session, '{"event": "fixture"}\n')
        self.text(f"{trial}/artifacts/app/output.txt", "ignored by trace lookup")
        observation = workflow.collect(self.root, "pilot", [source])[0]
        self.assertEqual(workflow.collect(self.root, "pilot", [source])[0]["id"], observation["id"])
        self.assertNotIn(session, [entry["path"] for entry in observation["evidence"]])
        attempt = observation["attempt_id"]
        self.assertEqual(self.data("list", "--task", "real-task")["matched"], 1)
        with patch.object(storage, "read_object", wraps=storage.read_object) as read:
            trace = self.data("trace", attempt)
            self.assertNotIn(self.root / source, [call.args[0] for call in read.call_args_list])
        self.assertEqual(trace["candidate_trials"], [trial])
        self.assertEqual([file["path"] for file in trace["files"]], [trajectory, session])
        self.assertEqual(self.invoke("trace", attempt, "--print")[1], "[]\n")
        self.assertEqual(
            self.data("trace", attempt, "--file", session)["content"], '{"event": "fixture"}\n'
        )
        (self.root / trajectory).unlink()
        self.assertEqual(self.invoke("trace", attempt, "--print")[1], '{"event": "fixture"}\n')
        (self.root / session).unlink()
        missing = self.data("trace", attempt)
        self.assertEqual(missing["status"], "missing")
        self.assertTrue(missing["trace_declared"])

    def test_interrupted_launch_looks_only_inside_owned_job(self):
        identity = "attempt-launch"
        parent = f".local/attempts/{identity}"
        receipt = f"{parent}/execution.json"
        self.attempt(identity, agent="nop", execution_path=receipt, execution_state="running")
        self.write(receipt, attempt_id=identity, execution_state="interrupted")
        self.text(".local/attempts/attempt-other/job/unrelated/agent/trajectory.json", "other")
        self.assertEqual(self.data("trace", identity)["candidate_trials"], [])
        first = f"{parent}/job/first/agent/sessions/nested/first.jsonl"
        second = f"{parent}/job/second/agent/trajectory.json"
        self.text(first, "first")
        ambiguous_session = self.text(f"{parent}/job/first/agent/sessions/second.jsonl", "another")
        self.assertIn("Ambiguous trace", self.invoke("trace", identity, "--print")[2])
        ambiguous_session.unlink()
        self.assertEqual(self.data("trace", identity)["receipt_state"], "interrupted")
        self.assertEqual(self.invoke("trace", identity, "--print")[1], "first")
        self.text(second, "second")
        self.assertTrue(self.data("trace", identity)["ambiguous_trials"])
        self.assertIn(first, self.invoke("trace", identity, "--print")[2])
        self.assertEqual(self.invoke("trace", identity, "--file", second)[1], "second")
        (self.root / second).unlink()
        (self.root / second).symlink_to(self.root / first)
        self.assertEqual([row["path"] for row in self.data("trace", identity)["files"]], [first])
        self.assertIn("not a listed choice", self.invoke("trace", identity, "--file", second)[2])
