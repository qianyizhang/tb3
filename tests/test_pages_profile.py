"""Tests for the hosted GitHub Pages presentation profile (--profile pages)."""

from __future__ import annotations

import base64
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from tb3_medical import storage
from tb3_medical.explainers import packaging
from tb3_medical.presentation import briefs as task_briefs
from tb3_medical.presentation import catalog as task_catalog
from tb3_medical.presentation import frontend, frontend_assets, site
from tests.frontend_fixture import install_explorer

ROOT = Path(__file__).resolve().parents[1]


class PagesProfileTest(unittest.TestCase):
    def test_catalog_excludes_external_collection(self) -> None:
        full = task_catalog.collection(ROOT, task_catalog.DEFAULT_CATALOG)
        scoped = task_catalog.collection(
            ROOT,
            task_catalog.DEFAULT_CATALOG,
            exclude_collections=site.PAGES_EXCLUDED_COLLECTIONS,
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

    def test_present_pages_profile_omits_record_browser_and_external_tasks(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            output = Path(temporary) / "pages"
            with patch.object(
                frontend_assets,
                "load_entry",
                side_effect=lambda _r, entry: (
                    None,
                    {
                        f"{entry}.js": b"/* stub */",
                        f"{entry}.css": b"",
                    },
                ),
            ):
                result = site.present(ROOT, output, profile="pages")

            self.assertEqual(result["profile"], "pages")
            self.assertEqual(result["groups"], 7)
            self.assertEqual(result["records"], 7)
            records_doc = json.loads((output / "records.json").read_text())
            self.assertIs(records_doc["include_record_browser"], False)
            self.assertEqual(len(records_doc["records"]), 7)
            self.assertTrue(all(r["kind"] == "group" for r in records_doc["records"]))
            self.assertTrue(any(r.get("experiment_count", 0) > 0 for r in records_doc["records"]))

            te_html = (output / "task-explorer/index.html").read_text()
            self.assertIn(
                '<script type="module" src="./assets/explorer-served.js"></script>', te_html
            )
            payload = json.loads(
                te_html.split('<script id="data" type="application/json">', 1)[1].split(
                    "</script>", 1
                )[0]
            )
            self.assertTrue(all(e.get("repository_id") == "tb3" for e in payload["entries"]))
            self.assertEqual(
                sum("sha256" in s for s in payload["local_sources"].values()),
                0,
            )
            self.assertEqual(
                payload["presentation_context"]["source_base_url"],
                site.DEFAULT_GITHUB_BLOB_BASE,
            )
            self.assertGreaterEqual(len(payload["datasets"]["records"]), 32)
            native_traces = [
                k for k in payload["explainer_resources"] if k.endswith("-native-trace")
            ]
            self.assertEqual(len(native_traces), 5)
            for story_html in (output / "stories").glob("*.html"):
                self.assertNotIn("#research-record", story_html.read_text())


if __name__ == "__main__":
    unittest.main()
