"""Selected offline documents and relative, content-addressed served assets."""

import base64
import gzip
import hashlib
import json
import re
from html import escape
from pathlib import Path

from .. import frontend
from ..presentation_contracts import ExplainerView, StoryPlan
from ..types import Document
from .assets import check_dependencies
from .compiler import CompiledStory, compile_view


def json_script(value: object) -> str:
    return json.dumps(value, ensure_ascii=False).replace("<", "\\u003c").replace("&", "\\u0026")


def export_entry(view: ExplainerView | None) -> frontend.Entry:
    """One renderer choice shared by packaging and selected batch snapshots."""
    if view is None:
        return "explainer-export"
    return "native-trace-export" if view["family"] == "native-trace" else "restoration-export"


def write_export(root: Path, plan: StoryPlan, output: Path) -> None:
    """Revalidate a saved plan against current inputs before publishing."""
    root = root.resolve()
    check_dependencies(root, plan["dependencies"])
    write_compiled_export(root, CompiledStory(plan, compile_view(root, plan)), output)


def write_compiled_export(root: Path, compiled: CompiledStory, output: Path) -> None:
    root = root.resolve()
    compiled.check_inputs(root)
    plan, view = compiled.plan, compiled.view
    entry = export_entry(view)
    build = frontend.identity(root, entry)
    script, css = frontend.assets(root, entry)
    write_projections(plan, output)
    source = next(name for name in plan["dependencies"] if name.endswith(".story.md"))
    (output / "canonical.story.md").write_bytes((root / source).read_bytes())
    common = (root / "presentation/ui.css").read_text()
    script = re.sub(r"</script", r"<\\/script", script, flags=re.I)
    document = (
        '<!doctype html><html lang="en"><meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width, initial-scale=1">'
        f"<title>{escape(plan['title'])}</title>"
        f'<style>{common}\n{css}\nbody{{margin:0}}</style><div id="root"></div>'
        f'<script id="story-plan" type="application/json">{json_script(plan)}</script>'
        f'<script id="explainer-view" type="application/json">{json_script(view)}</script>'
        f"<script>{script}</script></html>"
    )
    (output / "index.html").write_text(document)
    raw = document.encode()
    receipt = json.loads((root / frontend.BUILD_DIR / "manifest.json").read_text())
    (output / "package.json").write_text(
        json.dumps(
            {
                "schema": 1,
                "story": plan["id"],
                "entry": entry,
                "frontend_build": build.model_dump(mode="json"),
                "delivery": "selected-offline" if view else "legacy-offline",
                "html_bytes": len(raw),
                "gzip_bytes": len(gzip.compress(raw, mtime=0)),
                "html_sha256": hashlib.sha256(raw).hexdigest(),
                "assets": view["bundle"]["assets"] if view else [],
                "dependencies": view["dependencies"] if view else plan["dependencies"],
                "modules": receipt.get("modules", {}).get(entry, []),
            },
            indent=2,
        )
        + "\n"
    )
    compiled.check_inputs(root)
    if frontend.identity(root, entry) != build:
        raise ValueError("Frontend changed during story packaging")


def write_projections(plan: StoryPlan, output: Path) -> None:
    output.mkdir(parents=True, exist_ok=True)
    (output / "plan.json").write_text(json.dumps(plan, indent=2) + "\n")

    def stamp(frame: int, sep: str) -> str:
        ms = round(frame / plan["fps"] * 1000)
        return f"{ms // 3600000:02}:{ms // 60000 % 60:02}:{ms // 1000 % 60:02}{sep}{ms % 1000:03}"

    for ext, sep in (("vtt", "."), ("srt", ",")):
        text = "WEBVTT\n\n" if ext == "vtt" else ""
        for i, beat in enumerate(plan["beats"]):
            text += (
                f"{i + 1}\n{stamp(beat['startFrame'], sep)} --> "
                f"{stamp(beat['endFrame'], sep)}\n{beat['caption']}\n\n"
            )
        (output / f"captions.{ext}").write_text(text)
    (output / "transcript.md").write_text(
        "# "
        + plan["title"]
        + "\n\n"
        + plan["scope"]
        + "\n\n"
        + "\n\n".join(
            f"## {beat['id']} · {beat['caption']}\n\n{beat['narration']}" for beat in plan["beats"]
        )
        + "\n"
    )


def prepare_served(root: Path, output: Path, data: Document) -> tuple[Document, str]:
    """Write only the served JS closure and deduplicated browser images/selected plans."""
    frontend.assets(root, "explorer-served")
    build = root / frontend.BUILD_DIR
    receipt = json.loads((build / "manifest.json").read_text())
    assets = output.parent / "assets"
    assets.mkdir(parents=True, exist_ok=True)
    for name in receipt["servedOutputs"]:
        raw = (build / name).read_bytes()
        if hashlib.sha256(raw).hexdigest() != receipt["outputs"][name]:
            raise ValueError(f"Changed served frontend asset: {name}")
        (assets / name).write_bytes(raw)

    def write(raw: bytes, extension: str) -> str:
        name = hashlib.sha256(raw).hexdigest() + extension
        (assets / name).write_bytes(raw)
        return "./assets/" + name

    def image(match: re.Match[str]) -> str:
        extension = {"png": ".png", "jpeg": ".jpg", "webp": ".webp", "gif": ".gif"}[match[1]]
        return write(base64.b64decode(match[2], validate=True), extension)

    def externalize(value: object) -> object:
        if isinstance(value, str):
            return re.sub(r"data:image/(png|jpeg|webp|gif);base64,([A-Za-z0-9+/=]+)", image, value)
        if isinstance(value, list):
            return [externalize(item) for item in value]
        if isinstance(value, dict):
            # Exact source downloads and source snapshots retain their original bytes.
            return {
                key: item
                if key in {"local_sources", "source_record", "source_snapshot"}
                else externalize(item)
                for key, item in value.items()
            }
        return value

    result = dict(data)
    plans = result.pop("explanation_stories", {})
    views = result.pop("explainer_views", {})
    result["explainer_resources"] = {
        key: write(json.dumps({"plan": plan, "view": views.get(key)}).encode(), ".json")
        for key, plan in plans.items()
    }
    result["explanation_stories"] = {}
    result["explainer_views"] = {}
    projected = externalize(result)
    assert isinstance(projected, dict)
    return projected, '<script type="module" src="./assets/explorer-served.js"></script>'
