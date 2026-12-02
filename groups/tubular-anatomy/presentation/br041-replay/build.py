"""Build the local BR-041 replay from pinned records, without running solver code."""

import argparse
import ast
import base64
import hashlib
import html
import io
import json
import re
import tempfile
from datetime import datetime
from pathlib import Path

import nibabel as nib
import numpy as np
from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
PLAYER = ROOT / "presentation/agent-replay"
ATTEMPT = "attempt-f9a67d28c6e0444a"
TRIAL = ROOT / ".local/attempts" / ATTEMPT / "job/task__zRXhhxL"
FREEZE = "4143f4ff22d9e9e83510572d56618c9a9c0867e359bd572e39d8efe582131353"
TASK = ROOT / ".local/freezes" / FREEZE / "task"
PINS = {
    "trace": (
        TRIAL / "agent/trajectory.json",
        "0567f99951227138ce19e1919f5b87c9a376ed86e25b6f904d52ee5d5afc9614",
    ),
    "scan": (
        TASK / "environment/data/image.nii.gz",
        "cb57cf4b0d40d89976359fc5c831cfb003f16f24eaf5c31ad457d00da8c85432",
    ),
    "submission": (
        TRIAL / "artifacts/app/answer/centerline.npy",
        "ac3a2742201de9fe32f4ffabdd1017c7d7725bfa6c6a2c67e061ae45fb2aed4a",
    ),
    "reference": (
        TASK / "tests/reference.npy",
        "639969be67beb96c563e8136c31162913d10bb60f1922fc9cbf872cdebcba802",
    ),
    "verifier": (
        TRIAL / "verifier/metrics.json",
        "4ee71c5d8042aecd8a3928d405916a627a2146370b2e7eb943048d58dc24b470",
    ),
}
# Inclusive axial slab limits; half-open XY boxes are native zero-based indices.
REGIONS = {
    "origin": ("Artery origin", [65, 155, 173, 260], [120, 139], 130),
    "junction": ("Branch junction", [105, 190, 85, 165], [29, 55], 46),
    "tip": ("Chosen tip", [194, 262, 129, 198], [26, 45], 35),
    "course": ("Whole course", [0, 310, 55, 290], [24, 141], 51),
    "distal": ("Distal endpoint", [135, 265, 102, 199], [28, 48], 34),
}


def data_uri(im, fmt="WEBP"):
    buf = io.BytesIO()
    im.save(buf, format=fmt, lossless=True)
    return f"data:image/{fmt.lower()};base64," + base64.b64encode(buf.getvalue()).decode()


def window(pixels, low, high):
    gray = np.clip((pixels.astype(float) - low) * 255 / (high - low), 0, 255)
    return data_uri(Image.fromarray(gray.T[::-1].round().astype("uint8")))


def make_maps():
    image = nib.load(PINS["scan"][0])
    hu = np.asanyarray(image.dataobj)
    # Window each frozen native pixel once, without changing its lattice.
    ras_to_voxel = np.linalg.inv(image.affine)
    paths = {
        name: nib.affines.apply_affine(ras_to_voxel, np.load(PINS[name][0])).round(6).tolist()
        for name in ("submission", "reference")
    }
    regions = {}
    for key, (label, box, limits, center) in REGIONS.items():
        x0, x1, y0, y1 = box
        z0, z1 = limits
        crop = hu[x0:x1, y0:y1, z0 : z1 + 1]
        low, high = (-25, 320) if key in ("tip", "distal", "junction") else (-25, 470)

        regions[key] = {
            "label": label,
            "box": box,
            "limits": limits,
            "center": center,
            "window": [low, high],
            "projection": window(crop.max(axis=2), low, high),
            "slices": [window(crop[:, :, k], low, high) for k in range(crop.shape[2])],
        }
    return regions, paths


def printed_route(step):
    # main.py printed p[::5]. Preserve these samples without inferring skipped voxels.
    blocks = ast.literal_eval(step["observation"]["results"][0]["content"])
    stdout = json.loads(blocks[1]["text"])["output"]
    triples = re.findall(r"\[\s*(\d+)\s+(\d+)\s+(\d+)\s*\]", stdout.split("ROUTE", 1)[1])
    if not triples:
        raise ValueError(f"No route samples at trace step {step['step_id']}")
    return [[int(v) for v in row] for row in triples]


def static_comparison(region, paths):
    x0, x1, y0, y1 = region["box"]
    z0, z1 = region["limits"]
    raw = base64.b64decode(region["projection"].split(",", 1)[1])
    scale = 5
    image = (
        Image.open(io.BytesIO(raw)).convert("RGB").resize(((x1 - x0) * scale, (y1 - y0) * scale))
    )
    draw = ImageDraw.Draw(image)
    for name, color in [("submission", "#61e0df"), ("reference", "#ffc476")]:
        line = np.array(paths[name])
        points = np.column_stack(((line[:, 0] - x0 + 0.5) * scale, (y1 - 0.5 - line[:, 1]) * scale))
        for n in range(1, len(points)):
            if z0 - 0.5 <= line[n - 1, 2] <= z1 + 0.5 and z0 - 0.5 <= line[n, 2] <= z1 + 0.5:
                if name == "submission" or n % 4 < 2:
                    draw.line([tuple(points[n - 1]), tuple(points[n])], fill=color, width=3)
        px, py = points[-1]
        if name == "submission":
            draw.ellipse((px - 6, py - 6, px + 6, py + 6), fill=color)
        else:
            draw.polygon([(px, py - 7), (px + 7, py), (px, py + 7), (px - 7, py)], fill=color)
    return data_uri(image)


def build(output):
    for path, expected in PINS.values():
        if hashlib.sha256(path.read_bytes()).hexdigest() != expected:
            raise ValueError(f"Source digest mismatch: {path}")
    steps = {s["step_id"]: s for s in json.loads(PINS["trace"][0].read_text())["steps"]}
    start = datetime.fromisoformat(steps[5]["timestamp"].replace("Z", "+00:00"))

    def clock(step):
        timestamp = datetime.fromisoformat(steps[step]["timestamp"].replace("Z", "+00:00"))
        seconds = int((timestamp - start).total_seconds())
        return f"{seconds // 60:02}:{seconds % 60:02}"

    chapters = json.loads((HERE / "chapters.json").read_text())
    frames = {}
    for chapter in chapters:
        images = []
        for n in chapter.pop("views"):
            call = steps[n]["tool_calls"][0]
            names = re.findall(r'"(?:/tmp/cta/)?([\w]+\.(?:jpg|png))"', call["arguments"]["input"])
            obs = steps[n]["observation"]["results"][0]
            if obs["source_call_id"] != call["tool_call_id"]:
                raise ValueError(f"Unmatched observation at step {n}")
            blocks = ast.literal_eval(obs["content"])
            urls = [b["image_url"] for b in blocks if b["type"] == "input_image"]
            for name, url in zip(names, urls, strict=True):
                frames[name] = {"url": url, "step": n, "time": clock(n)}
                images.append(name)
        chapter["images"] = images
        chapter["time"] = clock(chapter["sources"][0]) if images else "Review"
        if images:
            featured = chapter.setdefault("featured", images[0])
            if "focus" in chapter:
                x, y, w, h = chapter.pop("focus")
                with Image.open(
                    io.BytesIO(base64.b64decode(frames[featured]["url"].split(",", 1)[1]))
                ) as im:
                    chapter["detail"] = data_uri(im.crop((x, y, x + w, y + h)))
    regions, paths = make_maps()
    metrics = json.loads(PINS["verifier"][0].read_text())["metrics"]
    passes = {name: printed_route(steps[step]) for name, step in [("first", 30), ("revised", 32)]}
    data = {
        "passes": passes,
        "title": "Trace the right coronary artery",
        "chapters": chapters,
        "frames": frames,
        "regions": regions,
        "paths": paths,
        "attempt": ATTEMPT,
        "metrics": metrics,
        "caseLabel": "BR-041   /   Coronary CTA",
        "runLabel": "GPT-6.2 Sol · high   /   02 Dec 2026",
        "task": "Follow the right coronary artery from its opening at the aorta into the right posterior descending artery.",
        "scoreRows": [
            ["Reference points within 1 mm", f"{100 * metrics['coverage_within_1mm']:.1f}% · ≥95%"],
            ["Submission distance, 95th percentile", f"{metrics['p95_distance_mm']:.2f} mm · ≤1"],
            ["Distal endpoint, 3D", f"{metrics['endpoint_errors_mm'][1]:.2f} mm · ≤5"],
        ],
        "reviewSource": "Frozen reference.npy, submitted centerline.npy and verifier/metrics.json. See Run sources for exact paths and SHA-256 digests.",
        "provenance": "Selected tool calls and original returned images from one completed BR-041 attempt. Times are elapsed from the task message. Play tour advances one chapter every 14 seconds. Source CTA crops and overlays were generated afterward from the frozen scan. The private reference first appears in the evaluator chapter.",
        "credit": "ImageCAS CTA, Xiaowei Xu and collaborators (Apache 2.0 source listing). Reference derived from corrected ImageCAS-X annotations, Bransby et al. (CC BY 4.0). Crops, projections and overlays are reader views of this public development case.",
        "pins": {k: {"path": str(p.relative_to(ROOT)), "sha256": h} for k, (p, h) in PINS.items()},
        "commands": {
            str(n): steps[n]["tool_calls"][0]["arguments"]["input"]
            for n in sorted({n for c in chapters for n in c["sources"]})
        },
    }
    static = []
    for c in chapters:
        url = (
            frames[c["featured"]]["url"]
            if c["images"]
            else static_comparison(regions["distal"], paths)
        )
        static.append(
            f'<section><h2>{html.escape(c["heading"])}</h2><img alt="{html.escape(c["legend"])}" src="{url}"><p>{html.escape(c["legend"])}</p><p>{html.escape(c["body"])}</p><pre>{html.escape(chr(10).join(c["code"]))}</pre><p>{html.escape(c["result"])}</p></section>'
        )
    template = (PLAYER / "player.html").read_text()
    page = template.replace("<!-- STATIC -->", "".join(static))
    page = page.replace("/* STYLE */", (PLAYER / "player.css").read_text())
    page = page.replace("/* PLAYER */", (PLAYER / "player.js").read_text())
    page = page.replace(
        "/* PAYLOAD */", json.dumps(data, separators=(",", ":")).replace("<", r"\u003c")
    )
    # Publish only after all evidence is decoded and the page is complete.
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(
        mode="w", encoding="utf-8", dir=output.parent, delete=False
    ) as temp:
        pending = Path(temp.name)
        try:
            temp.write(page)
            temp.close()
            pending.replace(output)
        finally:
            pending.unlink(missing_ok=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    build(parser.parse_args().output)
