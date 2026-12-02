"""Render the authored Markdown subset shared by briefs and workbench pages."""

import html
import re
from collections.abc import Callable


def markdown(text: str, link: Callable[[str], str | None]) -> str:
    """Small escaped renderer for authored research prose; no raw HTML execution."""

    def inline(value: str) -> str:
        value = html.escape(value)

        def image(m: re.Match[str]) -> str:
            url = link(html.unescape(m[2]))
            return (
                f'<img loading="lazy" alt="{m[1]}" src="{html.escape(url, quote=True)}">'
                if url
                else f'<span class="unavailable">{m[1]} (local artifact unavailable)</span>'
            )

        value = re.sub(r"!\[([^\]]*)\]\(([^)]+)\)", image, value)

        def anchor(m: re.Match[str]) -> str:
            url = link(html.unescape(m[2]))
            return (
                f'<a href="{html.escape(url, quote=True)}">{m[1]}</a>'
                if url
                else f'<span class="unavailable">{m[1]} (local artifact)</span>'
            )

        value = re.sub(r"\[([^\]]*)\]\(([^)]+)\)", anchor, value)
        value = re.sub(r"`([^`]+)`", r"<code>\1</code>", value)
        value = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", value)
        return re.sub(r"(?<!\*)\*([^*]+)\*(?!\*)", r"<em>\1</em>", value)

    lines = text.splitlines()
    out = []
    i = 0
    heading_ids = set()
    while i < len(lines):
        line = lines[i]
        if line.startswith("```"):
            language = line[3:]
            block = []
            i += 1
            while i < len(lines) and not lines[i].startswith("```"):
                block.append(lines[i])
                i += 1
            out.append(
                "<details><summary>Workflow diagram source</summary>"
                if language == "mermaid"
                else ""
            )
            out.append("<pre><code>" + html.escape("\n".join(block)) + "</code></pre>")
            if language == "mermaid":
                out.append("</details>")
        elif re.match(r"^#{1,6} ", line):
            level = len(line) - len(line.lstrip("#"))
            title = line[level + 1 :]
            slug = re.sub(r"[^\w\s-]", "", title.lower()).replace(" ", "-") or "section"
            identifier, suffix = slug, 0
            while identifier in heading_ids:
                suffix += 1
                identifier = f"{slug}-{suffix}"
            heading_ids.add(identifier)
            out.append(f'<h{level} id="{identifier}">' + inline(title) + f"</h{level}>")
        elif line.startswith("|"):
            table = []
            while i < len(lines) and lines[i].startswith("|"):
                parts = [x.strip() for x in lines[i].strip("|").split("|")]
                if not all(re.fullmatch(r":?-+:?", x) for x in parts):
                    table.append(parts)
                i += 1
            out.append('<div class="table"><table>')
            for n, row in enumerate(table):
                tag = "th" if n == 0 else "td"
                out.append("<tr>" + "".join(f"<{tag}>{inline(x)}</{tag}>" for x in row) + "</tr>")
            out.append("</table></div>")
            continue
        elif line.startswith(("- ", "* ")):
            out.append("<ul>")
            while i < len(lines) and lines[i].startswith(("- ", "* ")):
                out.append("<li>" + inline(lines[i][2:]) + "</li>")
                i += 1
            out.append("</ul>")
            continue
        elif line.strip():
            paragraph = [line]
            i += 1
            while (
                i < len(lines)
                and lines[i].strip()
                and not lines[i].startswith(("#", "```", "|", "- "))
            ):
                paragraph.append(lines[i])
                i += 1
            out.append("<p>" + inline(" ".join(paragraph)) + "</p>")
            continue
        i += 1
    return "\n".join(out)
