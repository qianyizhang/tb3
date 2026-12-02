"""Batch receipts reject stale/tampered output and retain the first launch failure."""

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from frontend_fixture import install_frontend

from tb3_medical import frontend, storage
from tb3_medical import story_batches as batches
from tb3_medical.errors import MedicalError
from tb3_medical.explainers.compiler import CompiledStory


class StoryBatchTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name).resolve()
        self.output = self.root / "batch"
        self.output.mkdir()
        (self.root / "source.md").write_text("Original source")
        manifest = self.root / frontend.BUILD_DIR / "manifest.json"
        manifest.parent.mkdir(parents=True)
        manifest.write_text("{}")
        self.dependencies = {"source.md": storage.sha(self.root / "source.md")}
        self.batch = batches.Batch(
            entries=tuple(
                batches.BatchEntry(
                    entry_id=name,
                    story_id=name,
                    recipe="multiscale-v1",
                    frames=120,
                    fps=24,
                    dependencies=self.dependencies,
                )
                for name in ("first", "second")
            ),
            stills_only=True,
            frontend_inputs=self.dependencies,
            frontend_manifest_sha256=storage.sha(manifest),
            dependencies=self.dependencies,
        )
        storage.write_new(self.output / "batch.json", self.batch.model_dump(mode="json"))
        patcher = patch.object(
            frontend,
            "input_hashes",
            side_effect=lambda root: {"source.md": storage.sha(root / "source.md")},
        )
        patcher.start()
        self.addCleanup(patcher.stop)

    def export_fixture(self):
        for entry in self.batch.entries:
            folder = self.output / entry.story_id
            folder.mkdir()
            for name in batches.REQUIRED_OUTPUTS:
                (folder / name).write_text("Synthetic artifact")
            (folder / "plan.json").write_text(
                json.dumps({"schema": 2, "id": entry.story_id, "dependencies": self.dependencies})
            )
            receipt = {
                "schema": self.batch.schema_version,
                "story": entry.story_id,
                "dependencies": self.dependencies,
                "frontend_manifest_sha256": self.batch.frontend_manifest_sha256,
                "errors": [],
                "outputs": {
                    name: {
                        "sha256": storage.sha(folder / name),
                        "bytes": (folder / name).stat().st_size,
                    }
                    for name in batches.REQUIRED_OUTPUTS
                },
            }
            if self.batch.schema_version == 2:
                receipt.update(
                    frontend_entry=entry.frontend_entry,
                    frontend_build=self.batch.frontend_entries[entry.frontend_entry].model_dump(
                        mode="json"
                    ),
                    exporter_dependencies=batches.export_context(self.root)[
                        "exporter_dependencies"
                    ],
                )
            storage.write_new(folder / "receipt.json", receipt)

    def use_scoped_batch(self):
        install_frontend(self.root)
        for name in batches.EXPORT_SOURCES:
            target = self.root / name
            if not target.exists():
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_text("fixture")
        entries = tuple(
            entry.model_copy(update={"frontend_entry": renderer})
            for entry, renderer in zip(
                self.batch.entries, ("restoration-export", "native-trace-export"), strict=True
            )
        )
        self.batch = batches.Batch(
            schema_version=2,
            entries=entries,
            stills_only=True,
            frontend_entries={
                entry.frontend_entry: frontend.identity(self.root, entry.frontend_entry)
                for entry in entries
            },
            frontend_manifest_sha256=storage.sha(self.root / frontend.BUILD_DIR / "manifest.json"),
            dependencies={
                **self.dependencies,
                **batches.export_context(self.root)["exporter_dependencies"],
            },
        )
        storage.atomic_write(
            self.output / "batch.json", self.batch.model_dump(mode="json", exclude_none=True)
        )

    def test_new_batches_pin_the_renderer_chosen_by_packaging(self):
        self.use_scoped_batch()
        selected = {"illustration": {"story_id": "first"}}
        plan = {
            "recipe": "native-trace-v1",
            "durationFrames": 120,
            "fps": 24,
            "dependencies": self.dependencies,
        }
        with (
            patch.object(
                batches.story_authoring,
                "entry_owner",
                return_value=(self.root / "source.md", selected),
            ),
            patch.object(
                batches.stories,
                "compile_for_export",
                return_value=CompiledStory(plan, {"family": "native-trace"}),
            ),
        ):
            batches.new(self.root, ["first"], Path("new-batch"), stills_only=True)
        saved = batches.load(self.root / "new-batch")
        self.assertEqual(saved.schema_version, 2)
        self.assertEqual(set(saved.frontend_entries), {"native-trace-export"})
        self.assertEqual(saved.entries[0].frontend_entry, "native-trace-export")
        self.assertEqual(batches.snapshot_issues(self.root, saved), [])

    def test_selected_batches_survive_unrelated_asset_changes_and_rebuilds(self):
        self.use_scoped_batch()
        self.export_fixture()
        before = (self.output / "first/receipt.json").read_bytes()
        selected_context = batches.export_context(self.root, "restoration-export")
        unrelated = self.root / "presentation/task-explorer/cardiac-material/source.json"
        unrelated.parent.mkdir(parents=True)
        unrelated.write_text("changed unrelated asset")
        self.assertTrue(batches.check(self.root, self.output)["ok"])
        manifest = self.root / frontend.BUILD_DIR / "manifest.json"
        value = storage.read_object(manifest)
        output = manifest.parent / "explorer.js"
        output.write_text("rebuilt unrelated renderer")
        value["entries"]["explorer"]["outputs"]["explorer.js"] = storage.sha(output)
        storage.atomic_write(manifest, value)
        current = batches.export_context(self.root, "restoration-export")
        self.assertNotEqual(
            current["frontend_manifest_sha256"], selected_context["frontend_manifest_sha256"]
        )
        self.assertEqual(current["frontend_build"], selected_context["frontend_build"])
        self.assertTrue(batches.check(self.root, self.output)["ok"])
        self.assertEqual(before, (self.output / "first/receipt.json").read_bytes())

    def test_scoped_receipts_cannot_drop_or_substitute_their_evidence_pins(self):
        self.use_scoped_batch()
        self.export_fixture()
        path = self.output / "first/receipt.json"
        original = storage.read_object(path)
        for field in ("frontend_entry", "frontend_build", "exporter_dependencies"):
            value = dict(original)
            del value[field]
            storage.atomic_write(path, value)
            self.assertFalse(batches.check(self.root, self.output)["ok"])
        for field, value in (
            ("schema", 1),
            (
                "exporter_dependencies",
                {
                    batches.EXPORT_SOURCES[0]: original["exporter_dependencies"][
                        batches.EXPORT_SOURCES[0]
                    ]
                },
            ),
            ("frontend_entry", "native-trace-export"),
            (
                "frontend_build",
                self.batch.frontend_entries["native-trace-export"].model_dump(mode="json"),
            ),
        ):
            storage.atomic_write(path, dict(original, **{field: value}))
            self.assertFalse(batches.check(self.root, self.output)["ok"])
        storage.atomic_write(path, original)
        self.assertTrue(batches.check(self.root, self.output)["ok"])
        (self.root / frontend.BUILD_DIR / "native-trace-export.js").unlink()
        self.assertFalse(batches.check(self.root, self.output)["ok"])

    def test_selected_frontend_drift_stops_the_next_launch(self):
        self.use_scoped_batch()

        def change_selected(command, **kwargs):
            (self.root / "presentation/frontend/restoration-export.tsx").write_text("changed")
            return subprocess.CompletedProcess(command, 0)

        with patch.object(subprocess, "run", side_effect=change_selected) as launch:
            with self.assertRaisesRegex(MedicalError, "Source changed during batch"):
                batches.run(self.root, self.output)
            self.assertEqual(launch.call_count, 1)

    def test_verified_bytes_do_not_assign_visual_acceptance(self):
        self.export_fixture()
        result = batches.check(self.root, self.output)
        self.assertTrue(result["ok"], result["issues"])
        self.assertEqual(result["visual_review"], "pending")
        (self.output / "first/captions.vtt").write_text("Changed output")
        changed = batches.check(self.root, self.output)
        self.assertFalse(changed["ok"])
        self.assertTrue(any("fingerprint" in issue for issue in changed["issues"]))

    def test_current_source_drift_does_not_rewrite_historical_receipts(self):
        self.export_fixture()
        before = (self.output / "first/receipt.json").read_bytes()
        (self.root / "source.md").write_text("Revised source")
        result = batches.check(self.root, self.output)
        self.assertFalse(result["ok"])
        self.assertTrue(any("Source changed" in issue for issue in result["issues"]))
        self.assertEqual(before, (self.output / "first/receipt.json").read_bytes())

    def test_first_browser_failure_stops_batch_and_cannot_be_retried_in_place(self):
        def fail(command, *, cwd, stdout, stderr, env):
            self.assertEqual(env["TB3_PYTHON"], sys.executable)
            stdout.write("browserType.launch: registration failed\n")
            return subprocess.CompletedProcess(command, 1)

        with patch.object(subprocess, "run", side_effect=fail) as launch:
            with self.assertRaisesRegex(MedicalError, "browser_startup_failed"):
                batches.run(self.root, self.output)
            self.assertEqual(launch.call_count, 1)
        saved = storage.read_object(self.output / "execution.json")
        self.assertFalse(saved["ok"])
        self.assertEqual(len(saved["exports"]), 1)
        self.assertTrue((self.output / "first.log").is_file())
        with self.assertRaisesRegex(MedicalError, "already attempted"):
            batches.run(self.root, self.output)

    def test_source_change_after_one_export_prevents_the_next_launch(self):
        def change_source(command, *, cwd, stdout, stderr, env):
            (self.root / "source.md").write_text("Changed while exporter was running")
            return subprocess.CompletedProcess(command, 0)

        with patch.object(subprocess, "run", side_effect=change_source) as launch:
            with self.assertRaisesRegex(MedicalError, "Source changed during batch"):
                batches.run(self.root, self.output)
            self.assertEqual(launch.call_count, 1)
        saved = storage.read_object(self.output / "execution.json")
        self.assertFalse(saved["ok"])
        self.assertEqual(len(saved["exports"]), 1)

    def test_missing_required_output_and_unsafe_receipt_path_fail(self):
        self.export_fixture()
        path = self.output / "first/receipt.json"
        receipt = storage.read_object(path)
        del receipt["outputs"]["transcript.md"]
        storage.atomic_write(path, receipt)
        self.assertFalse(batches.check(self.root, self.output)["ok"])
        receipt["outputs"]["transcript.md"] = {
            "sha256": storage.sha(path.parent / "transcript.md"),
            "bytes": (path.parent / "transcript.md").stat().st_size,
        }
        receipt["outputs"]["../outside"] = {"sha256": "x", "bytes": 0}
        storage.atomic_write(path, receipt)
        self.assertTrue(
            any(
                "unsafe output" in issue
                for issue in batches.check(self.root, self.output)["issues"]
            )
        )

    def test_real_exporter_receipt_preserves_all_producer_metadata(self):
        source = Path(__file__).parent / "fixtures/story-export-receipt.json"
        raw = json.loads(source.read_text())
        receipt = batches.read_receipt(source)
        self.assertEqual(receipt.model_dump(mode="json", by_alias=True, exclude_unset=True), raw)
        self.assertEqual(receipt.story, "rigid-correspondence")

    def test_malformed_receipts_fail_at_ingress(self):
        import copy

        self.export_fixture()
        path = self.output / "first/receipt.json"
        original = storage.read_object(path)
        for outputs in ([], None, "bad", {"first.png": None}, {"first.png": []}):
            receipt = dict(original, outputs=outputs)
            storage.atomic_write(path, receipt)
            result = batches.check(self.root, self.output)
            self.assertFalse(result["ok"])
            self.assertTrue(any("validation error" in issue for issue in result["issues"]))
        for field in (
            "schema",
            "story",
            "dependencies",
            "frontend_manifest_sha256",
            "errors",
            "outputs",
        ):
            receipt = dict(original)
            del receipt[field]
            storage.atomic_write(path, receipt)
            self.assertFalse(batches.check(self.root, self.output)["ok"])
        for size in (True, -1, "10", 1.5):
            receipt = copy.deepcopy(original)
            receipt["outputs"]["first.png"]["bytes"] = size
            storage.atomic_write(path, receipt)
            self.assertFalse(batches.check(self.root, self.output)["ok"])
        for name in ("../outside", "/tmp/x", "..", ".", "", "a\\b", "C:foo", "bad\0name"):
            receipt = copy.deepcopy(original)
            receipt["outputs"][name] = {"sha256": "f" * 64, "bytes": 0}
            storage.atomic_write(path, receipt)
            result = batches.check(self.root, self.output)
            self.assertTrue(any("unsafe output name" in issue for issue in result["issues"]))
        for field, value in (
            ("schema", True),
            ("schema", "1"),
            ("errors", [False]),
            ("frontend_manifest_sha256", "not-a-hash"),
            ("dependencies", {"x": "bad"}),
        ):
            storage.atomic_write(path, dict(original, **{field: value}))
            self.assertFalse(batches.check(self.root, self.output)["ok"])

    def test_wrong_identity_errors_missing_files_and_symlinks_remain_failures(self):
        self.export_fixture()
        path = self.output / "first/receipt.json"
        original = storage.read_object(path)
        for key, value in (
            ("story", "wrong"),
            ("dependencies", {}),
            ("errors", ["retained capture failure"]),
            ("frontend_manifest_sha256", "f" * 64),
        ):
            storage.atomic_write(path, dict(original, **{key: value}))
            self.assertFalse(batches.check(self.root, self.output)["ok"])
        storage.atomic_write(path, original)
        artifact = path.parent / "first.png"
        artifact.unlink()
        self.assertFalse(batches.check(self.root, self.output)["ok"])
        artifact.symlink_to(path.parent / "poster.png")
        result = batches.check(self.root, self.output)
        self.assertTrue(any("symlink" in issue for issue in result["issues"]))

    def test_decode_checks_dimensions_timing_and_decoder_failure(self):
        stream = {
            "codec_name": "h264",
            "width": 1280,
            "height": 720,
            "nb_read_frames": "120",
            "r_frame_rate": "24/1",
        }
        entry = self.batch.entries[0]

        def probe(command, **kwargs):
            return subprocess.CompletedProcess(command, 0, json.dumps({"streams": [stream]}))

        with patch.object(subprocess, "run", side_effect=probe):
            batches._decode(self.output / "video.mp4", entry)
        for key, value in (
            ("codec_name", "vp9"),
            ("width", 640),
            ("height", 360),
            ("nb_read_frames", "119"),
            ("r_frame_rate", "25/1"),
        ):
            invalid = {**stream, key: value}
            with (
                self.subTest(key=key),
                patch.object(
                    subprocess,
                    "run",
                    return_value=subprocess.CompletedProcess(
                        [], 0, json.dumps({"streams": [invalid]})
                    ),
                ),
            ):
                with self.assertRaises(ValueError):
                    batches._decode(self.output / "video.mp4", entry)
        with patch.object(
            subprocess,
            "run",
            side_effect=[
                subprocess.CompletedProcess([], 0, json.dumps({"streams": [stream]})),
                subprocess.CalledProcessError(1, "ffmpeg"),
            ],
        ):
            with self.assertRaises(subprocess.CalledProcessError):
                batches._decode(self.output / "video.mp4", entry)
