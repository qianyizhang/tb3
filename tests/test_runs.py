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

    def test_stats_keeps_scores_inside_comparable_executions(self):
        for name, study, case, digest, model, effort, reward, state in (
            ("first", "pilot", "default", "a", "m", "high", 0.75, "completed"),
            ("error", "pilot", "default", "a", "m", "high", 0, "error"),
            ("valid-zero", "pilot", "default", "a", "m", "high", 0, "completed"),
            ("new-case", "pilot", "other-case", "a", "m", "high", 1, "completed"),
            ("new-digest", "pilot", "default", "b", "m", "high", 1, "completed"),
            ("new-effort", "pilot", "default", "a", "m", "medium", 1, "completed"),
            ("new-model", "pilot", "default", "a", "n", "high", 1, "completed"),
            ("unrelated", "other", "default", "a", "m", "high", 1, "completed"),
        ):
            self.attempt(
                f"attempt-{name}",
                study,
                agent="codex",
                case=case,
                model=model,
                reasoning_effort=effort,
            )
            self.observation(
                f"eval-{name}",
                f"attempt-{name}",
                study,
                task_id="abdomen-f01",
                reward=reward,
                execution_state=state,
                task_digest=digest * 64,
                timing={"total": 10},
                usage={"n_input_tokens": 100, "n_cache_tokens": 90, "n_output_tokens": 10},
            )
        self.attempt("attempt-control", agent="nop", case="default")
        self.observation("eval-control", "attempt-control", task_id="abdomen-f01", reward=0)
        top = self.data("stats")
        self.assertEqual(top["attempts"], 8)
        self.assertEqual(top["tokens"]["complete_usage"], 8)
        self.assertEqual(top["tokens"]["input_plus_output"]["mean"], 110)
        self.assertEqual(top["timing_seconds"]["total"]["reported"], 8)
        self.assertEqual(top["execution_errors"], 1)
        self.assertNotIn("reward", top)
        self.assertEqual(top["groups"], [])
        self.assertEqual([r["task_id"] for r in top["task_rankings"]], ["organ-task", "other"])
        drill = self.data("stats", "--task", "abdomen-f01", "--all")
        self.assertEqual(drill["by_purpose"], {"control": 1, "research": 8})
        self.assertEqual(len(drill["groups"]), 7)
        peer_group = next(group for group in drill["groups"] if group["attempts"] == 3)
        self.assertEqual(peer_group["execution_errors"], 1)
        self.assertEqual(peer_group["reward"]["reported"], 2)
        self.assertEqual(peer_group["reward"]["excluded"], 1)
        self.assertEqual(peer_group["reward"]["mean"], 0.375)
        self.assertIn("attempt-first", self.invoke("stats", "--experiment", "pilot")[1])
        self.assertIn("Median tokens", self.invoke("stats")[1])

    def test_opt_in_cost_checks_selected_result_bytes_and_keeps_zero(self):
        paths = {}
        for name, cost, status in (
            ("zero", 0, "reported"),
            ("paid", 0.125, "reported"),
            ("changed", 1, "changed"),
            ("missing", 1, "missing"),
            ("unverified", 1, "unverified"),
            ("unreported", None, "unreported"),
        ):
            source = f"runs/{name}/trial/result.json"
            self.write(source, agent_result={} if cost is None else {"cost_usd": cost})
            digest = storage.sha(self.root / source)
            if status == "missing":
                (self.root / source).unlink()
            if status == "changed":
                self.write(source, agent_result={"cost_usd": 100})
            self.attempt(f"attempt-{name}", agent="codex")
            self.observation(
                f"eval-{name}",
                f"attempt-{name}",
                source_result=source,
                source_sha256=digest if status != "unverified" else None,
            )
            paths[name] = self.root / source
        self.attempt("attempt-unmatched", "other", agent="codex")
        self.observation(
            "eval-unmatched",
            "attempt-unmatched",
            "other",
            source_result="runs/other/trial/result.json",
            source_sha256="a" * 64,
        )
        with patch.object(harbor, "reported_cost", wraps=harbor.reported_cost) as reader:
            self.assertNotIn("cost_usd", self.data("stats", "--experiment", "pilot"))
            reader.assert_not_called()
            report = self.data("stats", "--experiment", "pilot", "--with-cost")
            self.assertEqual(
                {call.args[0] for call in reader.call_args_list},
                {paths[name] for name in ("zero", "paid", "changed", "unreported")},
            )
        cost = report["cost_usd"]
        self.assertEqual(cost["reported"], 2)
        self.assertEqual(cost["missing"], 4)
        self.assertEqual(cost["sum"], 0.125)
        self.assertEqual(
            cost["by_status"],
            {"changed": 1, "missing": 1, "reported": 2, "unreported": 1, "unverified": 1},
        )
        members = {run["attempt_id"]: run for group in report["groups"] for run in group["runs"]}
        self.assertEqual(members["attempt-zero"]["cost_usd"], 0)
        self.assertIsNone(members["attempt-changed"]["cost_usd"])
