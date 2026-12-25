"""Standalone public showcase site builder, completely decoupled from the local workbench."""

from __future__ import annotations

import base64
import hashlib
import io
import json
import re
import shutil
from pathlib import Path
from typing import Any

from .. import storage
from ..datasets import previews as dataset_previews
from ..errors import MedicalError
from ..explainers import native_trace
from ..explainers import packaging as explainer_packaging
from ..types import Document, Pathish
from . import frontend_assets
from .contracts import validate_payload

DEFAULT_CONTENT = "presentation/showcase/content.json"
DEFAULT_GITHUB_BLOB_BASE = "https://github.com/qianyizhang/tb3/blob/main/"
_DATA_IMAGE_RE = re.compile(r"data:image/(png|jpeg|webp|gif);base64,([A-Za-z0-9+/=]+)")

DATASET_LINK_LABELS_ZH: dict[str, str] = {
    "Clinical adaptation receipt": "临床适配记录",
    "Clinical source selection and terms": "临床来源选样与条款",
    "Dataset article": "数据集论文",
    "Derived graph release": "衍生图结构发布页",
    "Expanded Sol diagnostic cases": "扩展 Sol 诊断病例",
    "Legacy DOI cited by dataset article": "数据集论文引用的旧版 DOI",
    "Local source review and recovery": "本地来源复核与恢复",
    "Material-reference audit": "材料参考审查",
    "Native release": "原生发布页",
    "Native source audit": "原生来源审查",
    "Official AeroPath repository": "AeroPath 官方仓库",
    "Official dataset": "官方数据集",
    "Official release": "官方发布页",
    "Official repository": "官方仓库",
    "Original collection": "原始数据集合",
    "Original dataset DOI": "原始数据集 DOI",
    "Original source": "原始来源",
    "Pinned community re-host": "固定社区镜像",
    "Pinned data mirror": "固定数据镜像",
    "Pinned release": "固定版本发布页",
    "Pinned sample manifest": "固定样本清单",
    "Pinned source audit": "固定来源审查",
    "Project source": "项目来源",
    "Reference and control limitations": "参考标注与对照局限",
    "Reference and terms review": "参考标注与条款复核",
    "Retained descriptive result": "保留的描述性结果",
    "Second test case: source-driven selection and GT review": "第二测试病例 · 来源选样与真值复核",
    "Selected-file receipt": "选样文件记录",
    "Selected-member hashes and geometry audit": "所选样本哈希与几何审查",
    "Source and contamination notes": "来源与污染说明",
    "Source authority": "原始权威来源",
    "Source curation receipt": "来源整理记录",
    "Source integrity and errata": "来源完整性与勘误",
    "Source project": "来源项目",
    "Source terms and reference scope": "来源条款与参考范围",
    "TopCoW release": "TopCoW 发布页",
    "Verified pinned source terms and historical correction": "已核验的固定来源条款与历史更正",
}


def _github_url(base: str, relative: str) -> str:
    return base.rstrip("/") + "/" + relative.lstrip("/")


def _card_preview(source: Path) -> bytes | None:
    """Derive a small gallery copy only when it saves a meaningful download."""
    if source.suffix not in {".jpg", ".png", ".webp"} or source.stat().st_size < 64 * 1024:
        return None
    from PIL import Image

    with Image.open(source) as image:
        if max(image.size) <= 640:
            return None
        image.thumbnail((640, 640), Image.Resampling.LANCZOS)
        buffer = io.BytesIO()
        image.save(buffer, "WEBP", quality=80, method=4)
    return buffer.getvalue() if buffer.tell() < source.stat().st_size * 0.75 else None


def _bilingual_dataset_field(record: Document, field: str) -> dict[str, str]:
    en_value = str(record.get(field) or "")
    zh_locale = (record.get("locales") or {}).get("zh-CN") or {}
    zh_value = str(zh_locale.get(field) or en_value)
    return {"en": en_value, "zh": zh_value}


def _find_story_file(root: Path, story_id: str) -> Path:
    matches = sorted(root.glob(f"groups/*/presentation/stories/{story_id}.story.md"))
    if len(matches) != 1:
        raise MedicalError(f"Expected one native trace story for {story_id}; found {len(matches)}")
    return matches[0]


def _load_dataset_records(root: Path, active_ids: list[str]) -> dict[str, Document]:
    by_id: dict[str, Document] = {}
    for path in sorted((root / "datasets").glob("*.json")):
        raw = storage.read_object(path)
        if raw.get("kind") == "dataset" and isinstance(raw.get("id"), str):
            by_id[raw["id"]] = {**raw, "_record_path": path.relative_to(root).as_posix()}
    missing = [dataset_id for dataset_id in active_ids if dataset_id not in by_id]
    if missing:
        raise MedicalError("Unknown active showcase dataset(s): " + ", ".join(missing))
    return by_id


def _validate_navigation(spec: Document) -> None:
    """Every public jump must resolve to one task and its own evidence."""
    if spec.get("schema_version") != 2:
        raise MedicalError("Expected showcase schema version 2")
    owners: dict[str, str] = {}
    traces: dict[str, tuple[str, str]] = {}
    ladders = {item["id"] for item in spec["ladders"]}
    if not ladders or len(ladders) != len(spec["ladders"]):
        raise MedicalError("Expected unique showcase ladders")
    for ladder in spec["ladders"]:
        name = ladder["id"]
        if not ladder["tasks"] or set(ladder["dataset_ids"]) - set(spec["active_datasets"]):
            raise MedicalError(f"Missing tasks or unknown dataset in {name}")
        listed = []
        for task in ladder["tasks"]:
            key = task["id"]
            if key in owners:
                raise MedicalError(f"Duplicate showcase task: {key}")
            owners[key] = name
            tracks = task.get("trajectories", [])
            if (not task.get("trace_ids") and not tracks) or any(not t["frames"] for t in tracks):
                raise MedicalError(f"Missing trajectory evidence for {key}")
            table = task["metrics"]
            if not table["rows"] or any(len(row) != len(table["headers"]) for row in table["rows"]):
                raise MedicalError(f"Invalid metrics for {key}")
            for tid in task.get("trace_ids", []):
                if tid in traces:
                    raise MedicalError(f"Duplicate trace assignment: {tid}")
                traces[tid] = (name, key)
                listed.append(tid)
        if ladder["trace_ids"] != listed:
            raise MedicalError(f"Trace list mismatch for {name}")
    if spec["hero"]["featured_task"] not in owners:
        raise MedicalError("Unknown featured task")
    if (
        not traces
        or len(spec["traces"]) != len(traces)
        or {t["id"]: (t["ladder_id"], t["task_id"]) for t in spec["traces"]} != traces
    ):
        raise MedicalError("Showcase trace ownership mismatch")
    if [r["ladder_id"] for r in spec["frontier"]] != [la["id"] for la in spec["ladders"]]:
        raise MedicalError("Showcase overview does not match ladders")
    for row in spec["frontier"]:
        for field in ("solved", "harder", "breaks"):
            if owners.get(row[field]["task_id"]) != row["ladder_id"]:
                raise MedicalError(f"Invalid showcase task link in {row['ladder_id']}")
    if any(set(item["ladder_ids"]) - ladders for item in spec["takeaways"]):
        raise MedicalError("Unknown takeaway ladder")


def build(
    root: Pathish,
    output: Pathish,
    *,
    content_path: Pathish = DEFAULT_CONTENT,
    source_base_url: str = DEFAULT_GITHUB_BLOB_BASE,
    compress_images: bool = True,
    local_media: bool = False,
) -> Document:
    """Build the self-contained public showcase site into a disposable output directory."""
    root = Path(root).resolve()
    output = Path(output).resolve()
    spec = storage.read_object(storage.inside(root, content_path))
    _validate_navigation(spec)
    private_images: dict[str, Path] = {}
    if local_media:
        for name, digest in spec["local_figures"].items():
            path = storage.inside(root, Path(".local/showcase") / name)
            if not path.is_file() or storage.sha(path) != digest:
                raise MedicalError(f"Missing or changed local showcase figure: {name}")
            private_images[name] = path
    if output == root or root.is_relative_to(output):
        raise MedicalError("Output cannot contain the source checkout")
    marker = output / ".tb3-medical-site"
    if output.exists() and not marker.exists() and any(output.iterdir()):
        raise MedicalError("Refusing a nonempty unowned output directory")
    if marker.exists():
        shutil.rmtree(output)
    output.mkdir(parents=True, exist_ok=True)
    marker.write_text("Generated read-only medical public showcase\n")

    assets_dir = output / "assets"
    data_dir = output / "data"
    assets_dir.mkdir(parents=True, exist_ok=True)
    data_dir.mkdir(parents=True, exist_ok=True)

    _, bundle_outputs = frontend_assets.load_entry(root, "showcase")
    for name, raw in bundle_outputs.items():
        target = storage.inside(assets_dir, name)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(raw)
    has_css = "showcase.css" in bundle_outputs

    use_webp = compress_images and explainer_packaging._webp_available()
    image_cache: dict[tuple[str, str], str] = {}

    def write_asset(raw: bytes, extension: str) -> str:
        digest = hashlib.sha256(raw).hexdigest()
        filename = digest + extension
        (assets_dir / filename).write_bytes(raw)
        return "./assets/" + filename

    def write_image_bytes(raw: bytes, extension: str) -> str:
        key = (extension, hashlib.sha256(raw).hexdigest())
        cached = image_cache.get(key)
        if cached is not None:
            return cached
        optimized, final_ext = explainer_packaging._optimize_image(
            raw, extension, compress=use_webp
        )
        url = write_asset(optimized, final_ext)
        image_cache[key] = url
        return url

    previews: dict[str, str] = {}

    def card_url(url: str) -> str:
        if not use_webp:
            return url
        if url not in previews:
            preview = _card_preview(storage.inside(output, url))
            previews[url] = write_asset(preview, ".webp") if preview else url
        return previews[url]

    def copy_repo_image(relative: str) -> str:
        if not relative.startswith(("groups/", "presentation/showcase/media/")):
            raise MedicalError(f"Unexpected showcase figure path: {relative}")
        source = storage.inside(root, relative)
        if not source.is_file():
            raise MedicalError("Missing showcase figure: " + relative)
        ext = source.suffix.lower()
        if ext == ".jpeg":
            ext = ".jpg"
        return write_image_bytes(source.read_bytes(), ext)

    def externalize_data_uris(value: Any) -> Any:
        if isinstance(value, str):
            if "data:image/" not in value:
                return value

            def replace(match: re.Match[str]) -> str:
                ext = {"png": ".png", "jpeg": ".jpg", "webp": ".webp", "gif": ".gif"}[match[1]]
                raw = base64.b64decode(match[2], validate=True)
                return write_image_bytes(raw, ext)

            return _DATA_IMAGE_RE.sub(replace, value)
        if isinstance(value, list):
            return [externalize_data_uris(item) for item in value]
        if isinstance(value, dict):
            return {k: externalize_data_uris(v) for k, v in value.items()}
        return value

    def resolve_links(items: list[Document]) -> list[Document]:
        resolved = []
        for item in items:
            rel = str(item["path"])
            if not storage.inside(root, rel).is_file():
                raise MedicalError("Missing showcase provenance file: " + rel)
            resolved.append(
                {
                    "label": item["label"],
                    "path": rel,
                    "url": _github_url(source_base_url, rel),
                }
            )
        return resolved

    traces_out: list[Document] = []
    trace_posters: dict[str, str] = {}
    for trace in spec["traces"]:
        poster_url = copy_repo_image(trace["poster"])
        frames = []
        for recorded in trace["frames"]:
            frame = dict(recorded)
            frame["image_url"] = copy_repo_image(frame.pop("image"))
            frames.append(frame)
        if not frames:
            raise MedicalError(f"Missing recorded frames for {trace['id']}")
        native = {}
        chapters = len(frames)
        if local_media:
            story_path = _find_story_file(root, trace["story_id"])
            plan, view = native_trace.compile_components(root, story_path)
            if set(trace["notes"]) != {beat["id"] for beat in plan["beats"]}:
                raise MedicalError(f"Chapter notes do not match {trace['story_id']}")
            if not view.get("payload"):
                raise MedicalError(f"Native trace view unavailable for {trace['story_id']}")
            resource = {"plan": plan, "view": externalize_data_uris(view)}
            native["resource_url"] = write_asset(
                json.dumps(resource, ensure_ascii=False).encode("utf-8"), ".json"
            )
            chapters = len(plan["beats"])
        trace_posters[trace["id"]] = poster_url
        traces_out.append(
            {
                "id": trace["id"],
                "story_id": trace["story_id"],
                "ladder_id": trace["ladder_id"],
                "task_id": trace["task_id"],
                "modalities": list(trace["modalities"]),
                "verdict": trace["verdict"],
                "model": trace["model"],
                "title": trace["title"],
                "strategy": trace["strategy"],
                "summary": trace["summary"],
                "notes": trace["notes"],
                "poster_url": poster_url,
                **native,
                "beats_count": chapters,
                "replay": {
                    "id": trace["id"],
                    "label": trace["title"],
                    "model": trace["model"],
                    "strategy": trace["strategy"],
                    "verdict": trace["verdict"],
                    "outcome_badge": {"en": "Recorded steps", "zh": "运行记录"},
                    "frames": frames,
                },
                "provenance": resolve_links(trace.get("provenance", [])),
            }
        )

    def resolve_image_ref(item: Document, path_key: str, trace_key: str) -> str:
        if item.get(path_key):
            return copy_repo_image(str(item[path_key]))
        if item.get(trace_key):
            tid = str(item[trace_key])
            if tid not in trace_posters:
                raise MedicalError(f"Unknown trace image reference: {tid}")
            return trace_posters[tid]
        raise MedicalError(f"Missing image reference ({path_key} or {trace_key})")

    def local_url(name: str) -> str:
        if name not in private_images:
            raise MedicalError(f"Unregistered local showcase figure: {name}")
        source = private_images[name]
        return write_image_bytes(source.read_bytes(), source.suffix)

    def brief_figure(task: Document, role: str) -> Document:
        local_key = "local_" + role
        if local_media and local_key in task:
            url = local_url(task[local_key])
            caption = task[local_key + "_caption"]
        else:
            url = resolve_image_ref(task, role + "_image", role + "_trace_id")
            caption = task[role + "_caption"]
        return {role + "_image_url": url, role + "_caption": caption}

    def frame_image(frame: Document) -> Document:
        if "local_image" in frame:
            return {"image_url": local_url(frame["local_image"])} if local_media else {}
        return {"image_url": resolve_image_ref(frame, "image", "trace_poster_id")}

    dataset_ladders: dict[str, list[str]] = {}
    ladders_out: list[Document] = []
    total_tasks = 0
    for ladder in spec["ladders"]:
        hero_image_url = resolve_image_ref(ladder, "hero_figure", "hero_trace_id")
        for dataset_id in ladder["dataset_ids"]:
            dataset_ladders.setdefault(dataset_id, []).append(ladder["id"])

        tasks_out: list[Document] = []
        for task in ladder["tasks"]:
            total_tasks += 1
            trajectories_out: list[Document] = []
            for traj in task.get("trajectories", []):
                frames_out = [
                    {
                        "step": frame["step"],
                        "phase": frame["phase"],
                        "status": frame["status"],
                        **frame_image(frame),
                        "alt": frame["alt"],
                        "action": frame["action"],
                        "observation": frame["observation"],
                        "signal": frame["signal"],
                    }
                    for frame in traj["frames"]
                ]
                trajectories_out.append(
                    {
                        "id": traj["id"],
                        "label": traj["label"],
                        "model": traj["model"],
                        "verdict": traj["verdict"],
                        "outcome_badge": traj["outcome_badge"],
                        "strategy": traj["strategy"],
                        "frames": frames_out,
                    }
                )
            tasks_out.append(
                {
                    "id": task["id"],
                    "code": task["code"],
                    "context": [
                        {"caption": item["caption"], "image_url": copy_repo_image(item["image"])}
                        for item in task.get("context", [])
                    ],
                    "verdict": task["verdict"],
                    "title": task["title"],
                    "hypothesis": task["hypothesis"],
                    "input_brief": task["input_brief"],
                    "gt_brief": task["gt_brief"],
                    **brief_figure(task, "input"),
                    **brief_figure(task, "gt"),
                    "metrics": task["metrics"],
                    "trace_ids": list(task.get("trace_ids", [])),
                    "trajectories": trajectories_out,
                    "takeaway": task["takeaway"],
                }
            )

        ladders_out.append(
            {
                "id": ladder["id"],
                "number": ladder["number"],
                "modalities": list(ladder["modalities"]),
                "title": ladder["title"],
                "short_title": ladder["short_title"],
                "hypothesis": ladder["hypothesis"],
                "summary": ladder["summary"],
                "hero_image_url": card_url(hero_image_url),
                "trace_ids": list(ladder.get("trace_ids", [])),
                "tasks": tasks_out,
                "limits": list(ladder["limits"]),
                "dataset_ids": list(ladder["dataset_ids"]),
                "provenance": resolve_links(ladder.get("provenance", [])),
            }
        )

    active_ids: list[str] = list(spec["active_datasets"])
    all_records = _load_dataset_records(root, active_ids)
    previews_map = dataset_previews.load(root, set(all_records)) if local_media else {}
    task_map = {t["id"]: t for ladder in ladders_out for t in ladder["tasks"]}
    trace_map = {t["id"]: t for t in traces_out}
    examples = spec["dataset_examples"]
    if set(examples) - set(active_ids):
        raise MedicalError("Showcase example references an inactive dataset")

    datasets_out: list[Document] = []
    for dataset_id in active_ids:
        record = all_records[dataset_id]
        snapshot = previews_map.get(dataset_id)
        zh_snapshot = (snapshot or {}).get("locales", {}).get("zh-CN", {}) if snapshot else {}
        zh_panels = zh_snapshot.get("panels") or []
        panels_out: list[Document] = []
        preview_url: str | None = None
        if snapshot:
            for index, panel in enumerate(snapshot.get("panels", [])):
                caption_en = str(panel.get("caption") or "")
                caption_zh = (
                    str(zh_panels[index].get("caption") or caption_en)
                    if index < len(zh_panels) and isinstance(zh_panels[index], dict)
                    else caption_en
                )
                panel_doc: Document = {
                    "role": panel["role"],
                    "caption": {"en": caption_en, "zh": caption_zh},
                }
                if panel.get("image_url"):
                    img_url = str(externalize_data_uris(panel["image_url"]))
                    panel_doc["image_url"] = img_url
                    if panel["role"] == "input" and preview_url is None:
                        preview_url = img_url
                elif panel.get("text"):
                    panel_doc["text"] = str(panel["text"])
                else:
                    continue
                panels_out.append(panel_doc)

        # Public examples reuse the same reviewed figures as the task or trace.
        if not panels_out and dataset_id in examples:
            example = examples[dataset_id]
            if "task_id" in example:
                example_task = task_map.get(example["task_id"])
                if example_task is None:
                    raise MedicalError(f"Unknown example task for {dataset_id}")
                preview_url = example_task["input_image_url"]
                panels_out = [
                    {
                        "role": "input",
                        "caption": example_task["input_caption"],
                        "image_url": preview_url,
                    },
                    {
                        "role": "reference",
                        "caption": example_task["gt_caption"],
                        "image_url": example_task["gt_image_url"],
                    },
                ]
            else:
                if "trace_id" in example:
                    selected = trace_map.get(example["trace_id"])
                    if selected is None:
                        raise MedicalError(f"Unknown example trace for {dataset_id}")
                    preview_url, caption = selected["poster_url"], selected["title"]
                else:
                    preview_url, caption = copy_repo_image(example["image"]), example["caption"]
                panels_out = [{"role": "input", "caption": caption, "image_url": preview_url}]

        links_out: list[Document] = []
        for link in record.get("links", []):
            path_str = str(link.get("path") or "")
            label_str = str(link.get("label") or path_str)
            label_zh = DATASET_LINK_LABELS_ZH.get(label_str, label_str)
            if path_str.startswith(("https://", "http://")):
                links_out.append(
                    {
                        "label": {"en": label_str, "zh": label_zh},
                        "path": path_str,
                        "url": path_str,
                    }
                )
            elif path_str and storage.inside(root, path_str).is_file():
                links_out.append(
                    {
                        "label": {"en": label_str, "zh": label_zh},
                        "path": path_str,
                        "url": _github_url(source_base_url, path_str),
                    }
                )
        record_path = str(record["_record_path"])
        links_out.append(
            {
                "label": {"en": "Dataset provenance record", "zh": "数据集来源记录"},
                "path": record_path,
                "url": _github_url(source_base_url, record_path),
            }
        )

        dataset_doc: Document = {
            "id": dataset_id,
            "title": _bilingual_dataset_field(record, "title"),
            "modality": _bilingual_dataset_field(record, "modality"),
            "summary": _bilingual_dataset_field(record, "summary"),
            "sample_unit": _bilingual_dataset_field(record, "sample_unit"),
            "image_description": _bilingual_dataset_field(record, "image_description"),
            "annotation_description": _bilingual_dataset_field(record, "annotation_description"),
            "reference_note": _bilingual_dataset_field(record, "reference_note"),
            "terms_note": _bilingual_dataset_field(record, "terms_note"),
            "ladder_ids": dataset_ladders.get(dataset_id, []),
            "panels": panels_out,
            "links": links_out,
        }
        if preview_url is not None:
            dataset_doc["preview_url"] = card_url(preview_url)
        datasets_out.append(dataset_doc)

    payload = validate_payload(
        {
            "schema_version": 2,
            "source_base_url": source_base_url,
            "hero": spec["hero"],
            "frontier": list(spec["frontier"]),
            "takeaways": list(spec["takeaways"]),
            "traces": traces_out,
            "ladders": ladders_out,
            "datasets": datasets_out,
        },
        "showcase",
    )
    storage.publish_bytes(
        data_dir / "showcase.json",
        json.dumps(payload, ensure_ascii=False, allow_nan=False, separators=(",", ":")).encode(),
    )

    css_tag = '<link rel="stylesheet" href="./assets/showcase.css" />' if has_css else ""
    (output / "index.html").write_text(
        "<!doctype html>\n"
        '<html lang="en">\n'
        "  <head>\n"
        '    <meta charset="utf-8" />\n'
        '    <meta name="viewport" content="width=device-width, initial-scale=1" />\n'
        '    <meta name="description" content="Follow the search for a medical imaging benchmark task that challenges AI agents across 3D CT, MRI, and pathology." />\n'
        "    <link rel=\"icon\" type=\"image/svg+xml\" href=\"data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 32 32'%3E%3Crect width='32' height='32' rx='7' fill='%23f9f8f4'/%3E%3Crect x='4' y='4' width='24' height='24' rx='4' fill='none' stroke='%230f625c' stroke-width='2'/%3E%3Cpath d='M16 9v14M9 16h14' stroke='%230f625c' stroke-width='2.4' stroke-linecap='round'/%3E%3C/svg%3E\" />\n"
        "    <title>TB3 Medical Showcase</title>\n"
        f"    {css_tag}\n"
        "  </head>\n"
        "  <body>\n"
        '    <div id="showcase-root">\n'
        '      <main id="main" tabindex="-1">\n'
        "        <h1>TB3 Medical Showcase</h1>\n"
        '        <p role="status">Loading capability ladders…</p>\n'
        "      </main>\n"
        "    </div>\n"
        '    <script type="module" src="./assets/showcase.js"></script>\n'
        "  </body>\n"
        "</html>\n"
    )

    return {
        "output": str(output),
        "profile": "pages",
        "ladders": len(ladders_out),
        "tasks": total_tasks,
        "traces": len(traces_out),
        "datasets": len(datasets_out),
    }
