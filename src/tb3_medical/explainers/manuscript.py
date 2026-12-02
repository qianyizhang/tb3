"""Read canonical manuscript bytes and parse their fenced authoring syntax."""

import hashlib
import re
from dataclasses import dataclass
from pathlib import Path
from typing import cast

import yaml  # type: ignore[import-untyped]

from .. import storage


class UniqueLoader(yaml.SafeLoader):  # type: ignore[misc]
    # PyYAML is confined to the untyped parse boundary; Pydantic checks its output.
    """Reject duplicate keys instead of silently keeping the last occurrence."""


def _mapping(loader: UniqueLoader, node: yaml.MappingNode) -> dict[str, object]:
    result: dict[str, object] = {}
    for key_node, value_node in node.value:
        key = loader.construct_object(key_node)
        if not isinstance(key, str) or key in result:
            raise ValueError(f"Duplicate or non-string YAML key: {key}")
        result[key] = loader.construct_object(value_node)
    return result


UniqueLoader.add_constructor(yaml.resolver.BaseResolver.DEFAULT_MAPPING_TAG, _mapping)


@dataclass(frozen=True)
class StoryDocument:
    """Parsed authoring syntax; recipe models validate its values without reading files."""

    header: dict[str, object]
    beats: tuple[dict[str, object], ...]

    @property
    def schema(self) -> int:
        version = self.header.get("schema")
        if type(version) is not int or version not in (1, 2):
            raise ValueError("Story schema must be the integer 1 or 2")
        return version


def parse_document(raw: str) -> StoryDocument:
    # Normalize line endings for syntax only. Compilation hashes and copies original bytes.
    raw = raw.replace("\r\n", "\n")
    match = re.match(r"\A---\n(.*?)\n---\n", raw, re.S)
    if not match:
        raise ValueError("Expected YAML frontmatter")

    def mapping(text: str, context: str) -> dict[str, object]:
        value = yaml.load(text, Loader=UniqueLoader)
        if not isinstance(value, dict):
            raise ValueError(f"Expected {context} mapping")
        return cast(dict[str, object], value)

    header = mapping(match[1], "frontmatter")
    if "beats" in header:
        raise ValueError("Beats belong in fenced blocks")
    # A small fence scanner keeps examples inside other code fences out of the story.
    beats = []
    fence: str | None = None
    block: list[str] | None = None
    for line in raw[match.end() :].splitlines():
        if fence is not None:
            if re.fullmatch(re.escape(fence) + r"\s*", line):
                if block is not None:
                    beats.append(mapping("\n".join(block), "beat"))
                fence, block = None, None
            elif block is not None:
                block.append(line)
        elif opening := re.match(r"^(`{3,}|~{3,})(.*)$", line):
            fence, info = opening.groups()
            if info.strip() == "beat":
                if fence != "```" or info != "beat":
                    raise ValueError("Unclosed or malformed beat block")
                block = []
            elif info.strip().startswith("beat"):
                raise ValueError("Unclosed or malformed beat block")
    if block is not None:
        raise ValueError("Unclosed or malformed beat block")
    document = StoryDocument(header, tuple(beats))
    _ = document.schema  # Validate before dispatch, including direct parse callers.
    return document


@dataclass(frozen=True)
class StorySource:
    path: str
    sha256: str
    document: StoryDocument

    @classmethod
    def read(cls, root: Path, path: Path) -> "StorySource":
        relative = path.relative_to(root.absolute()) if path.is_absolute() else path
        raw = storage.inside(root, relative).read_bytes()
        text = raw.decode().replace("\r\n", "\n").replace("\r", "\n")
        if "[[AUTHOR:" in text:
            raise ValueError("Unfinished story draft: replace every [[AUTHOR:...]] field")
        return cls(relative.as_posix(), hashlib.sha256(raw).hexdigest(), parse_document(text))
