"""Build a private standalone report from reviewed, local evidence."""

import argparse
import json
import re
from collections import Counter
from datetime import date
from html import escape
from pathlib import Path
from string import Template

from comparison import location_row, location_summary, reading_costs, trace_row
from costs import cost_panel
from views import picture

ASSETS = Path(__file__).resolve().parents[1] / "assets"
ICONS = {"gain": "+", "gap": "\u2212", "warning": "!", "agreement": "="}
CUES = {"tracked", "missing", "uncertain"}


def cue(status):
    return f'<span class="cue {status}"><i aria-hidden="true">{ICONS[status]}</i>{status.title()}</span>'


def spans(value, terms):
    if isinstance(value, str):
        return terms(value)
    chunks = []
    for item in value:
        if isinstance(item, str):
            chunks.append(terms(item))
            continue
        if item["cue"] not in CUES:
            raise ValueError("Unknown inline cue")
        chunks.append(f'<strong class="{item["cue"]}">{terms(item["text"])}</strong>')
    return "".join(chunks)


def timeline(exams):
    if not any(e.get("date") for e in exams):
        return ""
    dates = [date.fromisoformat(e["date"]) for e in exams]
    if dates != sorted(dates):
        raise ValueError("Expected chronological exam dates")
    ticks = []
    captions = []
    days = (dates[-1] - dates[0]).days
    for i, (exam, day) in enumerate(zip(exams, dates, strict=True)):
        percent = 100 * (day - dates[0]).days / max(1, days)
        ticks.append(f'<i style="left:{percent}%"></i>')
        gap = f"+{(day - dates[i - 1]).days}d · " if i else ""
        captions.append(f"<span>{gap}<b>{escape(exam['label'])}</b> · {day.isoformat()}</span>")
    axis = '<div class="axis" aria-hidden="true">' + "".join(ticks) + "</div>" if days else ""
    return '<div class="timeline">' + axis + "".join(captions) + "</div>"


def glossary_links(glossary):
    ids = {key: f"term-{i}" for i, key in enumerate(glossary)}
    entries = "".join(
        f'<dt id="{ids[k]}">{escape(v["term"])}</dt><dd>{escape(v["definition"])}</dd>'
        for k, v in glossary.items()
    )

    def terms(text):
        def link(match):
            word, key = match.groups()
            return f'<a class="term" href="#{ids[key]}">{escape(word)}</a>'

        return re.sub(r"\[([^|\]\n]+)\|([a-z0-9-]+)\]", link, escape(text))

    return (
        terms,
        f'<section id="glossary"><h2>Glossary</h2><dl>{entries}</dl></section>' if entries else "",
    )


def originals(label, docs, costs):
    columns = []
    for role, doc in docs:
        regions = "".join(
            f"<details><summary>{escape(region)}</summary><p>{escape(text)}</p></details>"
            for region, text in doc.get("regions", {}).items()
        )
        meta = costs[doc["run_id"]] if "run_id" in doc else ""
        columns.append(
            f"<div><h3>{role}</h3>{meta}<h4>Impression</h4><p>{escape(doc['impression'])}</p>{regions}<details><summary>Verbatim text</summary><pre>{escape(doc['text'])}</pre></details></div>"
        )
    return f'<summary>{escape(label)}</summary><div class="columns">{"".join(columns)}</div><a class="return" href="#summary">Back to summary ↑</a>'


def render(data, root):
    terms, glossary = glossary_links(data.get("glossary", {}))

    def rich(value):
        return spans(value, terms)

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
    costs = reading_costs(data.get("runs", []), data.get("rates", {}))
    counts = {"solo": Counter()}
    if series:
        counts["series"] = Counter()
    context = []
    sources = []
    for i, e in enumerate(exams):
        context.append(
            f'<div><a href="#read-{i}">{escape(e["label"])}</a><p>{terms(e["emphasis"])}</p></div>'
        )
        cols = [("Original", e["original"]), ("Solo", e["solo"])]
        sources.append(f'<details id="read-{i}">{originals(e["label"], cols, costs)}</details>')
    if series:
        sources.append(
            f'<details id="series">{originals("Series answer", [("Series", series)], costs)}</details>'
        )
    rows = []
    panels = {}
    stacks = []
    grouped = any(f.get("section") for f in findings)
    links = []
    statuses = []
    for i, f in enumerate(findings):
        status = f["status"]
        statuses.append(status)
        title = escape(f["title"])
        review = rich(f["assessment"])
        joint = f"<td>{rich(f['series'])}</td>" if series else ""
        if not series and "series" in f:
            raise ValueError("Provide the series answer before citing a series read")
        rows.append(
            f'<tr data-status="{status}"><th scope="row"><a href="#item-{i}">{title} ↘</a></th><td>{rich(f["original"])}</td><td>{rich(f["solo"])}</td>{joint}<td>{cue(status)}<br>{review}</td></tr>'
        )
        cells = f["exams"]
        if set(cells) != set(labels):
            raise ValueError(f"{title} needs one entry per exam label")
        head = "".join(
            f'<th scope="col" data-date="{escape(e.get("date", ""))}"><a href="#read-{index}">{escape(e["label"])}</a></th>'
            for index, e in enumerate(exams)
        )
        matrix = []
        toggle = ""
        if any(c.get("view") for c in cells.values()):
            views = "".join(f"<td>{picture(cells[k], k, root, stacks)}</td>" for k in labels)
            if "<svg " in views:
                toggle = '<button type="button" class="toggle" aria-pressed="true" hidden>Hide marks</button>'
            matrix.append(f'<tr class="images"><th scope="row">View</th>{views}</tr>')
        elif any(c.get("metric") for c in cells.values()):
            metrics = "".join(
                f"<td><strong>{escape(cells[k].get('metric', '—'))}</strong></td>" for k in labels
            )
            matrix.append(f'<tr><th scope="row">Metric</th>{metrics}</tr>')
        for role in ("original", "solo"):
            entries = "".join(f"<td>{rich(cells[k][role])}</td>" for k in labels)
            matrix.append(f'<tr><th scope="row">{role.title()}</th>{entries}</tr>')
        if series:
            matrix.append(
                f'<tr><th scope="row"><a href="#series">Series</a></th><td colspan="{len(labels)}">{rich(f["series"])}</td></tr>'
            )
        matrix.append(location_row(cells, labels, counts))
        matrix.append(trace_row(cells, labels, counts))
        group = f.get("section", "Other") if grouped else ""
        panels.setdefault(
            group, []
        ).append(f"""<article id="item-{i}"><h3>{title}</h3><p>{cue(status)} · {review}</p>
        <p class="limit">{terms(f["limit"])}</p>{toggle}
        <div class="scroll matrix" role="region" aria-label="{title}" tabindex="0"><table><thead><tr><th>Exam</th>{head}</tr></thead><tbody>{"".join(matrix)}</tbody></table></div>
        <details><summary>Evidence and checks</summary><div class="checks"><div><b>Assessment</b><p>{review}</p></div><div><b>Image or source check</b><p>{terms(f["check"])}</p></div><div><b>Limit</b><p>{terms(f["limit"])}</p></div></div></details></article>""")
    blocks = []
    for i, (name, items) in enumerate(panels.items(), 1):
        if grouped:
            links.append(f'<a href="#section-{i}">{escape(name)}</a>')
            blocks.append(f'<h2 id="section-{i}">{i:02d} · {escape(name)}</h2>')
        blocks.extend(items)
    if glossary:
        links.append('<a href="#glossary">Glossary</a>')
    filters = f'<button type="button" value="" aria-pressed="true">All {len(rows)}</button>'
    filters += "".join(
        f'<button type="button" value="{s}" aria-pressed="false">{cue(s)} {statuses.count(s)}</button>'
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
        takeaway=terms(data["takeaway"]),
        limits=terms(data["limits"]),
        context="".join(context),
        series="<th>Series</th>" if series else "",
        cost=cost_panel(data.get("runs", []), data.get("rates", {}), data.get("cost_note", "")),
        point_check=location_summary(counts, data.get("point_rule", "")),
        trace_note=(
            '<p class="limit">Trace checks show intermediate work. A displayed candidate alone cannot establish recognition. Only the final answers contribute to reported point counts.</p>'
            if any("trace" in c for f in findings for c in f["exams"].values())
            else ""
        ),
        coverage=f"{len(rows)} {'finding' if len(rows) == 1 else 'findings'} · {len(exams)} {'exam' if len(exams) == 1 else 'exams'}",
        rows="".join(rows),
        panels="".join(blocks),
        timeline=timeline(exams),
        glossary=glossary,
        links="".join(links),
        series_link='<a class="series-link" href="#series">Read the series answer ↘</a>'
        if series
        else "",
        stacks=json.dumps(stacks, separators=(",", ":")).replace("<", r"\u003c"),
        filters=filters,
        originals="".join(sources),
        method=terms(data["method"]),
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
