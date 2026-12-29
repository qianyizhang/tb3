"""Build a private standalone report from reviewed, local evidence."""

import argparse
import base64
import json
import math
from html import escape
from pathlib import Path
from string import Template

from costs import cost_panel

ASSETS = Path(__file__).resolve().parents[1] / "assets"
ICONS = {"gain": "+", "gap": "\u2212", "warning": "!", "agreement": "="}
CUES = {"tracked", "missing", "uncertain"}


def cue(status):
    return f'<span class="cue {status}"><i aria-hidden="true">{ICONS[status]}</i>{status.title()}</span>'


def spans(value):
    if isinstance(value, str):
        return escape(value)
    chunks = []
    for item in value:
        if isinstance(item, str):
            chunks.append(escape(item))
            continue
        if item["cue"] not in CUES:
            raise ValueError("Unknown inline cue")
        chunks.append(f'<strong class="{item["cue"]}">{escape(item["text"])}</strong>')
    return "".join(chunks)


def picture(view, label, root):
    if not view:
        return "View unavailable"
    path = (root / view["file"]).resolve()
    if not path.is_relative_to(root) or path.suffix.lower() not in {".png", ".jpg", ".jpeg"}:
        raise ValueError("Use a PNG or JPEG within the private input directory")
    data = path.read_bytes()
    mime = (
        "png"
        if data.startswith(b"\x89PNG\r\n\x1a\n")
        else "jpeg"
        if data.startswith(b"\xff\xd8\xff")
        else None
    )
    if not mime:
        raise ValueError("Expected a PNG or JPEG image")
    src = base64.b64encode(data).decode()
    guide = ""
    if "arrow" in view:
        x, y = view["arrow"]
        if not all(type(n) in (float, int) and math.isfinite(n) and 0 <= n <= 100 for n in (x, y)):
            raise ValueError("Arrow tips use percentage coordinates in [0,100]")
        dx = 1 if x > 50 else -1
        dy = 1 if y > 50 else -1
        path_d = f"M{x - 18 * dx} {y - 18 * dy}L{x} {y}l{-6 * dx} 0M{x} {y}l0 {-6 * dy}"
        guide = f'<svg viewBox="0 0 100 100" preserveAspectRatio="none" aria-hidden="true"><path d="{path_d}" fill="none" stroke="#13222c" stroke-width="2.4"/><path d="{path_d}" fill="none" stroke="#ffcf55" stroke-width="1.3"/></svg>'
    note = escape(view["source"])
    if guide:
        note += " · Amber arrow · " + escape(view["legend"])
    return f'<button class="zoom" disabled aria-label="View {escape(label)}"><span class="image"><img src="data:image/{mime};base64,{src}" alt="{escape(view["alt"])}">{guide}</span></button><small>{note}</small>'


def originals(label, docs):
    columns = []
    for role, doc in docs:
        regions = "".join(
            f"<details><summary>{escape(region)}</summary><p>{escape(text)}</p></details>"
            for region, text in doc.get("regions", {}).items()
        )
        columns.append(
            f"<div><h3>{role}</h3><p>{escape(doc['impression'])}</p>{regions}<details><summary>Verbatim text</summary><pre>{escape(doc['text'])}</pre></details></div>"
        )
    return f'<summary>{escape(label)}</summary><div class="columns">{"".join(columns)}</div>'


def render(data, root):
    exams = data["exams"]
    findings = data["findings"]
    if not exams or not findings:
        raise ValueError("Supply at least one exam and finding")
    labels = [e["label"] for e in exams]
    if len(set(labels)) != len(labels):
        raise ValueError("Use distinct exam labels in chronological order")
    series = data.get("series")
    if series and len(exams) < 2:
        raise ValueError("A series read requires at least two exams")
    context = []
    sources = []
    for i, e in enumerate(exams):
        context.append(
            f'<div><a href="#read-{i}">{escape(e["label"])}</a><p>{escape(e["emphasis"])}</p></div>'
        )
        cols = [("Original", e["original"]), ("Solo", e["solo"])]
        sources.append(f'<details id="read-{i}">{originals(e["label"], cols)}</details>')
    if series:
        sources.append(
            f'<details id="series">{originals("Series answer", [("Series", series)])}</details>'
        )
    rows = []
    panels = []
    statuses = []
    for i, f in enumerate(findings):
        status = f["status"]
        statuses.append(status)
        title = escape(f["title"])
        review = spans(f["assessment"])
        joint = f"<td>{spans(f['series'])}</td>" if series else ""
        if not series and "series" in f:
            raise ValueError("Provide the series answer before citing a series read")
        rows.append(
            f'<tr data-status="{status}"><th scope="row"><a href="#item-{i}">{title} ↘</a></th><td>{spans(f["original"])}</td><td>{spans(f["solo"])}</td>{joint}<td>{cue(status)}<br>{review}</td></tr>'
        )
        cells = f["exams"]
        if set(cells) != set(labels):
            raise ValueError(f"{title} needs one entry per exam label")
        head = "".join(f'<th scope="col">{escape(k)}</th>' for k in labels)
        matrix = []
        if any(c.get("view") for c in cells.values()):
            views = "".join(f"<td>{picture(cells[k].get('view'), k, root)}</td>" for k in labels)
            matrix.append(f'<tr class="images"><th scope="row">View</th>{views}</tr>')
        for role in ("original", "solo"):
            entries = "".join(f"<td>{spans(cells[k][role])}</td>" for k in labels)
            matrix.append(f'<tr><th scope="row">{role.title()}</th>{entries}</tr>')
        if series:
            matrix.append(
                f'<tr><th scope="row">Series</th><td colspan="{len(labels)}">{spans(f["series"])}</td></tr>'
            )
        panels.append(f"""<article id="item-{i}"><h3>{title}</h3><p>{cue(status)} · {review}</p>
        <p class="limit">{escape(f["limit"])}</p>
        <div class="scroll matrix" role="region" aria-label="{title}" tabindex="0"><table><thead><tr><th>Exam</th>{head}</tr></thead><tbody>{"".join(matrix)}</tbody></table></div>
        <details><summary>Evidence and checks</summary><p>{escape(f["check"])}</p></details></article>""")
    filters = f'<button value="" aria-pressed="true">All {len(rows)}</button>'
    filters += "".join(
        f'<button value="{s}" aria-pressed="false">{cue(s)} {statuses.count(s)}</button>'
        for s in ICONS
        if s in statuses
    )
    notes = "".join(
        f"<details><summary>{escape(k)}</summary><pre>{escape(v)}</pre></details>"
        for k, v in data.get("notes", {}).items()
    )
    return Template((ASSETS / "report.html").read_text()).substitute(
        title=escape(data["title"]),
        mode="Single exam" if len(labels) == 1 else "Longitudinal review",
        scope=escape(data["scope"]),
        takeaway=escape(data["takeaway"]),
        limits=escape(data["limits"]),
        context="".join(context),
        series="<th>Series</th>" if series else "",
        cost=cost_panel(data.get("runs", []), data.get("rates", {}), data.get("cost_note", "")),
        rows="".join(rows),
        panels="".join(panels),
        filters=filters,
        originals="".join(sources),
        method=escape(data["method"]),
        notes=notes,
        style=(ASSETS / "report.css").read_text() + (ASSETS / "costs.css").read_text(),
        script=(ASSETS / "report.js").read_text(),
    )


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("input", type=Path)
    cli.add_argument("output", type=Path)
    args = cli.parse_args()
    try:
        page = render(
            json.loads(args.input.read_text(encoding="utf-8")), args.input.resolve().parent
        )
        with args.output.open("x", encoding="utf-8") as out:
            out.write(page)
    except (KeyError, TypeError, ValueError, OSError) as exc:
        cli.error(str(exc))


if __name__ == "__main__":
    main()
