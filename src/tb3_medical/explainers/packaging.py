"""Selected offline documents and relative, content-addressed served assets."""

import base64
import gzip
import hashlib
import io
import json
import re
import sys
from html import escape
from pathlib import Path

from .. import storage
from ..presentation import frontend_assets
from ..presentation.contracts import ExplainerView, StoryPlan
from ..types import Document
from .assets import check_dependencies
from .compiler import CompiledStory, compile_view

EXPORT_SOURCES = (
    "scripts/export_med_tours.mts",
    "presentation/tooling/media/cli.mts",
    "presentation/tooling/media/stories.mts",
    "presentation/tooling/media/capture.mts",
    "presentation/tooling/media/encoder.mts",
    "presentation/tooling/review-samples.mts",
    "presentation/tooling/visual-review.mts",
    "presentation/tooling/browser.mts",
    "presentation/tooling/python.mts",
    "src/tb3_medical/cli.py",
    "src/tb3_medical/explainers/cli.py",
    "src/tb3_medical/explainers/packaging.py",
    "tsconfig.tooling.json",
    "presentation/ui.css",
)


def export_context(root: Path, entry: frontend_assets.Entry | None = None) -> Document:
    """Read the existing export boundary's identity; never launch a browser."""
    context: Document = {
        "exporter_dependencies": {
            name: storage.sha(storage.inside(root, name)) for name in EXPORT_SOURCES
        },
        "python_version": sys.version,
    }
    if entry is not None:
        context.update(
            frontend_entry=entry,
            frontend_build=frontend_assets.identity(root, entry).model_dump(mode="json"),
            # Whole-build provenance remains literal; it is not a scoped freshness key.
            frontend_manifest_sha256=storage.sha(
                root / frontend_assets.BUILD_DIR / "manifest.json"
            ),
        )
    return context


def json_script(value: object) -> str:
    return json.dumps(value, ensure_ascii=False).replace("<", "\\u003c").replace("&", "\\u0026")


def export_entry(view: ExplainerView | None) -> frontend_assets.Entry:
    """One renderer choice shared by packaging and selected batch snapshots."""
    if view is None:
        return "explainer-export"
    return "native-trace-export"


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
    build, outputs = frontend_assets.load_entry(root, entry)
    script = outputs[entry + ".js"].decode("utf-8")
    css = outputs.get(entry + ".css", b"").decode("utf-8")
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
    receipt = json.loads((root / frontend_assets.BUILD_DIR / "manifest.json").read_text())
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
    if frontend_assets.identity(root, entry) != build:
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


_DATA_IMAGE_RE = re.compile(r"data:image/(png|jpeg|webp|gif);base64,([A-Za-z0-9+/=]+)")


def _webp_available() -> bool:
    try:
        from PIL import features

        return bool(features.check("webp"))
    except ImportError:
        return False


def _optimize_image(raw: bytes, extension: str, *, compress: bool) -> tuple[bytes, str]:
    """Transcode heavy raster assets to WebP in disposable hosted outputs when strictly smaller."""
    if not compress or extension not in {".png", ".jpg"}:
        return raw, extension
    try:
        from PIL import Image
    except ImportError:
        return raw, extension
    try:
        with Image.open(io.BytesIO(raw)) as img:
            mode = "RGBA" if "A" in img.getbands() or img.mode == "P" else "RGB"
            converted = img.convert(mode)
            buffer = io.BytesIO()
            converted.save(buffer, format="WEBP", quality=82, method=4)
            webp = buffer.getvalue()
    except OSError:
        return raw, extension
    return (webp, ".webp") if len(webp) < len(raw) else (raw, extension)


def prepare_served(
    root: Path,
    output: Path,
    data: Document,
    *,
    extract_js_images: bool = False,
    compress_images: bool = False,
) -> tuple[Document, str]:
    """Write only the served JS closure and deduplicated browser images/selected plans."""
    _, outputs = frontend_assets.load_entry(root, "explorer-served")
    css = outputs.get("explorer-served.css", b"").decode("utf-8")
    assets = output.parent / "assets"
    assets.mkdir(parents=True, exist_ok=True)
    use_webp = compress_images and _webp_available()
    image_cache: dict[tuple[str, str], str] = {}

    def write(raw: bytes, extension: str) -> str:
        name = hashlib.sha256(raw).hexdigest() + extension
        (assets / name).write_bytes(raw)
        return "./assets/" + name

    def image(match: re.Match[str]) -> str:
        extension = {"png": ".png", "jpeg": ".jpg", "webp": ".webp", "gif": ".gif"}[match[1]]
        b64 = match[2]
        cache_key = (extension, hashlib.sha256(b64.encode("ascii")).hexdigest())
        cached = image_cache.get(cache_key)
        if cached is not None:
            return cached
        raw = base64.b64decode(b64, validate=True)
        optimized, final_ext = _optimize_image(raw, extension, compress=use_webp)
        url = write(optimized, final_ext)
        image_cache[cache_key] = url
        return url

    def externalize(value: object) -> object:
        if isinstance(value, str):
            return _DATA_IMAGE_RE.sub(image, value) if "data:image/" in value else value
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

    for name, raw in outputs.items():
        target = storage.inside(assets, name)
        target.parent.mkdir(parents=True, exist_ok=True)
        if extract_js_images and target.suffix in {".js", ".mjs"} and b"data:image/" in raw:
            text = _DATA_IMAGE_RE.sub(image, raw.decode("utf-8"))
            target.write_bytes(text.encode("utf-8"))
        else:
            target.write_bytes(raw)

    result = dict(data)
    plans = result.pop("explanation_stories", {})
    views = result.pop("explainer_views", {})
    result["explainer_resources"] = {
        key: write(
            json.dumps(
                {
                    "plan": plan,
                    "view": externalize(views.get(key))
                    if (extract_js_images or compress_images) and views.get(key) is not None
                    else views.get(key),
                }
            ).encode(),
            ".json",
        )
        for key, plan in plans.items()
    }
    result["explanation_stories"] = {}
    result["explainer_views"] = {}
    projected = externalize(result)
    assert isinstance(projected, dict)
    return projected, css
