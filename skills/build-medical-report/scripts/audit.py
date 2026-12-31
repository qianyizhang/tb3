"""Screen a standalone HTML report locally without executing it or printing case text."""

import argparse
import base64
import binascii
import hashlib
import json
import re
from collections import Counter
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote


class Report(HTMLParser):
    def __init__(self):
        super().__init__()
        self.ids = Counter()
        self.links = set()
        self.opening_links = set()
        self.articles = set()
        self.issues = set()
        self.lines = {}
        self.header = None
        self.headers = []
        self.cost = False
        self.filter = False
        self.script = False
        self.inline_images = 0
        self.heading = 0
        self.source_cards = 0
        self.readable = 0
        self.card_depth = 0
        self.cues = set()
        self.opening = True
        self.article_depth = 0
        self.dialogs = 0
        self.in_dialog = False
        self.terms = 0

    def flag(self, message):
        self.issues.add(message)
        line = self.getpos()[0]
        examples = self.lines.setdefault(message, [])
        if len(examples) < 5 and line not in examples:
            examples.append(line)

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        classes = set((attrs.get("class") or "").split())
        if ("alt" in attrs or "aria-label" in attrs) and re.search(
            r"""(?:alt|aria-label)\s*=\s*["'][^"']*<a\s""", self.get_starttag_text(), re.I
        ):
            self.flag("Link markup inside image or accessible label")
        name = attrs.get("id")
        if name:
            self.ids[name] += 1
        if tag == "article":
            self.opening = False
            self.article_depth += 1
            if name:
                self.articles.add(name)
        if self.article_depth:
            self.cues.update(classes & {"tracked", "missing", "uncertain", "cue"})
        if tag == "a":
            href = attrs.get("href") or ""
            if href.startswith("#") and len(href) > 1:
                target = unquote(href[1:])
                self.links.add(target)
                if self.opening:
                    self.opening_links.add(target)
        if tag == "details":
            if self.card_depth:
                self.card_depth += 1
            elif name and (name.startswith(("read-", "original-")) or name == "series"):
                self.card_depth = 1
                self.source_cards += 1
                self.structured = False
        if self.card_depth and (self.card_depth > 1 or tag in ("ul", "ol", "h4")):
            self.structured = True
        if tag == "script":
            self.script = (attrs.get("type") or "").lower() not in (
                "application/json",
                "application/ld+json",
            )
            if attrs.get("src"):
                self.flag("External script dependency")
        if tag == "img" and not (self.in_dialog and not attrs.get("src")):
            self.inline_images += 1
            if not (attrs.get("src") or "").startswith("data:image/"):
                self.flag("Non-embedded image")
            if "alt" not in attrs:
                self.flag("Image without alt attribute")
        if tag == "dialog":
            self.dialogs += 1
            self.in_dialog = True
        if tag == "dt":
            self.terms += 1
        if tag in ("h1", "h2", "h3", "h4", "h5", "h6"):
            level = int(tag[1])
            if level > self.heading + 1:
                self.flag("Skipped heading level")
            self.heading = level
        if self.opening:
            if classes & {"run-cost", "cost-note"}:
                self.cost = True
            if (
                tag == "button"
                and "aria-pressed" in attrs
                and (
                    "data-filter" in attrs
                    or attrs.get("value") in ("gain", "gap", "warning", "agreement")
                )
            ):
                self.filter = True
            if tag == "thead":
                self.header = []

    def handle_endtag(self, tag):
        if tag == "dialog":
            self.in_dialog = False
        if tag == "article":
            self.article_depth -= 1
        if tag == "script":
            self.script = False
        if tag == "thead" and self.header is not None:
            self.headers.append(" ".join(self.header).lower())
            self.header = None
        if tag == "details" and self.card_depth:
            self.card_depth -= 1
            if not self.card_depth and self.structured:
                self.readable += 1

    def handle_data(self, text):
        if self.script and re.search(r"data:image/[^;,]+;base64,[a-zA-Z0-9+/=]{256}", text):
            self.flag("Image bytes inside executable JavaScript")
        if self.header is not None:
            self.header.append(text)

    def result(self, series):
        if self.links - self.ids.keys():
            self.issues.add("Unresolved local fragment")
        if any(v > 1 for v in self.ids.values()):
            self.issues.add("Duplicate element ID")
        roles = [
            ("original", "report", "source"),
            ("solo", "single", "individual"),
            ("assessment", "judgment", "verdict"),
        ]
        if series:
            roles.append(("series", "joint", "longitudinal"))
        checks = {
            "comparison before first panel": any(
                all(any(word in h for word in role) for role in roles) for h in self.headers
            ),
            "cost panel or unavailable note before first panel": self.cost,
            "opening filters": self.filter,
            "structured original readings": self.source_cards > 0
            and self.readable == self.source_cards,
            "direct routes to all named articles": bool(self.articles)
            and self.articles <= self.opening_links,
            "inline or assessment cues inside articles": bool(self.cues),
        }
        return {
            "images": self.inline_images,
            "named_articles": len(self.articles),
            "directly_linked": len(self.articles & self.opening_links),
            "structured_readings": self.readable,
            "reading_cards": self.source_cards,
            "glossary_entries": self.terms,
            "dialogs": self.dialogs,
            "issues": sorted(self.issues),
            "example_lines": self.lines,
            "review": [k for k, v in checks.items() if not v],
        }


def images(html):
    """Compare unique embedded image bytes, including JSON neighbors and locators."""
    matches = re.finditer(r"data:image/[a-zA-Z0-9.+-]+;base64,([a-zA-Z0-9+/=]+)", html)
    return {hashlib.sha256(base64.b64decode(m[1], validate=True)).digest() for m in matches}


def audit(path, series, baseline=None):
    page = path.read_text(encoding="utf-8")
    parser = Report()
    parser.feed(page)
    parser.close()
    result = parser.result(series)
    if baseline:
        old_page = baseline.read_text(encoding="utf-8")
        old = Report()
        old.feed(old_page)
        old.close()
        missing = len(old.ids.keys() - parser.ids.keys())
        result["removed_ids"] = missing
        if missing:
            result["review"].append("Prior IDs removed · verify old deep links")
        try:
            previous, current = images(old_page), images(page)
        except binascii.Error:
            result["issues"].append("Invalid embedded base64")
        else:
            result["baseline_images"] = len(previous)
            result["unique_images"] = len(current)
            result["missing_images"] = len(previous - current)
            if previous - current:
                result["review"].append("Previously embedded images changed or missing")
    return result


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("report", type=Path)
    cli.add_argument("--series", action="store_true", help="Expect a series column")
    cli.add_argument(
        "--strict", action="store_true", help="Fail on unconfirmed structural checks too"
    )
    cli.add_argument(
        "--baseline",
        type=Path,
        help="Compare IDs and unique embedded images to an earlier HTML file",
    )
    args = cli.parse_args()
    result = audit(args.report, args.series, args.baseline)
    print(json.dumps(result, indent=2))
    if result["issues"] or (args.strict and result["review"]):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
