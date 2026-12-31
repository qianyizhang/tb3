"""Served publication regressions."""

import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from frontend_fixture import install_explorer

from tb3_medical import storage
from tb3_medical.errors import MedicalError
from tb3_medical.presentation import briefs as task_briefs
from tb3_medical.presentation import frontend


class ServedExplorerTests(unittest.TestCase):
    def test_served_externalization_preserves_source_bytes(self):
        pixel = "data:image/png;base64,aGVsbG8="
        data = {
            "entries": [],
            "explanation_stories": {},
            "explainer_views": {},
            "image": pixel,
            "same_image": f'<img src="{pixel}">',
            "local_sources": {"raw": {"content": pixel}},
            "source_snapshot": pixel,
        }
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            install_explorer(root)
            build = root / frontend.BUILD_DIR
            receipt = build / "manifest.json"
            manifest = json.loads(receipt.read_text())
            for name, raw in {
                "chunks/lazy.mjs": b"/* lazy module */",
                "explorer-served.css": b".served { color: red; }",
            }.items():
                path = build / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(raw)
                manifest["entries"]["explorer-served"]["outputs"][name] = storage.sha(path)
            receipt.write_text(json.dumps(manifest))
            output = root / "site/index.html"
            with patch.object(task_briefs, "load", return_value=data):
                task_briefs.build(root, output, served=True)
                (build / "chunks/lazy.mjs").write_bytes(b"changed")
                with self.assertRaisesRegex(MedicalError, "stale"):
                    task_briefs.build(root, root / "stale/index.html", served=True)
            self.assertFalse((root / "stale").exists())
            html = output.read_text()
            payload = html.split('<script id="data" type="application/json">', 1)[1]
            result = json.loads(payload.split("</script>", 1)[0])
            self.assertEqual(result["local_sources"], data["local_sources"])
            self.assertEqual(result["source_snapshot"], pixel)
            self.assertIn(result["image"], result["same_image"])
            self.assertEqual(len(list((root / "site/assets").glob("*.png"))), 1)
            self.assertEqual((root / "site" / result["image"]).read_bytes(), b"hello")
            self.assertIn('<script type="module" src="./assets/explorer-served.js"></script>', html)
            self.assertIn(".served { color: red; }", html)
            self.assertEqual(
                (root / "site/assets/chunks/lazy.mjs").read_bytes(), b"/* lazy module */"
            )
