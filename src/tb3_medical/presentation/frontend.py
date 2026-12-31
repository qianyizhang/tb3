"""Verify explicitly built frontend assets before assembling portable publications."""

from __future__ import annotations

import argparse
import json
from collections.abc import Sequence
from pathlib import Path

from .. import storage
from .frontend_assets import BUILD_DIR as BUILD_DIR
from .frontend_assets import ENTRIES as ENTRIES
from .frontend_assets import SHA256 as SHA256
from .frontend_assets import SHARED_INPUTS as SHARED_INPUTS
from .frontend_assets import Entry as Entry
from .frontend_assets import EntryBuild as EntryBuild
from .frontend_assets import assets as assets
from .frontend_assets import directory_files as directory_files
from .frontend_assets import identity as identity
from .frontend_assets import load_entry as load_entry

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


def main(argv: Sequence[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--validate-stories", action="store_true")
    parser.add_argument("--build-snapshot", action="store_true")
    args = parser.parse_args(argv)
    root = Path.cwd()
    if args.validate_stories:
        from ..explainers.stories import compile_story

        for path in sorted(root.glob("groups/*/presentation/stories/*.story.md")):
            compile_story(root, path)
    print(json.dumps(build_snapshot(root)))


if __name__ == "__main__":
    main()
