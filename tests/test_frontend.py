"""Selected renderers reject their own drift without inheriting catalogue freshness."""

import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from frontend_fixture import install_frontend

from tb3_medical import storage
from tb3_medical.errors import MedicalError
from tb3_medical.presentation import frontend


class FrontendTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        install_frontend(self.root)
        self.manifest = self.root / frontend.BUILD_DIR / "manifest.json"

    def pin(self, entry, names=(), directories=(), outputs=()):
        receipt = json.loads(self.manifest.read_text())
        build = receipt["entries"][entry]
        build["inputs"].update({name: storage.sha(self.root / name) for name in names})
        build["directories"].update(
            {name: frontend.directory_files(self.root, name) for name in directories}
        )
        build["outputs"].update(
            {name: storage.sha(self.manifest.parent / name) for name in outputs}
        )
        self.manifest.write_text(json.dumps(receipt))

    def test_missing_or_legacy_build_has_actionable_error(self):
        for receipt in ({"schema_version": 1, "inputs": frontend.input_hashes(self.root)}, {}):
            self.manifest.write_text(json.dumps(receipt))
            with self.assertRaisesRegex(MedicalError, "npm run frontend:build"):
                frontend.assets(self.root, "overview")
        self.manifest.unlink()
        with self.assertRaisesRegex(MedicalError, "npm run frontend:build"):
            frontend.assets(self.root, "overview")

    def test_unrelated_code_assets_and_stories_do_not_invalidate_selected_entries(self):
        identities = {entry: frontend.identity(self.root, entry) for entry in frontend.ENTRIES}
        for name in (
            "presentation/frontend/unimported.ts",
            "presentation/task-explorer/cardiac-material/source.json",
            "presentation/assets/teaching-fixtures/new/route.json",
            "groups/test/presentation/stories/new.story.md",
            "presentation/external-tasks/stories/new.story.md",
        ):
            path = self.root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text("New unrelated source")
        for entry, identity in identities.items():
            self.assertEqual(frontend.identity(self.root, entry), identity)

    def test_shared_inputs_invalidate_every_entry(self):
        for name in frontend.SHARED_INPUTS:
            with self.subTest(name=name):
                path = self.root / name
                before = path.read_bytes()
                path.write_text("Changed shared build input")
                for entry in frontend.ENTRIES:
                    with self.assertRaisesRegex(MedicalError, "stale"):
                        frontend.assets(self.root, entry)
                path.write_bytes(before)

    def test_selected_transitive_source_change_and_deletion_are_rejected(self):
        for name in ("module.ts", "style.css", "record.json", "image.png"):
            path = self.root / "presentation/frontend" / name
            path.write_text("original")
            self.pin("restoration-export", [str(path.relative_to(self.root))])
            frontend.assets(self.root, "restoration-export")
            for changed in (True, False):
                if changed:
                    path.write_text("changed")
                else:
                    path.unlink()
                with self.assertRaisesRegex(MedicalError, "stale"):
                    frontend.assets(self.root, "restoration-export")
                frontend.assets(self.root, "overview")
            path.write_text("original")

    def test_glob_membership_including_empty_directories_is_scoped(self):
        folder = "presentation/task-explorer/images"
        self.pin("explorer", directories=[folder])
        path = self.root / folder / "nested/new.png"
        path.parent.mkdir(parents=True)
        path.write_text("new glob match")
        with self.assertRaisesRegex(MedicalError, "stale"):
            frontend.assets(self.root, "explorer")
        frontend.assets(self.root, "restoration-export")
        self.pin("explorer", names=[str(path.relative_to(self.root))], directories=[folder])
        frontend.assets(self.root, "explorer")
        path.unlink()
        with self.assertRaisesRegex(MedicalError, "stale"):
            frontend.assets(self.root, "explorer")

    def test_every_emitted_output_is_checked(self):
        for name in ("overview.css", "lazy.js"):
            path = self.manifest.parent / name
            path.write_text("original output")
            self.pin("overview", outputs=[name])
            original = frontend.identity(self.root, "overview")
            path.write_text("altered output")
            with self.assertRaisesRegex(MedicalError, "stale"):
                frontend.assets(self.root, "overview")
            frontend.assets(self.root, "restoration-export")
            path.write_text("original output")
            self.assertEqual(frontend.identity(self.root, "overview"), original)

    def test_incomplete_or_unsafe_entry_receipts_fail_closed(self):
        original = self.manifest.read_text()
        for inputs in ({}, {"../outside": "f" * 64}, {"package.json": "not-a-hash"}):
            receipt = json.loads(original)
            receipt["entries"]["overview"]["inputs"] = inputs
            self.manifest.write_text(json.dumps(receipt))
            with self.assertRaises(MedicalError):
                frontend.assets(self.root, "overview")

    def test_full_catalogue_validation_is_independent_of_build_input_scope(self):
        names = (
            "groups/a/presentation/stories/a.story.md",
            "groups/b/presentation/stories/b.story.md",
            "presentation/external-tasks/stories/c.story.md",
            "presentation/external-tasks/stories/nested/draft.story.md",
        )
        for name in names:
            path = self.root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text("story")
        with (
            patch("pathlib.Path.cwd", return_value=self.root),
            patch("builtins.print"),
            patch("tb3_medical.explainers.stories.compile_story") as compile_story,
        ):
            frontend.main(["--validate-stories", "--build-snapshot"])
            self.assertEqual(
                {
                    call.args[1].relative_to(self.root).as_posix()
                    for call in compile_story.call_args_list
                },
                set(names[:3]),
            )
            compile_story.side_effect = ValueError("Invalid unselected story")
            with self.assertRaisesRegex(ValueError, "Invalid unselected"):
                frontend.main(["--validate-stories", "--build-snapshot"])


if __name__ == "__main__":
    unittest.main()
