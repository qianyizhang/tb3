"""Run CLI contracts over disposable workbenches and Harbor fixtures."""

import io
import json
import subprocess
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest.mock import patch

from tb3_medical import cli, core, harbor, storage
from tb3_medical.experiments import tasks
from tb3_medical.runs import execute
from tb3_medical.runs import prune as run_prune


class RunsTests(unittest.TestCase):
    def setUp(self):
        tmp = self.enterContext(tempfile.TemporaryDirectory())
        self.root = Path(tmp).resolve()
        (self.root / "workbench.toml").write_text("version = 1\n")
        self.write("groups/g/group.json", schema_version=2, kind="group", id="g", title="Group")
        for study in ("pilot", "mixed", "other"):
            tasks.new(self.root, "g", study, study)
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
            freeze_id="freeze-fixture",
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
            scored["run"]["declared_trace_paths"], ["runs/imported/trial/agent/trajectory.json"]
        )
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
        observation = execute.collect(self.root, "pilot", [source])[0]
        self.assertEqual(execute.collect(self.root, "pilot", [source])[0]["id"], observation["id"])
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
        self.assertEqual(top["task_rankings_total"], 2)
        for limit in (0, 1, 2, 3):
            limited = self.data("stats", "--limit", str(limit))
            self.assertEqual(limited, {**top, "task_rankings": top["task_rankings"][:limit]})
            output = self.invoke("stats", "--limit", str(limit))[1]
            self.assertEqual(f"Showing {limit} of 2 task rankings." in output, limit < 2)
        self.assertNotIn("Tasks ranked", self.invoke("stats", "--experiment", "pilot")[1])
        multi = self.invoke("stats", "--task", "abdomen-f01", "--limit", "1")[1]
        self.assertIn("Tasks ranked", multi)
        self.assertIn("Showing 1 of 2 task rankings.", multi)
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

    def smoke(self, job, *, finished=True):
        started = "2026-09-21T01:00:00Z"
        ended = "2026-09-21T01:00:01Z" if finished else None
        self.write(
            f"{job}/config.json",
            job_name=Path(job).name,
            jobs_dir=str(self.root / Path(job).parent),
        )
        self.write(
            f"{job}/result.json",
            id="job-fixture",
            n_total_trials=1,
            started_at=started,
            finished_at=ended,
        )
        self.write(
            f"{job}/trial/result.json",
            id="trial-fixture",
            trial_name="trial",
            started_at=started,
            finished_at=ended,
        )
        self.text(f"{job}/trial/agent/trajectory.json", "[]\n")

    def init_git(self):
        subprocess.run(["git", "init", "-q", str(self.root)], check=True)
        self.text(".gitignore", "/.local/\n/.artifacts/\n/runs/\n")

    def test_prune_applies_exact_closed_smoke_and_preserves_registry_and_neighbors(self):
        self.init_git()
        target, neighbor = ".local/smokes/test", ".local/smokes/test2"
        self.smoke(target)
        self.smoke(neighbor)
        self.write(harbor.SMOKE_JOBS, jobs=[target, neighbor], owner="fixture")
        self.text("docs/neighbor.md", f"Evidence at {neighbor}/trial/result.json\n")
        registry = (self.root / harbor.SMOKE_JOBS).read_bytes()
        self.assertIn("explicit prune scope", self.invoke("prune")[2])
        dry = self.data("prune", "--job", target)
        candidate = dry["candidates"][0]
        self.assertEqual(candidate["protected_reasons"], [])
        self.assertEqual(candidate["job"], target)
        self.assertEqual(candidate["file_count"], 4)
        self.assertIn("eligible", self.invoke("prune", "--job", target)[1])
        self.assertTrue((self.root / target).is_dir())
        self.assertIn("hash differs", self.invoke("prune", "--job", target, "--apply", "0" * 64)[2])
        done = self.data("prune", "--job", target, "--apply", dry["plan_sha256"])
        self.assertEqual(done["removed_jobs"], 1)
        self.assertEqual(done["removed_logical_bytes"], candidate["logical_bytes"])
        self.assertFalse((self.root / target).exists())
        self.assertTrue((self.root / neighbor / "trial/result.json").is_file())
        self.assertEqual((self.root / harbor.SMOKE_JOBS).read_bytes(), registry)

    def test_prune_protects_attempts_and_unfinished_shared_and_unregistered_jobs(self):
        self.init_git()
        live = ".artifacts/fixture/live"
        historical = "runs/old/job"
        frozen = ".local/freezes/fixture/job"
        unregistered = ".local/smokes/unregistered"
        for job in (live, historical, frozen, unregistered):
            self.smoke(job, finished=job != live)
        self.write(harbor.SMOKE_JOBS, jobs=[live, historical, frozen])
        self.attempt(
            "attempt-research",
            source_result=f"{historical}/trial/result.json",
            agent="codex",
            diagnostic=True,
        )
        self.observation("eval-research", "attempt-research", execution_state="error", reward=0)
        report = self.data(
            "prune", "--registered-smoke", "--attempt", "attempt-research", "--job", unregistered
        )
        reasons = {row["job"]: " ".join(row["protected_reasons"]) for row in report["candidates"]}
        self.assertIn("unfinished", reasons[live])
        self.assertIn("outside disposable", reasons[frozen])
        self.assertIn("outside disposable", reasons[historical])
        self.assertIn("indexed attempt evidence", reasons[historical])
        self.assertIn("not registered", reasons[unregistered])
        research = next(row for row in report["candidates"] if row["job"] == historical)
        self.assertGreater(research["logical_bytes"], 0)
        self.assertEqual(research["attempts"], ["attempt-research"])
        self.assertIn(
            "only eligible smoke jobs",
            self.invoke(
                "prune",
                "--registered-smoke",
                "--attempt",
                "attempt-research",
                "--job",
                unregistered,
                "--apply",
                report["plan_sha256"],
            )[2],
        )
        self.assertTrue((self.root / historical).is_dir())

    def test_prune_rejects_stale_files_registry_state_and_references(self):
        self.init_git()
        job = ".local/smokes/stale"
        self.smoke(job)
        self.write(harbor.SMOKE_JOBS, jobs=[job])
        selector = ("prune", "--job", job)
        for drift in ("bytes", "same-bytes-new-file", "closure", "registry", "reference"):
            with self.subTest(drift=drift):
                dry = self.data(*selector)
                self.assertFalse(dry["candidates"][0]["protected_reasons"])
                file = self.root / f"{job}/trial/agent/trajectory.json"
                if drift == "bytes":
                    file.write_text("changed\n")
                elif drift == "same-bytes-new-file":
                    self.text(f"{job}/trial/agent/replacement", file.read_text()).replace(file)
                elif drift == "closure":
                    self.smoke(job, finished=False)
                elif drift == "registry":
                    self.write(harbor.SMOKE_JOBS, jobs=[])
                else:
                    self.write(
                        ".artifacts/verification/review.json", evidence=f"{job}/trial/result.json"
                    )
                self.assertIn(
                    "plan changed", self.invoke(*selector, "--apply", dry["plan_sha256"])[2]
                )
                self.assertTrue(file.is_file())
                self.smoke(job)
                self.write(harbor.SMOKE_JOBS, jobs=[job])
        row = self.data(*selector)["candidates"][0]
        self.assertIn(
            "evidence reference in .artifacts/verification/review.json", row["protected_reasons"]
        )

    def test_prune_protects_scope_overlaps_tracked_paths_and_symlinks(self):
        self.init_git()
        job = ".local/smokes/job"
        self.smoke(job)
        self.write(harbor.SMOKE_JOBS, jobs=[job, f"{job}/trial"])
        self.assertIn("scope overlaps", self.invoke("prune", "--job", job)[1])
        self.write(harbor.SMOKE_JOBS, jobs=[job])
        tracked = f"{job}/trial/result.json"
        subprocess.run(["git", "-C", str(self.root), "add", "-f", "--", tracked], check=True)
        self.assertIn("overlaps tracked files", self.invoke("prune", "--job", job)[1])
        subprocess.run(
            ["git", "-C", str(self.root), "rm", "--cached", "-q", "--", tracked], check=True
        )
        outside = self.text(".local/other.txt", "unrelated")
        (self.root / job / "link").symlink_to(outside)
        self.assertIn("symlink", self.invoke("prune", "--job", job)[1])
        self.assertEqual(outside.read_text(), "unrelated")

    def test_prune_protects_staged_consumer_and_parent_recovery_scope(self):
        self.init_git()
        job = ".artifacts/campaign/jobs/smoke"
        self.smoke(job)
        self.write(harbor.SMOKE_JOBS, jobs=[job])
        relative = "docs/receipt.json"
        self.write(relative, result=f"{job}/trial/result.json")
        subprocess.run(["git", "-C", str(self.root), "add", "--", relative], check=True)
        self.write(relative, result="unrelated")
        protected = self.data("prune", "--job", job)["candidates"][0]
        self.assertIn(f"evidence reference in {relative}", protected["protected_reasons"])

        other = ".local/campaign/jobs/smoke"
        self.smoke(other)
        self.write(harbor.SMOKE_JOBS, jobs=[job, other])
        manifest = ".local/retention/job.json"
        self.write(manifest, scopes=[{"path": ".local/campaign/jobs"}])
        covered = self.data("prune", "--job", other)["candidates"][0]
        self.assertIn(f"evidence reference in {manifest}", covered["protected_reasons"])
        with patch.object(run_prune.shutil, "which", return_value=None):
            self.assertEqual(self.data("prune", "--job", other)["candidates"][0], covered)

    def test_prune_batches_mixed_consumers_including_other_selected_jobs(self):
        self.init_git()
        a, b, c = (f".local/campaign/jobs/{name}" for name in ("smoke", "smoke2", "third"))
        for job in (a, b, c):
            self.smoke(job)
        self.write(harbor.SMOKE_JOBS, jobs=[a, b, c])
        # The staged and working versions of this filename protect different jobs.
        self.text("receipt.md", b.upper())
        subprocess.run(["git", "-C", str(self.root), "add", "receipt.md"], check=True)
        self.text("receipt.md", c)
        self.text(f"{a}/links.txt", f"{b}/trial {c} {a}")
        self.write(".local/inputs/pin.json", source_path=f"{self.root}/.local/campaign/jobs/")
        selector = ("prune", "--registered-smoke")
        with patch.object(run_prune, "_text_references", wraps=run_prune._text_references) as scan:
            report = self.data(*selector)
            scan.assert_called_once()
            self.assertCountEqual(scan.call_args.args[1], [Path(a), Path(b), Path(c)])
        refs = {row["job"]: row["protected_reasons"] for row in report["candidates"]}
        parent_pin = "evidence reference in .local/inputs/pin.json"
        self.assertEqual(refs[a], [parent_pin])
        for job in (b, c):
            self.assertCountEqual(
                refs[job],
                [
                    parent_pin,
                    "evidence reference in receipt.md",
                    f"evidence reference in {a}/links.txt",
                ],
            )
        with patch.object(run_prune.shutil, "which", return_value=None):
            self.assertEqual(self.data(*selector), report)

    def test_prune_absent_registration_is_a_noop_but_explicit_or_unsafe_paths_block(self):
        self.init_git()
        job, absent = ".local/campaign/jobs/current", ".local/campaign/jobs/previous"
        self.smoke(job)
        self.write(harbor.SMOKE_JOBS, jobs=[job, absent])
        selector = ("prune", "--registered-smoke")
        plan = self.data(*selector)
        self.assertTrue(next(row["absent"] for row in plan["candidates"] if row["job"] == absent))
        explicit = (*selector, "--job", absent)
        blocked = self.data(*explicit)
        self.assertIn("only eligible", self.invoke(*explicit, "--apply", blocked["plan_sha256"])[2])
        (self.root / absent).symlink_to(self.root / "missing")
        unsafe = self.data(*selector)
        self.assertIn("only eligible", self.invoke(*selector, "--apply", unsafe["plan_sha256"])[2])
        (self.root / absent).unlink()
        # Parent directory metadata can change, so review a fresh plan.
        done = self.data(*selector, "--apply", self.data(*selector)["plan_sha256"])
        self.assertEqual(done["removed_jobs"], 1)
        empty = self.data(*selector)
        self.assertTrue(all(row["absent"] for row in empty["candidates"]))
        self.assertEqual(self.data(*selector, "--apply", empty["plan_sha256"])["removed_jobs"], 0)

    def test_prune_case_variant_source_uses_filesystem_identity(self):
        self.init_git()
        job = ".local/campaign/jobs/smoke"
        variant = ".local/CAMPAIGN/jobs/smoke"
        self.smoke(job)
        if (self.root / variant).exists():
            self.write(harbor.SMOKE_JOBS, jobs=[variant])
            self.text(f"{job}/own.txt", variant)
            plan = self.data("prune", "--registered-smoke")
            self.assertFalse(plan["candidates"][0]["protected_reasons"])
        else:
            self.write(harbor.SMOKE_JOBS, jobs=[job])
            self.text(f"{variant}/sibling.txt", job)
            plan = self.data("prune", "--registered-smoke")
            self.assertIn(
                f"evidence reference in {variant}/sibling.txt",
                plan["candidates"][0]["protected_reasons"],
            )

    def test_prune_incomplete_reference_scan_blocks_apply(self):
        self.init_git()
        job = ".local/campaign/jobs/smoke"
        self.smoke(job)
        self.write(harbor.SMOKE_JOBS, jobs=[job])
        with patch.object(run_prune.shutil, "which", return_value="/usr/bin/false-missing"):
            selector = ("prune", "--registered-smoke")
            plan = self.data(*selector)
            self.assertTrue(plan["candidates"][0]["protected_reasons"])
            self.assertIn(
                "only eligible", self.invoke(*selector, "--apply", plan["plan_sha256"])[2]
            )
        self.assertTrue((self.root / job).is_dir())

    def test_display_filters_rankings_and_declared_trace(self):
        self.attempt("control", agent="oracle", model="ignored")
        self.attempt("research", agent="custom", model="test/model")
        self.observation(
            "ev",
            "research",
            finished_at="2026-09-14T12:34:56.987+02:00",
            usage={"n_input_tokens": 3820000, "n_output_tokens": 7},
            evidence=[{"path": "jobs/old/trial/agent/trajectory.json"}],
        )
        for command in ("list", "stats"):
            self.assertIn("--all --agent oracle", self.invoke(command, "--agent", "oracle")[2])
            self.assertEqual(self.invoke(command, "--agent", "absent")[2], "")
            self.assertEqual(self.invoke(command, "--agent", "oracle", "--json")[2], "")
        listing = self.invoke("list")[1]
        self.assertIn("DECLARED", listing)
        self.assertIn("yes", listing)
        self.assertIn("2026-09-14 10:34:56", listing)
        self.assertIn("3,820,007", self.invoke("list", "--sort", "tokens")[1])
        self.assertIn("3,820,000", self.invoke("stats")[1])
        self.assertNotIn("Tasks ranked", self.invoke("stats", "--task", "organ-task")[1])
        full = self.data("stats", "--task", "organ-task")
        self.assertEqual(
            self.data("stats", "--task", "organ-task", "--limit", "0"),
            {**full, "task_rankings": []},
        )
        self.assertEqual(full["attempts"], 1)

    def test_prune_interruption_restores_untouched_jobs(self):
        self.init_git()
        first, second = ".local/smokes/first", ".local/smokes/second"
        self.smoke(first)
        self.smoke(second)
        self.write(harbor.SMOKE_JOBS, jobs=[first, second])
        selection = ("prune", "--job", first, "--job", second)
        report = self.data(*selection)
        self.assertTrue(all(not row["protected_reasons"] for row in report["candidates"]))
        unlink = Path.unlink

        def fail_inside_first_job(path, *args, **kwargs):
            if any(part.startswith(".med-prune-") for part in path.parts) and "first" in path.parts:
                raise OSError("fixture interruption")
            return unlink(path, *args, **kwargs)

        with patch.object(Path, "unlink", new=fail_inside_first_job):
            status, _, error = self.invoke(*selection, "--apply", report["plan_sha256"])
        self.assertEqual(status, 1)
        self.assertIn("Prune interrupted", error)
        self.assertTrue((self.root / second / "result.json").is_file())
        self.assertEqual(
            len(list(self.root.glob(".local/smokes/.med-prune-*/first/result.json"))), 1
        )
