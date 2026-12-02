"""Verify explicitly built frontend assets before assembling portable publications."""

from __future__ import annotations

import argparse
import json
from collections.abc import Sequence
from pathlib import Path

from . import storage
from .frontend_assets import (
    BUILD_DIR as BUILD_DIR,
)
from .frontend_assets import (
    BUILD_INPUTS as BUILD_INPUTS,
)
from .frontend_assets import (
    ENTRIES as ENTRIES,
)
from .frontend_assets import (
    SHA256 as SHA256,
)
from .frontend_assets import (
    SHARED_INPUTS as SHARED_INPUTS,
)
from .frontend_assets import (
    Entry as Entry,
)
from .frontend_assets import (
    EntryBuild as EntryBuild,
)
from .frontend_assets import (
    assets as assets,
)
from .frontend_assets import (
    directory_files as directory_files,
)
from .frontend_assets import (
    identity as identity,
)
from .frontend_assets import (
    load_entry as load_entry,
)

SOURCE_TREES = ("presentation/frontend", "presentation/assets", "presentation/task-explorer")


def build_snapshot(root: Path) -> dict[str, object]:
    """Pre-build inventory; only consumed files enter an entry's freshness identity."""
    names = set(SHARED_INPUTS)
    for folder in SOURCE_TREES:
        names.update(directory_files(root, folder))
    index_name = "presentation/assets/teaching-prefabs.json"
    index = json.loads((root / index_name).read_text())
    packs = []
    for pack in index.get("packs", {}).values():
        manifest = Path(pack["manifest"])
        retained = [
            manifest.as_posix(),
            *(str(manifest.parent / p) for p in pack["retained_files"]),
        ]
        packs.append(retained)
        names.update(retained)
    return {
        "inputs": {name: storage.sha(storage.inside(root, name)) for name in sorted(names)},
        "shared": list(SHARED_INPUTS),
        "packs": packs,
    }


def input_hashes(root: Path) -> dict[str, str]:
    paths = [root / name for name in BUILD_INPUTS]
    paths.extend(
        path
        for folder in ("presentation/frontend", "presentation/assets/teaching")
        for path in (root / folder).rglob("*")
        if path.is_file() and path.suffix in {".ts", ".tsx", ".css", ".js"}
    )
    paths.extend(
        path
        for folder in (
            "presentation/task-explorer/anatomy",
            "presentation/assets/teaching-fixtures",
        )
        for path in (root / folder).rglob("*")
        if path.is_file()
    )
    # Source-derived packs can live outside the legacy anatomy/fixture folders.
    # Pin their declared inputs too, so a changed slice or private reveal cannot
    # silently reuse a bundle that still embeds older bytes.
    index = json.loads((root / "presentation/assets/teaching-prefabs.json").read_text())
    for pack in index.get("packs", {}).values():
        manifest = root / pack["manifest"]
        paths.append(manifest)
        paths.extend(manifest.parent / name for name in pack["retained_files"])
    return {path.relative_to(root).as_posix(): storage.sha(path) for path in sorted(set(paths))}


def main(argv: Sequence[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--validate-stories", action="store_true")
    parser.add_argument("--build-snapshot", action="store_true")
    args = parser.parse_args(argv)
    root = Path.cwd()
    if args.validate_stories:
        from .explanation_stories import compile_story

        for pattern in (
            "groups/*/presentation/stories/*.story.md",
            "presentation/external-tasks/stories/*.story.md",
        ):
            for path in sorted(root.glob(pattern)):
                compile_story(root, path)
    print(json.dumps(build_snapshot(root) if args.build_snapshot else input_hashes(root)))


if __name__ == "__main__":
    main()
