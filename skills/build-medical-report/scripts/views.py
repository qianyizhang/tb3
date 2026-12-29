"""Embed local, orientation-normalized display crops and keep marks in crop coordinates."""

import base64
import math
from html import escape

COLORS = {"amber": "#ffcf55", "cyan": "#78e9ea"}


def dimensions(data):
    if data.startswith(b"\x89PNG\r\n\x1a\n") and data[12:16] == b"IHDR" and len(data) >= 33:
        return "png", int.from_bytes(data[16:20]), int.from_bytes(data[20:24])
    if data.startswith(b"\xff\xd8"):
        pos = 2
        while pos + 4 <= len(data) and data[pos] == 255:
            pos += 1
            while pos < len(data) and data[pos] == 255:
                pos += 1
            if pos + 3 > len(data) or data[pos] in (0xDA, 0xD9):
                break
            marker = data[pos]
            pos += 1
            size = int.from_bytes(data[pos : pos + 2])
            if size < 2 or pos + size > len(data):
                break
            if marker in (0xC0, 0xC1, 0xC2) and size >= 8:
                return (
                    "jpeg",
                    int.from_bytes(data[pos + 5 : pos + 7]),
                    int.from_bytes(data[pos + 3 : pos + 5]),
                )
            pos += size
    raise ValueError("Expected a PNG or baseline/progressive JPEG header")


def image_data(root, name):
    path = (root / name).resolve()
    if not path.is_relative_to(root) or path.suffix.lower() not in {".png", ".jpg", ".jpeg"}:
        raise ValueError("Use a PNG or JPEG within the private input directory")
    data = path.read_bytes()
    mime, w, h = dimensions(data)
    if min(w, h) < 1:
        raise ValueError("Invalid crop dimensions")
    return f"data:image/{mime};base64,{base64.b64encode(data).decode()}", w, h


def percent(number):
    if type(number) not in (int, float) or not math.isfinite(number) or not 0 <= number <= 100:
        raise ValueError("Expected a percentage in [0,100]")
    return number / 100


def overlay(view, w, h):
    marks = view.get("marks", [])
    if "arrow" in view:
        if marks:
            raise ValueError("Choose marks or a single arrow")
        # Preserve the original v1.0 contract for an explicitly positioned tip.
        marks = [{"kind": "arrow", "at": view["arrow"], "gap": 0, "legend": view["legend"]}]
    layers = []
    legends = []
    unit = min(w, h) / 100
    for mark in marks:
        kind = mark["kind"]
        ink = mark.get("color", "amber")
        color = COLORS[ink]
        x, y = map(percent, mark["at"])
        x, y = x * w, y * h
        if kind == "landmark":
            layers.append(
                f'<text class="landmark" x="{x}" y="{y}" font-size="{unit * 5}" text-anchor="middle" fill="{color}" stroke="#142538" stroke-width="{unit}" paint-order="stroke">{escape(mark["label"])}</text>'
            )
            continue
        if kind == "arrow":
            dx = 1 if x > w / 2 else -1
            dy = 1 if y > h / 2 else -1
            gap = percent(mark.get("gap", 6)) * min(w, h) / math.sqrt(2)
            x -= gap * dx
            y -= gap * dy
            if not (0 <= x - 18 * unit * dx <= w and 0 <= y - 18 * unit * dy <= h):
                raise ValueError("Arrow extends outside the crop")
            shape = f'path d="M{x - 18 * unit * dx} {y - 18 * unit * dy}L{x} {y}l{-6 * unit * dx} 0M{x} {y}l0 {-6 * unit * dy}"'
        elif kind in {"circle", "box"}:
            r = percent(mark["radius"]) * min(w, h)
            if not 0 < r <= min(x, w - x, y, h - y):
                raise ValueError("Marker extends outside the crop")
            shape = (
                f'circle cx="{x}" cy="{y}" r="{r}"'
                if kind == "circle"
                else f'rect x="{x - r}" y="{y - r}" width="{2 * r}" height="{2 * r}"'
            )
        else:
            raise ValueError("Unsupported mark")
        for stroke, weight in (("#13222c", 2.4), (color, 1.3)):
            layers.append(f'<{shape} stroke="{stroke}" stroke-width="{unit * weight}"/>')
        legends.append(f"{ink.title()} {kind} · {escape(mark['legend'])}")
    svg = (
        f'<svg viewBox="0 0 {w} {h}" fill="none" aria-hidden="true">{"".join(layers)}</svg>'
        if layers
        else ""
    )
    return svg, " · ".join(legends)


def picture(cell, label, root, stacks):
    view = cell.get("view")
    metric = f"<strong>{escape(cell['metric'])}</strong>" if cell.get("metric") else ""
    if not view:
        return metric + "View unavailable"
    src, w, h = image_data(root, view["file"])
    svg, legend = overlay(view, w, h)
    frames = {}
    for entry in view.get("slices", []):
        offset = entry["offset"]
        if type(offset) is not int or not offset or offset in frames:
            raise ValueError("Use unique nonzero integer slice offsets")
        url, sw, sh = image_data(root, entry["file"])
        if (sw, sh) != (w, h):
            raise ValueError("Adjacent slices must match the center dimensions")
        frames[offset] = [url, entry["source"]]
    locator = None
    if "locator" in view:
        item = view["locator"]
        url, lw, lh = image_data(root, item["file"])
        x, y, bw, bh = map(percent, item["box"])
        if bw <= 0 or bh <= 0 or x + bw > 1 or y + bh > 1:
            raise ValueError("The locator box must fit the overview")
        locator = {
            "url": url,
            "source": item["source"],
            "alt": item["alt"],
            "w": lw,
            "h": lh,
            "box": [x * lw, y * lh, bw * lw, bh * lh],
        }
    index = len(stacks)
    stacks.append({"slices": frames, "locator": locator})
    note = escape(view["source"]) + (" · " + legend if legend else "")
    return f'<button type="button" class="zoom" disabled data-index="{index}" data-offsets="{",".join(map(str, frames))}" data-locator="{int(locator is not None)}" data-label="{escape(label)}" aria-label="View {escape(label)}"><span class="image"><img width="{w}" height="{h}" src="{src}" alt="{escape(view["alt"])}">{svg}</span>{metric}</button><small>{note}</small>'
