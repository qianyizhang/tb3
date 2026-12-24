"""Tests for the standalone public showcase build (--profile pages)."""

from __future__ import annotations

import base64
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from tb3_medical import storage
from tb3_medical.errors import MedicalError
from tb3_medical.explainers import packaging
from tb3_medical.presentation import briefs as task_briefs
from tb3_medical.presentation import catalog as task_catalog
from tb3_medical.presentation import frontend, frontend_assets, showcase, site
from tests.frontend_fixture import install_explorer

ROOT = Path(__file__).resolve().parents[1]


class PagesProfileTest(unittest.TestCase):
    def test_curated_frames_keep_the_recorded_image_identity(self) -> None:
        spec = storage.read_object(ROOT / showcase.DEFAULT_CONTENT)
        retained = storage.read_object(ROOT / "configs/artifact-policy.json")["retained_artifacts"]
        for trace in spec["traces"]:
            path = next(
                link["path"]
                for link in trace["provenance"]
                if link["path"].endswith("/native-trace.json")
            )
            manifest = storage.read_object(ROOT / path)
            self.assertEqual(manifest["id"], trace["id"])
            deliveries = {
                (item["step"], item["sha256"])
                for item in manifest["assets"]
                if item["role"] == "delivered-image"
            }
            for frame in trace["frames"]:
                record = retained[frame["image"]]
                step = int(frame["step"].removeprefix("Step "))
                self.assertIn((step, record.get("source_sha256", record["sha256"])), deliveries)

    @unittest.skipUnless(packaging._webp_available(), "requires imaging extra")
    def test_gallery_preview_keeps_the_large_view_intact(self) -> None:
        from PIL import Image

        with tempfile.TemporaryDirectory() as temp:
            source = Path(temp) / "wide.png"
            Image.new("RGB", (1600, 800)).save(source, compress_level=0)
            digest = storage.sha(source)
            preview = showcase._card_preview(source)
            self.assertIsNotNone(preview)
            self.assertEqual(storage.sha(source), digest)
            thumb = Path(temp) / "thumb.webp"
            thumb.write_bytes(preview)
            with Image.open(thumb) as decoded:
                self.assertEqual(decoded.size, (640, 320))
            self.assertIsNone(showcase._card_preview(thumb))

    def test_catalog_excludes_external_collection(self) -> None:
        full = task_catalog.collection(ROOT, task_catalog.DEFAULT_CATALOG)
        scoped = task_catalog.collection(
            ROOT,
            task_catalog.DEFAULT_CATALOG,
            exclude_collections=("presentation/external-tasks/catalog.json",),
        )
        self.assertGreater(len(full["entries"]), len(scoped["entries"]))
        self.assertTrue(scoped["entries"])
        self.assertTrue(all(e.get("repository_id") == "tb3" for e in scoped["entries"]))

    def test_source_bundle_omits_tracked_files_when_embed_false(self) -> None:
        entries = [
            {
                "sources": [
                    ["Readme", "README.md"],
                    ["Runtime", "runs/nonexistent/log.txt"],
                ]
            }
        ]
        bundled = task_briefs.source_bundle(ROOT, entries, embed=False)
        self.assertNotIn("README.md", bundled)
        self.assertIn("runs/nonexistent/log.txt", bundled)
        self.assertIn("unavailable", bundled["runs/nonexistent/log.txt"])

    def test_prepare_served_extracts_js_and_view_images(self) -> None:
        pixel = "data:image/png;base64," + base64.b64encode(b"fake-png-bytes").decode()
        data = {
            "entries": [],
            "explanation_stories": {"s1": {"id": "s1"}},
            "explainer_views": {"s1": {"family": "native-trace", "poster": pixel}},
            "local_sources": {},
        }
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            install_explorer(root)
            build = root / frontend.BUILD_DIR
            receipt = build / "manifest.json"
            manifest = json.loads(receipt.read_text())
            chunk_js = f'export const img = "{pixel}";\n'.encode()
            (build / "TaskVisual-test.mjs").write_bytes(chunk_js)
            manifest["entries"]["explorer-served"]["outputs"]["TaskVisual-test.mjs"] = storage.sha(
                build / "TaskVisual-test.mjs"
            )
            receipt.write_text(json.dumps(manifest))

            output = root / "site/task-explorer/index.html"
            projected, _ = packaging.prepare_served(
                root, output, data, extract_js_images=True, compress_images=False
            )
            written_js = (root / "site/task-explorer/assets/TaskVisual-test.mjs").read_text()
            self.assertNotIn("data:image/png;base64,", written_js)
            self.assertIn("./assets/", written_js)
            resource_url = projected["explainer_resources"]["s1"]
            resource = json.loads((output.parent / resource_url).read_text())
            self.assertNotIn("data:image/png;base64,", resource["view"]["poster"])
            self.assertTrue(resource["view"]["poster"].startswith("./assets/"))
            self.assertEqual(len(list((output.parent / "assets").glob("*.png"))), 1)

    def test_invalid_showcase_does_not_replace_a_good_build(self) -> None:
        with tempfile.TemporaryDirectory(dir=ROOT) as tmp:
            directory = Path(tmp)
            output = directory / "site"
            output.mkdir()
            marker = output / ".tb3-medical-site"
            marker.write_text("prior")
            for defect, error in (
                ("link", "Invalid showcase task link"),
                ("frames", "Missing trajectory evidence"),
                ("source", "Missing or changed local showcase figure"),
                ("trace", "trace ownership mismatch"),
            ):
                with self.subTest(defect=defect):
                    data = json.loads((ROOT / showcase.DEFAULT_CONTENT).read_text())
                    if defect == "link":
                        data["frontier"][0]["solved"]["task_id"] = "missing"
                    elif defect == "trace":
                        data["traces"][0]["task_id"] = "wrong"
                    elif defect == "source":
                        data["local_figures"] = {"missing.jpg": "wrong"}
                    else:
                        task = data["ladders"][0]["tasks"][0]
                        task.update(trace_ids=[], trajectories=[])
                    path = directory / "content.json"
                    path.write_text(json.dumps(data))
                    with self.assertRaisesRegex(MedicalError, error):
                        showcase.build(
                            ROOT,
                            output,
                            content_path=path.relative_to(ROOT),
                            local_media=defect == "source",
                        )
                    self.assertEqual(marker.read_text(), "prior")

    def test_present_pages_profile_builds_standalone_showcase(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            output = Path(temporary) / "pages"
            with (
                patch.object(
                    showcase.dataset_previews,
                    "load",
                    side_effect=AssertionError("Pages must not probe local previews"),
                ),
                patch.object(
                    frontend_assets,
                    "load_entry",
                    side_effect=lambda _r, entry: (
                        None,
                        {
                            f"{entry}.js": b"/* stub */",
                            f"{entry}.css": b"/* stub */",
                        },
                    ),
                ),
            ):
                result = site.present(ROOT, output, profile="pages")

            self.assertEqual(result["profile"], "pages")
            spec = json.loads((ROOT / showcase.DEFAULT_CONTENT).read_text())
            self.assertEqual(result["ladders"], len(spec["ladders"]))
            self.assertEqual(
                result["tasks"], sum(len(ladder["tasks"]) for ladder in spec["ladders"])
            )
            self.assertEqual(result["traces"], 5)
            self.assertEqual(result["datasets"], 22)

            # Completely decoupled from the local workbench surfaces.
            self.assertFalse((output / "records.json").exists())
            self.assertFalse((output / "task-explorer").exists())
            self.assertFalse((output / "stories").exists())

            index_html = (output / "index.html").read_text()
            self.assertIn('<script type="module" src="./assets/showcase.js"></script>', index_html)
            self.assertIn('<link rel="stylesheet" href="./assets/showcase.css" />', index_html)

            payload = json.loads((output / "data/showcase.json").read_text())
            self.assertEqual(payload["source_base_url"], showcase.DEFAULT_GITHUB_BLOB_BASE)
            self.assertEqual(len(payload["takeaways"]), 4)
            self.assertEqual(len(payload["ladders"]), len(payload["frontier"]))
            self.assertEqual(len(payload["traces"]), 5)
            self.assertEqual(len(payload["datasets"]), 22)

            dataset_ids = {d["id"] for d in payload["datasets"]}
            self.assertNotIn("dataset-medpelvis3d", dataset_ids)
            self.assertNotIn("dataset-imaging101", dataset_ids)
            self.assertNotIn("dataset-acrin-brain", dataset_ids)

            for trace in payload["traces"]:
                self.assertTrue(trace["poster_url"].startswith("./assets/"))
                self.assertTrue((output / trace["poster_url"].removeprefix("./")).is_file())
                self.assertNotIn("resource_url", trace)
                frames = trace["replay"]["frames"]
                self.assertTrue(frames)
                self.assertEqual(trace["beats_count"], len(frames))
                for frame in frames:
                    self.assertTrue((output / frame["image_url"]).is_file())
            self.assertFalse(
                set(spec["local_figures"].values())
                & {p.stem for p in (output / "assets").iterdir()}
            )
            for dataset in payload["datasets"]:
                self.assertEqual(bool(dataset["panels"]), dataset["id"] in spec["dataset_examples"])
                if "preview_url" in dataset:
                    preview = output / dataset["preview_url"]
                    full = output / next(
                        panel["image_url"]
                        for panel in dataset["panels"]
                        if panel["role"] == "input"
                    )
                    self.assertLessEqual(preview.stat().st_size, full.stat().st_size)
                for panel in dataset["panels"]:
                    self.assertTrue((output / panel["image_url"]).is_file())
            for ladder in payload["ladders"]:
                for task in ladder["tasks"]:
                    for key in ("input_image_url", "gt_image_url"):
                        self.assertTrue((output / task[key]).is_file())
                    for trajectory in task["trajectories"]:
                        for frame in trajectory["frames"]:
                            if "image_url" in frame:
                                self.assertTrue((output / frame["image_url"]).is_file())
                self.assertTrue(ladder["hero_image_url"].startswith("./assets/"))
                self.assertTrue((output / ladder["hero_image_url"].removeprefix("./")).is_file())
                self.assertTrue(ladder["title"]["en"] and ladder["title"]["zh"])
                for link in ladder["provenance"]:
                    self.assertTrue(link["url"].startswith(showcase.DEFAULT_GITHUB_BLOB_BASE))


if __name__ == "__main__":
    unittest.main()
