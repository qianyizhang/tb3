"""Offline regressions for the supported daily workflow; no model or Docker jobs."""

import copy
import json
import os
import subprocess
import tempfile
import tomllib
import unittest
from pathlib import Path
from unittest.mock import patch

from frontend_fixture import install_frontend
from harbor_fixture import fake_harbor

from tb3_medical import core as c
from tb3_medical import packaging, storage
from tb3_medical.errors import MedicalError
from tb3_medical.experiments import controls, tasks
from tb3_medical.presentation import site as presentation
from tb3_medical.runs import execute


class MedicalTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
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
        (self.root / "proof.txt").write_text("review proof")

    def test_new_solver_pins_runtime_and_freezes_preflight(self):
        task = tasks.task_validate(self.root, "study")
        dockerfile = (task.directory / "environment/Dockerfile").read_text()
        self.assertTrue(dockerfile.startswith("FROM tb3-longitudinal-runtime:codex-0.180.0\n"))
        self.assertIn("COPY --chmod=755 codex_preflight.py /usr/local/bin/codex", dockerfile)
        self.assertIn("environment/codex_preflight.py", task.file_hashes)
        config = tomllib.loads((task.directory / "task.toml").read_text())
        self.assertEqual(config["agent"]["timeout_sec"], 3600)
        self.assertEqual(config["artifacts"], ["/app/answer"])
        self.assertIn("mkdir -p /app/answer", dockerfile)
        compose = task.directory / "environment/docker-compose.yaml"
        self.assertIn("init: true", compose.read_text())
        self.assertIn("environment/docker-compose.yaml", task.file_hashes)
        self.assertIn("tests/docker-compose.yaml", task.file_hashes)
        self.assertEqual(
            (task.directory / "tests/docker-compose.yaml").read_text(), compose.read_text()
        )

    def test_validated_task_names_resolved_inputs(self):
        validated = tasks.task_validate(self.root, "study")
        self.assertEqual(validated.experiment["id"], "study")
        self.assertEqual(validated.case["id"], "default")
        self.assertEqual(
            validated.directory, (self.root / "groups/g/experiments/study/task").resolve()
        )
        self.assertEqual(validated.file_hashes, tasks.task_files(validated.directory))

    def test_projection_uses_loaded_records_without_mutating_them(self):
        loaded = c.load(self.root)
        loaded["study"]["scientific_extension"] = {"axes": ["x", "y", "z"]}
        pending = {
            "id": "pending-review",
            "kind": "review",
            "experiment_id": "study",
            "assessment": "usable",
            "reason": "Scoped review",
            "scope": "Synthetic fixture",
            "resolves": [],
        }
        before = copy.deepcopy(loaded)
        before_pending = copy.deepcopy(pending)
        with patch.object(c, "load", side_effect=AssertionError("Projection reloaded records")):
            projected = c.project_records(loaded, pending_review=pending)
        self.assertEqual(projected["study"]["current"]["assessment"], "usable")
        self.assertEqual(projected["study"]["scientific_extension"], {"axes": ["x", "y", "z"]})
        self.assertEqual(loaded, before)
        self.assertEqual(pending, before_pending)

    def test_explicit_record_locations_ignore_task_payload_and_reads_never_hash(self):
        task = self.root / "groups/g/experiments/study/task"
        (task / "misleading.json").write_text("{invalid payload")
        with patch.object(storage, "sha", side_effect=AssertionError("Inspection hashed input")):
            self.assertEqual(c.validate(self.root)["records"], 2)
            self.assertFalse(c.projection(self.root)["study"]["current"]["attention"])
        (self.root / "groups/g/experiments/study/attempts").mkdir()
        storage.write_new(
            self.root / "groups/g/experiments/study/attempts/bad.json",
            {"schema_version": 2, "kind": "attempt", "id": "bad"},
        )
        with self.assertRaisesRegex(MedicalError, "missing"):
            c.validate(self.root)

    def test_discussion_artifacts_are_separate_from_retained_records(self):
        discussions = self.root / "discussions"
        discussions.mkdir()
        (discussions / "draft.json").write_text("{unfinished local artifact")
        (discussions / "outputs").mkdir()
        (discussions / "outputs/result.json").write_text("{raw output")
        storage.write_new(
            discussions / "records/decision.json",
            {
                "schema_version": 2,
                "kind": "discussion",
                "id": "discussion-decision",
                "title": "Retained decision",
            },
        )
        self.assertEqual(c.validate(self.root)["records"], 3)
        self.assertIn("discussion-decision", c.load(self.root))
        (discussions / "records/decision.json").write_text("{}")
        with self.assertRaises(MedicalError):
            c.load(self.root)

    def test_recommendation_does_not_overwrite_accepted_decision(self):
        c.add_idea(self.root, "g", "idea", "Idea", "Question", "codex://source")
        c.decide(self.root, "idea", "selected", "Accepted", "user", "codex://source")
        c.decide(self.root, "idea", "dropped", "Suggestion", "assistant", "codex://source")
        self.assertEqual(c.projection(self.root)["idea"]["current"]["idea_state"], "selected")
        self.assertEqual(c.lookup(self.root, "idea")["idea_state"], "exploring")

    def test_experiment_issue_reaches_summaries_and_scoped_reassessment_clears_attention(self):
        storage.write_new(
            self.root / "groups/g/findings/f.json",
            {
                "schema_version": 2,
                "kind": "finding",
                "id": "f",
                "group_id": "g",
                "claim": "Scoped result",
                "experiment_ids": ["study"],
            },
        )
        storage.write_new(
            self.root / "exports/records/export.json",
            {
                "schema_version": 2,
                "kind": "export",
                "id": "export",
                "experiment_ids": ["study"],
                "submission_status": "draft",
            },
        )
        issue = c.issue(self.root, ["study"], "Scorer bug", ["proof.txt"], "assistant")
        for key in ("study", "g", "f", "export"):
            self.assertTrue(c.projection(self.root)[key]["current"]["attention"])
        controls.review(
            self.root,
            "study",
            "invalidated",
            "Withdraw old conclusion",
            "Old claim",
            ["proof.txt"],
            "assistant",
            [issue["id"]],
        )
        state = c.projection(self.root)
        self.assertFalse(state["study"]["current"]["attention"])
        self.assertEqual(state["export"]["current"]["review_flags"][0]["assessment"], "invalidated")
        controls.review(
            self.root,
            "study",
            "usable",
            "Narrower conclusion survives",
            "Corrected scope",
            [],
            "assistant",
        )
        self.assertEqual(c.projection(self.root)["study"]["current"]["assessment"], "usable")
        self.assertEqual(sum(r["kind"] == "review" for r in c.load(self.root).values()), 2)

    def test_issue_flags_comparison_reusing_an_earlier_attempt(self):
        tasks.new(self.root, "g", "comparison", "Comparison")
        storage.write_new(
            self.root / "groups/g/experiments/study/attempts/a.json",
            {
                "schema_version": 2,
                "kind": "attempt",
                "id": "a",
                "group_id": "g",
                "experiment_id": "study",
            },
        )
        storage.write_new(
            self.root / "groups/g/experiments/comparison/evaluations/e.json",
            {
                "schema_version": 2,
                "kind": "evaluation",
                "id": "e",
                "experiment_id": "comparison",
                "attempt_id": "a",
                "execution_state": "completed",
                "outcome": "fail",
            },
        )
        issue = c.issue(self.root, ["a"], "Reference defect", [], "assistant")
        self.assertEqual(issue["experiment_ids"], ["comparison", "study"])
        self.assertTrue(c.projection(self.root)["comparison"]["current"]["attention"])

    def run_fake(self, agent="oracle", **kwargs):
        return execute.run(self.root, "study", agent, "fake-harbor", **kwargs)

    def test_local_records_reappear_when_their_experiment_returns(self):
        row = {
            "schema_version": 2,
            "kind": "attempt",
            "id": "attempt-local",
            "group_id": "g",
            "experiment_id": "study",
        }
        local = c.local_run_path(self.root, row)
        storage.write_new(local, row)
        original = local.read_bytes()
        self.assertIn(row["id"], c.load(self.root))

        experiment = self.root / "groups/g/experiments/study/experiment.toml"
        saved = experiment.rename(self.root / "study.toml")
        self.assertNotIn(row["id"], c.load(self.root))
        c.validate(self.root)
        self.assertEqual(local.read_bytes(), original)
        saved.rename(experiment)
        self.assertIn(row["id"], c.load(self.root))

    def test_run_records_stay_local_until_explicitly_retained(self):
        with (
            patch.object(execute, "harbor_checksum", return_value="a" * 64),
            patch.object(execute, "run_harbor", side_effect=fake_harbor),
        ):
            receipt = self.run_fake()
        attempt_id = receipt["attempt_id"]
        run_records = {
            identity: Path(row["record_path"])
            for identity, row in c.load(self.root).items()
            if row["kind"] in {"attempt", "evaluation", "freeze"}
        }
        local = Path(".local/run-records/study")
        study = Path("groups/g/experiments/study")
        self.assertEqual(len(run_records), 4)
        self.assertTrue(all(path.is_relative_to(local) for path in run_records.values()))
        self.assertFalse((self.root / study / "attempts").exists())
        self.assertEqual(c.projection(self.root)[attempt_id]["current"]["outcome"], "pass")

        retained = execute.retain(self.root, [attempt_id])
        self.assertEqual(
            set(retained["records"]),
            {str(study / path.relative_to(local)) for path in run_records.values()},
        )
        self.assertEqual(execute.retain(self.root, [attempt_id])["records"], [])
        for identity, path in run_records.items():
            target = self.root / c.lookup(self.root, identity)["record_path"]
            self.assertEqual(target.read_bytes(), (self.root / path).read_bytes())

        attempt_path = self.root / c.lookup(self.root, attempt_id)["record_path"]
        saved = attempt_path.read_bytes()
        attempt_path.write_bytes(saved + b"\n")
        with self.assertRaisesRegex(MedicalError, "Duplicate record ID"):
            c.load(self.root)
        attempt_path.write_bytes(saved)
        (self.root / local).rename(self.root / "saved-local-records")
        self.assertEqual(c.projection(self.root)[attempt_id]["current"]["outcome"], "pass")
        c.validate(self.root)

    def test_diagnostic_then_controls_then_explicit_qualification(self):
        with (
            patch.object(execute, "harbor_checksum", return_value="a" * 64),
            patch.object(execute, "run_harbor", side_effect=fake_harbor) as launch,
        ):
            with self.assertRaises(MedicalError):
                self.run_fake("codex", model="test/model")
            self.assertFalse(launch.called)
            diagnostic = self.run_fake("codex", model="test/model", diagnostic=True)
            with self.assertRaises(MedicalError):
                controls.qualify_attempt(self.root, "study", diagnostic["attempt_id"])
            self.run_fake("oracle")
            self.run_fake("nop")
            qualified = controls.qualify_attempt(self.root, "study", diagnostic["attempt_id"])
            review = controls.review(
                self.root,
                "study",
                "usable",
                "Exact controls",
                "Diagnostic condition",
                [],
                "assistant",
                eligible_attempts=[qualified],
            )
            self.assertEqual(review["eligible_attempts"][0]["attempt_id"], diagnostic["attempt_id"])
            normal = self.run_fake("codex", model="test/model")
            self.assertNotEqual(normal["attempt_id"], diagnostic["attempt_id"])
        self.assertTrue(c.lookup(self.root, diagnostic["attempt_id"])["diagnostic"])

    def test_interruption_and_batch_collection_keep_attempt_identity(self):
        def interrupted(argv, **kwargs):
            fake_harbor(argv, **kwargs)
            raise KeyboardInterrupt()

        with (
            patch.object(execute, "harbor_checksum", return_value="a" * 64),
            patch.object(execute, "run_harbor", side_effect=interrupted),
        ):
            with self.assertRaises(KeyboardInterrupt):
                self.run_fake()
        attempt = next(r for r in c.load(self.root).values() if r["kind"] == "attempt")
        self.assertEqual(
            c.projection(self.root)[attempt["id"]]["current"]["execution_state"], "interrupted"
        )
        managed = str(Path(attempt["execution_path"]).parent / "job/trial/result.json")
        storage.write_new(
            self.root / ".local/independent/trial/result.json", storage.read(self.root / managed)
        )
        first, second = execute.collect(
            self.root, "study", [managed, ".local/independent/trial/result.json"]
        )
        self.assertEqual(first["attempt_id"], attempt["id"])
        self.assertNotEqual(first["attempt_id"], second["attempt_id"])
        self.assertTrue(first["freeze_checksum_verified"])
        self.assertFalse(second["freeze_checksum_verified"])

    def test_partial_collect_preserves_terminal_launcher_state(self):
        def interrupted(argv, **kwargs):
            fake_harbor(argv, **kwargs)
            path = Path(argv[-1]).parent / "job/trial/result.json"
            payload = storage.read(path)
            payload["finished_at"] = None
            storage.atomic_write(path, payload)
            raise KeyboardInterrupt()

        with (
            patch.object(execute, "harbor_checksum", return_value="a" * 64),
            patch.object(execute, "run_harbor", side_effect=interrupted),
        ):
            with self.assertRaises(KeyboardInterrupt):
                self.run_fake()
        attempt = next(r for r in c.load(self.root).values() if r["kind"] == "attempt")
        path = Path(attempt["execution_path"]).parent / "job/trial/result.json"
        result = execute.collect(self.root, "study", [str(path)])[0]
        self.assertTrue(result["partial"])
        self.assertEqual(result["outcome"], "no_verdict")
        self.assertEqual(
            c.projection(self.root)[attempt["id"]]["current"]["execution_state"], "interrupted"
        )

    def test_collection_during_run_appends_binding_without_new_attempt(self):
        early = []

        def collect_running(argv, **kwargs):
            result = fake_harbor(argv, **kwargs)
            source = str((Path(argv[-1]).parent / "job/trial/result.json").relative_to(self.root))
            early.extend(execute.collect(self.root, "study", [source]))
            return result

        with (
            patch.object(execute, "harbor_checksum", return_value="a" * 64),
            patch.object(execute, "run_harbor", side_effect=collect_running),
        ):
            receipt = self.run_fake()
        final = c.lookup(self.root, receipt["collected"][0])
        self.assertFalse(early[0]["freeze_checksum_verified"])
        self.assertTrue(final["freeze_checksum_verified"])
        self.assertNotEqual(early[0]["id"], final["id"])
        self.assertEqual(early[0]["attempt_id"], final["attempt_id"])

    def test_partial_collection_appends_and_scrubs_secrets(self):
        source = ".local/job/trial/result.json"
        trial = {
            "task_name": "demo",
            "trial_name": "trial",
            "config": {"agent": {"name": "oracle", "env": {"SECRET": "never-retain"}}},
            "finished_at": None,
        }
        storage.write_new(self.root / source, trial)
        first = execute.collect(self.root, "study", [source])[0]
        self.assertTrue(first["partial"])
        self.assertNotIn("never-retain", json.dumps(first))
        trial["finished_at"] = "2026-09-20T10:00:00Z"
        storage.atomic_write(self.root / source, trial)
        second = execute.collect(self.root, "study", [source])[0]
        self.assertEqual(first["attempt_id"], second["attempt_id"])
        self.assertNotEqual(first["id"], second["id"])
        self.assertEqual(execute.collect(self.root, "study", [source])[0]["id"], second["id"])

    def test_return_to_prior_result_appends_observation_without_replacing_history(self):
        source = ".local/job/trial/result.json"
        partial = {"task_name": "demo", "config": {}, "finished_at": None}
        storage.write_new(self.root / source, partial)
        with patch.object(c, "now", return_value="2026-09-24T00:00:00Z"):
            first = execute.collect(self.root, "study", [source])[0]
        path = self.root / ".local/run-records/study/evaluations" / (first["id"] + ".json")
        original = path.read_bytes()
        storage.atomic_write(self.root / source, {**partial, "finished_at": "2026-09-24T00:00:01Z"})
        with patch.object(c, "now", return_value="2026-09-24T00:00:02Z"):
            second = execute.collect(self.root, "study", [source])[0]
        storage.atomic_write(self.root / source, partial)
        with patch.object(c, "now", return_value="2026-09-24T00:00:03Z"):
            third = execute.collect(self.root, "study", [source])[0]
        self.assertEqual(len({row["id"] for row in (first, second, third)}), 3)
        self.assertEqual(
            {row["attempt_id"] for row in (first, second, third)}, {first["attempt_id"]}
        )
        self.assertEqual(first["evidence_sha256"], third["evidence_sha256"])
        self.assertEqual(execute.collect(self.root, "study", [source])[0]["id"], third["id"])
        self.assertEqual(path.read_bytes(), original)
        current = c.projection(self.root)[first["attempt_id"]]["current"]
        self.assertEqual(current["execution_state"], "planned")
        self.assertTrue(current["partial"])

    def test_selected_freeze_detects_change_and_restores_missing_snapshot(self):
        import shutil

        frozen = tasks.freeze(self.root, "study")
        shutil.rmtree(self.root / frozen["snapshot_path"])
        snapshot = tasks.restore_freeze(self.root, frozen)
        self.assertEqual(tasks.task_files(snapshot), frozen["files"])
        (snapshot / "instruction.md").write_text("Changed task")
        with self.assertRaises(MedicalError):
            tasks.restore_freeze(self.root, frozen)

    def test_freeze_rejects_added_public_files_without_rewriting_snapshot(self):
        frozen = tasks.freeze(self.root, "study")
        snapshot = self.root / frozen["snapshot_path"]
        before = tasks.task_files(snapshot)
        (snapshot / "patient-hint.txt").write_text("Unexpected extra solver input")
        with self.assertRaises(MedicalError):
            tasks.restore_freeze(self.root, frozen)
        self.assertEqual(frozen["files"], before)
        self.assertTrue((snapshot / "patient-hint.txt").exists())

    def test_export_uses_commit_bytes_compact_recipe_and_explicit_flagged_draft(self):
        self.enterContext(
            patch.dict(
                os.environ,
                {key: value for key, value in os.environ.items() if not key.startswith("GIT_")},
                clear=True,
            )
        )
        subprocess.run(["git", "init", "-q", str(self.root)], check=True)
        subprocess.run(["git", "add", "proof.txt"], cwd=self.root, check=True)
        subprocess.run(
            [
                "git",
                "-c",
                "user.name=Test",
                "-c",
                "user.email=test@example.test",
                "commit",
                "-qm",
                "fixture",
            ],
            cwd=self.root,
            check=True,
        )
        commit = subprocess.check_output(
            ["git", "rev-parse", "HEAD"], cwd=self.root, text=True
        ).strip()
        recipe = {
            "schema_version": 2,
            "mode": "exact",
            "source_commit": commit,
            "experiment_ids": ["study"],
            "submission_status": "draft",
            "target_profile": "research",
            "remaining_gates": ["TB3 review"],
            "files": [
                {
                    "origin": "git",
                    "source": "proof.txt",
                    "destination": "proof.txt",
                    "sha256": storage.sha(self.root / "proof.txt"),
                }
            ],
        }
        (self.root / "recipe.json").write_text(json.dumps(recipe, separators=(",", ":")))
        (self.root / "proof.txt").write_text("Working tree differs")
        c.issue(self.root, ["study"], "Needs review", [], "assistant")
        with self.assertRaises(MedicalError):
            packaging.export(self.root, "recipe.json", self.root / "package")
        packaging.export(self.root, "recipe.json", self.root / "package", include_flagged=True)
        self.assertEqual((self.root / "package/proof.txt").read_text(), "review proof")
        self.assertEqual(packaging.verify(self.root / "package")["verified_files"], 1)
        self.assertEqual(
            storage.read(self.root / "package/manifest.json")["review_flags"]["study"][
                "assessment"
            ],
            "needs_review",
        )
        (self.root / "package/extra").write_text("oops")
        with self.assertRaisesRegex(MedicalError, "inventory"):
            packaging.verify(self.root / "package")
        recipe["files"][0]["source"] = "not-in-commit"
        storage.atomic_write(self.root / "missing.json", recipe)
        with self.assertRaises(subprocess.CalledProcessError):
            packaging.export(self.root, "missing.json", self.root / "missing", include_flagged=True)
        self.assertFalse((self.root / "missing").exists())

    def test_portable_rebuild_removes_local_media(self):
        (self.root / "presentation/tours/data").mkdir(parents=True)
        for name in ("index.html", "style.css", "ui.css", "story-language.js"):
            (self.root / "presentation" / name).write_text("fixture")
        install_frontend(self.root)
        (self.root / "presentation/tours/data/native-local.bin").write_bytes(b"local")
        (self.root / "groups/g/presentation").mkdir()
        (self.root / "groups/g/presentation/story.md").write_text("# Group")
        out = self.root / ".local/site"
        presentation.present(self.root, out, True)
        self.assertTrue((out / "presentation/tours/data/native-local.bin").exists())
        presentation.present(self.root, out, False)
        self.assertFalse((out / "presentation/tours/data/native-local.bin").exists())


if __name__ == "__main__":
    unittest.main()
