"""Render the author's explicit point checks without deriving a verdict from prose."""

from html import escape

from costs import dollars, duration, interval, price

TYPES = {
    "point": "Full point",
    "range": "Slice range",
    "description": "Description only",
    "unmatched": "No matched point",
    "disputed": "Disputed match",
    "group": "Regional or grouped description",
}


def location_row(cells, labels, counts):
    if not any("location" in cell for cell in cells.values()):
        return ""
    row = []
    for label in labels:
        evidence = cells[label].get("location")
        if evidence is None:
            row.append("<td>Outside sample</td>")
            continue
        if set(evidence) != set(counts):
            raise ValueError("Each selected site-date needs the same reader roles")
        parts = []
        for role, bucket in counts.items():
            category = evidence[role]
            if category not in TYPES:
                raise ValueError("Unknown location evidence")
            bucket[category] += 1
            parts.append(f"<b>{role.title()}</b> · {TYPES[category]}")
        row.append(f"<td>{'<br>'.join(parts)}</td>")
    return '<tr class="locations"><th scope="row">Final locations</th>' + "".join(row) + "</tr>"


def location_summary(counts, rule):
    total = sum(counts["solo"].values())
    if not total:
        return ""
    if not rule.strip():
        raise ValueError("Specify the point rule, sampling and accepted answer formats")
    parts = []
    for role, bucket in counts.items():
        rest = ", ".join(
            f"{name} ({bucket[key]})"
            for key, name in TYPES.items()
            if key != "point" and bucket[key]
        )
        parts.append(
            f"<b>{role.title()} {bucket['point']}/{total}</b>" + (f" · {rest}" if rest else "")
        )
    unit = "pair" if total == 1 else "pairs"
    return f'<div class="point-check"><b>Final answers · Full-point matches across {total} selected site-date {unit}</b><p>{"<br>".join(parts)}</p><p class="limit">{escape(rule)}</p></div>'


STAGES = {
    "measured": "Measured",
    "inspected": "Inspected",
    "displayed": "Displayed candidate",
    "automated": "Automated candidate",
}


def trace_row(cells, labels, roles):
    if not any("trace" in cell for cell in cells.values()):
        return ""
    row = []
    for label in labels:
        evidence = cells[label].get("trace", {})
        if not set(evidence) <= set(roles):
            raise ValueError("Trace role must name a reader in this comparison")
        parts = []
        for role, entry in evidence.items():
            if not entry.get("source", "").strip() or not entry.get("note", "").strip():
                raise ValueError("Trace evidence needs a source locator and observation")
            stage = STAGES[entry["stage"]]
            parts.append(
                f"<b>{role.title()} · {stage}</b><br>{escape(entry['note'])}<br><small>{escape(entry['source'])}</small>"
            )
        row.append("<td>" + ("<br>".join(parts) or "No trace check shown") + "</td>")
    return '<tr class="trace"><th scope="row">During review</th>' + "".join(row) + "</tr>"


def reading_costs(runs, rates):
    result = {}
    for r in runs:
        a, b = interval(r)
        counts, cost = price(r.get("calls"), rates.get(r["model"]))
        tokens = f"{sum(counts):,} tokens" if counts else "Usage unavailable"
        result[r["id"]] = (
            f'<p class="limit">{escape(r["model"])} · {duration(b - a)} · {tokens} · {escape(dollars(cost))} API estimate</p>'
        )
    return result
