"""Price observed calls and merge overlapping trial intervals, entirely offline."""

from datetime import datetime
from decimal import ROUND_HALF_UP, Decimal
from html import escape
from urllib.parse import urlsplit

BUCKETS = ("input", "cached", "write", "output")


def duration(seconds):
    minutes, seconds = divmod(round(seconds), 60)
    hours, minutes = divmod(minutes, 60)
    return (f"{hours}h " if hours else "") + f"{minutes}m {seconds:02d}s"


def interval(run):
    start, end = (datetime.fromisoformat(run[key]) for key in ("start", "end"))
    if start.tzinfo is None or end.tzinfo is None or start > end:
        raise ValueError("Provide ordered, timezone-aware start and end times")
    return start.timestamp(), end.timestamp()


def elapsed(spans):
    end = None
    active = 0
    for a, b in sorted(spans):
        active += b - a if end is None else max(0, b - max(a, end))
        end = b if end is None else max(end, b)
    return active


def price(calls, rates):
    """Counts are disjoint. Use each call's tier, never a session-wide threshold."""
    if not calls:
        return None, None
    counts = [0] * 4
    cost = Decimal(0)
    for call in calls:
        values = [call[key] for key in BUCKETS]
        if any(type(v) is not int or v < 0 for v in values):
            raise ValueError("Expected nonnegative integer token counts")
        counts = [a + b for a, b in zip(counts, values, strict=True)]
        if not rates:
            continue
        threshold = rates.get("threshold")
        if threshold is None and "long" in rates:
            raise ValueError("A long rate needs an input threshold")
        if threshold is not None and (type(threshold) is not int or threshold < 0):
            raise ValueError("Invalid input threshold")
        tier = "long" if threshold is not None and sum(values[:3]) > threshold else "standard"
        if tier not in rates:
            raise ValueError(f"Missing {tier} rate for this request")
        for n, key in zip(values, BUCKETS, strict=True):
            rate = Decimal(str(rates[tier][key]))
            if not rate.is_finite() or rate < 0:
                raise ValueError("Invalid USD rate")
            cost += n * rate
    return counts, cost / 1_000_000 if rates else None


def dollars(value):
    if value is None:
        return "Unpriced"
    if 0 < value < Decimal("0.005"):
        return "<$0.01"
    rounded = value.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    return f"${rounded:,.2f}"


def rate_note(model, card):
    url = card["source"]
    parts = urlsplit(url)
    if parts.scheme != "https" or not parts.netloc:
        raise ValueError("Provide an HTTPS pricing source")

    def row(tier):
        prices = []
        for key in BUCKETS:
            value = Decimal(str(card[tier][key]))
            precision = max(2, -value.as_tuple().exponent)
            prices.append(f"${value:,.{precision}f}")
        return " / ".join(prices)

    long = (
        f" Above {card['threshold']:,} input tokens per request, {row('long')}."
        if "long" in card
        else ""
    )
    return f'<li><a href="{escape(url)}">{escape(model)}</a> · {row("standard")}.{long} Checked {escape(card["checked"])}.</li>'


def cost_panel(runs, rates, note=""):
    if not runs:
        return '<p class="cost-note">Runtime and token usage unavailable.</p>'
    lines = []
    spans = []
    total = Decimal(0)
    tokens = 0
    priced = observed = 0
    used = {}
    ids = set()
    groups = {}
    for r in runs:
        if not r["id"] or r["id"] in ids:
            raise ValueError("Each attempt needs a distinct ID")
        ids.add(r["id"])
        model = r["model"]
        card = rates.get(model)
        if card:
            used[model] = card
        counts, cost = price(r.get("calls"), card)
        a, b = interval(r)
        spans.append((a, b))
        group = groups.setdefault(r.get("group", "All"), [0, Decimal(0), True])
        group[0] += b - a
        if cost is not None:
            priced += 1
            total += cost
            group[1] += cost
        else:
            group[2] = False
        if counts:
            observed += 1
            tokens += sum(counts)
        cells = (
            "".join(f"<td>{n:,}</td>" for n in counts)
            if counts
            else '<td colspan="4">Usage unavailable</td>'
        )
        lines.append(
            f'<tr><th scope="row">{escape(r["label"])}</th><td>{escape(model)}</td><td>{duration(b - a)}</td>{cells}<td>{escape(dollars(cost))}</td></tr>'
        )
    n = len(runs)
    amount = (
        dollars(total)
        if priced == n
        else f"{dollars(total)} · {priced}/{n} priced"
        if priced
        else "Unpriced"
    )
    token_text = f"{tokens:,} tokens" if observed else "Tokens unavailable"
    if 0 < observed < n:
        token_text += f" · {observed}/{n} runs"
    breakdown = ""
    if len(groups) > 1:
        breakdown = (
            "<p>"
            + " &nbsp; · &nbsp; ".join(
                f"<b>{escape(k)}</b> {duration(t)} / {escape(dollars(v if complete else None))}"
                for k, (t, v, complete) in groups.items()
            )
            + "</p>"
        )
    pricing = ""
    if used:
        pricing = (
            "<p>USD per million tokens in table order (uncached input / cached reads / cache writes / output).</p><ul>"
            + "".join(rate_note(m, c) for m, c in used.items())
            + "</ul>"
        )
    return f"""<details class="run-cost">
    <summary><span>Time &amp; cost</span><span><b>{duration(elapsed(spans))}</b> active wall time</span>
    <span><b>{duration(sum(b - a for a, b in spans))}</b> summed runtime</span>
    <span>{token_text}</span><span><b>{escape(amount)}</b> API estimate</span></summary>
    {breakdown}
    <div class="cost-grid" role="region" aria-label="Time and token cost by run" tabindex="0"><table>
    <thead><tr><th>Read</th><th>Model</th><th>Time</th><th>Uncached</th><th>Cached</th><th>Writes</th><th>Output</th><th>Est. USD</th></tr></thead>
    <tbody>{"".join(lines)}</tbody></table></div>
    <p>Active wall time counts overlapping runs once and excludes idle gaps. Summed runtime adds each run. Totals use unrounded durations and token costs. Displayed rows may differ by rounding. Actual billing may differ.</p>
    <p>{escape(note)}</p>{pricing}</details>"""
